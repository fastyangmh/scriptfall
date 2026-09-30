"""Real domain crafting, immutable APIs and transactional schema-5 saves."""
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from random import Random
from uuid import UUID
import sqlite3
import pytest
import scriptfall
from sqlalchemy import event, text
from scriptfall.application import Application
from scriptfall.game.commands import SalvageItem, RerollAffix, ApplyLegendaryPower, EquipItem, EnterDungeon
from scriptfall.game.crafting import MATERIALS, SALVAGE_YIELDS, reroll_options, reroll_cost
from scriptfall.game.items.affixes import AFFIXES
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.views import item_view
from scriptfall.game.simulation import Simulation
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import SaveState, now, reconstruct_item, logical_snapshot
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.persistence import migrations, schema_v2


def item(rarity=Rarity.RARE, seed=1, base='iron_sword', level=30, power=None):
    return generate_item(base, rarity, level, Random(seed), power_weights=((power, 1),) if power else None)


def town():
    game = Simulation(start='town', loot_namespace=123)
    game.player.x, game.player.y = (120, 104)
    scriptfall.bind(game)
    return game


def command(game, value):
    game.commands.submit(value)
    game.tick()


@pytest.mark.parametrize('rarity', tuple(Rarity))
def test_salvage_rarity_yields_destroy_owned_and_extract(rarity):
    game = town()
    original = item(rarity)
    game.items.inventory.add(original)
    scriptfall.player.salvage(item_view(original))
    assert game.items.inventory.get(original.id) == original
    game.tick()
    assert not game.items.inventory.items()
    assert tuple(game.crafting.balances.values()) == SALVAGE_YIELDS[rarity]
    assert game.crafting.unlocked == ({original.legendary_power_id} if original.legendary_power_id else set())
    before = tuple(game.crafting.balances.items())
    command(game, SalvageItem(original.id))
    assert tuple(game.crafting.balances.items()) == before
    assert 'not in inventory' in game.logs[-1]


def test_equipped_foreign_outside_town_and_material_views():
    game = town()
    original = item()
    game.items.inventory.add(original)
    command(game, EquipItem(original.id))
    command(game, SalvageItem(original.id))
    assert 'unequip' in game.logs[-1]
    assert game.items.equipment.items()[0][1] == original
    command(game, SalvageItem('foreign'))
    assert 'not in inventory' in game.logs[-1]
    game.player.x, game.player.y = (184, 136)
    command(game, EnterDungeon())
    command(game, SalvageItem(original.id))
    assert 'requires town' in game.logs[-1]
    with pytest.raises(TypeError):
        scriptfall.player.materials()['scrap'] = 100


@pytest.mark.parametrize('base', tuple(BASE_ITEMS))
@pytest.mark.parametrize('level', [1, 10, 20, 30, 57])
def test_reroll_legal_type_tier_kind_families_and_determinism(base, level):
    original = item(base=base, level=level)
    for index, old in enumerate(original.affixes):
        first = reroll_options(original, index, 123, 0)
        assert first == reroll_options(item_view(original), index, 123, 0)
        assert 1 <= len(first) <= 3
        existing = {AFFIXES[a.definition_id].family for n, a in enumerate(original.affixes) if n != index}
        assert len({o.affix.family for o in first}) == len(first)
        for candidate in first:
            a = candidate.affix
            definition = AFFIXES[a.id]
            assert definition.kind == AFFIXES[old.definition_id].kind
            assert a.family not in existing and a.id != old.definition_id
            assert BASE_ITEMS[base].item_type in definition.allowed_item_types
            assert a.tier == definition.eligible_tier(level)[0]
            with pytest.raises(FrozenInstanceError):
                candidate.choice = 5


def test_reroll_cost_lock_stale_preview_and_rejections_are_nonmutating():
    game = town()
    original = item()
    game.items.inventory.add(original)
    initial = game.items.inventory.slots()
    for index, choice in [(-1, 0), (4, 0), (0, -1), (0, 99), (0, 0)]:
        command(game, RerollAffix(original.id, index, choice, 0))
        assert game.items.inventory.slots() == initial
        assert game.crafting.sequence == 0
    game.crafting.balances.update(scrap=100, arcane_dust=100)
    options = scriptfall.player.reroll_options(original.id, 2)
    scriptfall.player.reroll(original.id, 2, 1, sequence=options[1].sequence)
    game.tick()
    modified = game.items.inventory.get(original.id)
    assert modified.reroll_slot == 2 and modified.reroll_count == 1
    assert modified.affixes[:2] == original.affixes[:2] and modified.affixes[3:] == original.affixes[3:]
    assert modified.affixes[2].definition_id == options[1].affix.id
    assert reroll_cost(modified) == {'scrap': 4, 'arcane_dust': 2}
    assert game.crafting.balances['scrap'] == 98
    command(game, RerollAffix(original.id, 2, 0, 0))
    assert 'stale' in game.logs[-1]
    command(game, RerollAffix(original.id, 1, 0, 1))
    assert 'locked' in game.logs[-1]
    assert game.items.inventory.get(original.id) == modified
    command(game, RerollAffix(original.id, 2, 0, 1))
    assert game.items.inventory.get(original.id).reroll_count == 2
    assert game.crafting.balances['scrap'] == 94


def test_library_duplicate_extraction_and_eligible_application():
    game = town()
    for seed in (1, 2):
        original = item(Rarity.LEGENDARY, seed, base='oak_staff', power='twin_flame')
        game.items.inventory.add(original)
        command(game, SalvageItem(original.id))
    assert game.crafting.unlocked == {'twin_flame'}
    assert game.crafting.balances['legendary_essence'] == 2
    assert len(scriptfall.player.legendary_powers()) == 1
    target = item(Rarity.LEGENDARY, 4, base='oak_staff', power='frozen_heart')
    game.items.inventory.add(target)
    scriptfall.player.apply_legendary_power(target.id, 'twin_flame')
    game.tick()
    changed = game.items.inventory.get(target.id)
    assert changed.legendary_power_id == 'twin_flame' and changed.power_changed
    assert changed.affixes == target.affixes and changed.modifiers == target.modifiers
    assert game.crafting.balances['legendary_essence'] == 1
    command(game, ApplyLegendaryPower(target.id, 'twin_flame'))
    assert 'already' in game.logs[-1]
    command(game, ApplyLegendaryPower(target.id, 'chain_reaction'))
    assert 'not unlocked' in game.logs[-1]
    wrong = item(Rarity.LEGENDARY, 5, power='whirlwind_echo')
    game.items.inventory.add(wrong)
    command(game, ApplyLegendaryPower(wrong.id, 'twin_flame'))
    assert 'ineligible' in game.logs[-1]
    rare = item(seed=6)
    game.items.inventory.add(rare)
    command(game, ApplyLegendaryPower(rare.id, 'twin_flame'))
    assert 'must be Legendary' in game.logs[-1]
    game.crafting.balances['legendary_essence'] = 0
    game.crafting.unlocked.add('frozen_heart')
    command(game, ApplyLegendaryPower(target.id, 'frozen_heart'))
    assert 'insufficient' in game.logs[-1]
    assert game.items.inventory.get(target.id) == changed


def test_crafting_save_reload_preview_and_atomic_failed_save(tmp_path):
    app = Application.open(tmp_path / 'save.db', new=True, log=lambda _: None)
    app.simulation.player.x, app.simulation.player.y = (120, 104)
    original, retained = item(Rarity.LEGENDARY), item(seed=2)
    app.simulation.items.inventory.add(original)
    app.simulation.items.inventory.add(retained)
    app.simulation.crafting.balances.update(scrap=20, arcane_dust=20)
    assert app.save()
    before = app.repository.load()
    def fail(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith('INSERT INTO material_balances'):
            raise __import__('sqlalchemy').exc.OperationalError(statement, parameters, Exception('forced failure'))
    event.listen(app.database.engine, 'before_cursor_execute', fail)
    app.simulation.commands.submit(SalvageItem(original.id))
    app.tick()
    assert app.repository.load() == before
    assert original.id in {i.id for i in app.simulation.items.inventory.items()}
    assert not {e.type for e in app.simulation.events.views()} & {
        'legendary_power_unlocked', 'item_salvaged', 'materials_gained'}
    assert logical_snapshot(app.capture()) == logical_snapshot(before)
    assert 'crafting save failed' in app.simulation.logs[-1]
    event.remove(app.database.engine, 'before_cursor_execute', fail)
    app.tick()  # A failed transaction never retries itself.
    assert app.repository.load() == before
    app.simulation.commands.submit(SalvageItem(original.id))
    app.tick()
    assert app.repository.load().legendary_library == (original.legendary_power_id,)
    scriptfall.bind(app.simulation)
    choices = scriptfall.player.reroll_options(retained.id, 0)
    app.close()
    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    app.simulation.player.x, app.simulation.player.y = (120, 104)
    scriptfall.bind(app.simulation)
    assert scriptfall.player.reroll_options(retained.id, 0) == choices
    scriptfall.player.reroll(retained.id, 0, 0)
    app.tick()
    saved = app.capture()
    choices_after = scriptfall.player.reroll_options(retained.id, 0)
    app.close()
    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    app.simulation.player.x, app.simulation.player.y = (120, 104)
    scriptfall.bind(app.simulation)
    assert logical_snapshot(app.capture()) == logical_snapshot(saved)
    assert scriptfall.player.reroll_options(retained.id, 0) == choices_after
    app.close()


@pytest.mark.parametrize('action', ['salvage', 'reroll', 'power'])
def test_all_blacksmith_actions_roll_back_failed_persistence(action):
    game = town()
    original = item(Rarity.LEGENDARY, base='oak_staff', power='frozen_heart') if action == 'power' else item()
    game.items.inventory.add(original)
    game.crafting.balances.update(scrap=20, arcane_dust=20, legendary_essence=1)
    game.crafting.unlocked.add('twin_flame')
    command_value = {
        'salvage': lambda: SalvageItem(original.id),
        'reroll': lambda: RerollAffix(original.id, 0, 0, game.crafting.sequence),
        'power': lambda: ApplyLegendaryPower(original.id, 'twin_flame'),
    }[action]()
    before = (game.items.inventory.slots(), dict(game.crafting.balances),
              set(game.crafting.unlocked), game.crafting.sequence)
    game.economy.persist = lambda: False
    command(game, command_value)
    assert (game.items.inventory.slots(), dict(game.crafting.balances),
            set(game.crafting.unlocked), game.crafting.sequence) == before
    assert not {e.type for e in game.events.views()} & {
        'item_salvaged', 'materials_gained', 'affix_rerolled',
        'legendary_power_applied', 'legendary_power_unlocked'}
    assert 'crafting save failed' in game.logs[-1]


def create_v4(path):
    stamp = now()
    character_id = str(UUID(int=1, version=4))
    original = item(Rarity.LEGENDARY)
    from sqlalchemy import create_engine
    engine = create_engine(f'sqlite:///{path}')
    with engine.begin() as connection:
        schema_v2.SchemaVersion.__table__.create(connection)
        connection.execute(schema_v2.SchemaVersion.__table__.insert().values(id=1, version=4))
        for migration in migrations.MIGRATIONS[:4]:
            migration(connection)
        connection.execute(text('''INSERT INTO characters
            (id,name,class_id,created_at,last_played_at,seed,entered_runs,completed_runs,level,experience)
            VALUES (:id,'MVP8','warrior',:stamp,:stamp,123,0,0,20,0)'''), {'id':character_id,'stamp':stamp})
        connection.execute(text('INSERT INTO item_instances (id,character_id,base_id,rarity,item_level,legendary_power_id) VALUES (:id,:character,:base,:rarity,:level,:power)'),
            dict(id=original.id, character=character_id, base=original.base_id, rarity=original.rarity.value, level=original.item_level, power=original.legendary_power_id))
        for index, affix in enumerate(original.affixes):
            connection.execute(schema_v2.Affix.__table__.insert().values(item_id=original.id, position=index, definition_id=affix.definition_id, tier=affix.tier, value=affix.value))
        connection.execute(schema_v2.InventorySlot.__table__.insert().values(character_id=character_id,position=3,item_id=original.id))
        connection.execute(schema_v2.Setting.__table__.insert().values(key='active_character',value_json='"'+character_id+'"'))
    engine.dispose()
    return original


def test_genuine_v4_migration_exact_owned_items_and_failure_rollback(tmp_path, monkeypatch):
    path = tmp_path / 'v4.db'
    original = create_v4(path)
    with sqlite3.connect(path) as connection:
        before = tuple(connection.iterdump())
    def broken(connection):
        migrations.version_five(connection)
        connection.exec_driver_sql('INSERT INTO missing_table VALUES (1)')
    with monkeypatch.context() as patch:
        patch.setattr(migrations, 'MIGRATIONS', migrations.MIGRATIONS[:4] + (broken,))
        with pytest.raises(PersistenceError):
            Database(path, log=lambda _: None)
    with sqlite3.connect(path) as connection:
        assert tuple(connection.iterdump()) == before
    app = Application.open(path, log=lambda _: None)
    assert app.state.inventory == ((3, original),)
    assert all(q == 0 for _, q in app.state.materials)
    assert app.state.crafting_sequence == 0 and not app.state.legendary_library
    app.close()


@pytest.mark.parametrize('fields', [dict(reroll_count=-1), dict(reroll_count=1), dict(reroll_slot=1), dict(power_changed=True)])
def test_corrupt_provenance_rejected(fields):
    original = item()
    with pytest.raises(PersistenceError):
        reconstruct_item(original.id, original.base_id, original.rarity, original.item_level, original.affixes, **fields)
