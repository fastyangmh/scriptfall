"""Exact equipment recipes, final capacity planning and transactional ownership."""
from dataclasses import FrozenInstanceError, asdict, replace
from random import Random
import json
import sqlite3
import subprocess
import sys
from uuid import uuid4
import pygame
import pytest
from scriptfall.application import Application
from scriptfall.game.commands import (SaveBuildPreset, OverwriteBuildPreset, RenameBuildPreset,
    DeleteBuildPreset, ApplyBuildPreset, EquipItem, UnequipItem, CommandQueue, AllocateAttribute,
    ResetAttributes, LearnSkill, EquipSkill, UpgradeSkill, RespecSkills)
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
from scriptfall.game.items.slots import EquipmentSlot as Slot
from scriptfall.game.paragon import Paragon
from scriptfall.game.presets import preview_preset, validate_records
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.persistence import PersistenceError
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.builds import BuildPanel


def game_for(cls='mage'):
    return Simulation(cls, 123, start='town', progression=Progression(40))


def item(base='copper_ring', seed=2, rarity=Rarity.RARE):
    return generate_item(base, rarity, 40, Random(seed))


def equip(game, value, slot=None):
    game.items.inventory.add(value)
    game._command(EquipItem(value.id, slot))
    assert any(i.id == value.id for _, i in game.items.equipment.items())


def capture(game, name='A', equipment=True):
    game._command(SaveBuildPreset(name, equipment))
    assert game.events.views()[-1].type == 'preset_changed', game.logs
    return game.presets.records[-1]


def ownership(game):
    ids = [i.id for i in game.items.inventory.items() + game.items.stash.items()] + [i.id for _, i in game.items.equipment.items()]
    assert len(ids) == len(set(ids))
    return set(ids)


def state(game):
    return (game.presets.records, game.attributes.allocations, tuple(sorted(game.skills.ranks.items())),
        tuple(game.skills.slots), game.skills.skill_points, asdict(game.player.stats),
        game.items.inventory.slots(), game.items.stash.slots(), game.items.equipment.items(),
        game.items.equipment.revision, tuple(game.player.effects), dict(game.skills.cooldowns),
        game.paragon.view(), game.rng.getstate(), game.items.rng.getstate())


@pytest.mark.parametrize('capture_equipment', [False, True])
def test_capture_empty_slots_and_legacy_default(capture_equipment):
    g = game_for()
    p = capture(g, equipment=capture_equipment)
    assert p.equipment == (() if capture_equipment else None)
    equip(g, item(), 'ring_1')
    preview = preview_preset(g.snapshot(), p.id)
    assert preview.valid and preview.equipment_captured == capture_equipment
    assert not preview.equipment_changes if not capture_equipment else preview.equipment_changes
    before = ownership(g)
    g._command(ApplyBuildPreset(p.id))
    assert bool(g.items.equipment.items()) == (not capture_equipment)
    assert ownership(g) == before


@pytest.mark.parametrize('location', ['equipped', 'inventory', 'stash'])
def test_pure_preview_exact_identity_locations_and_gaps(location):
    g = game_for()
    target = item()
    equip(g, target, 'ring_2')
    p = capture(g)
    if location != 'equipped':
        g.items.equipment._slots.clear(); g.items.equipment.revision += 1
        getattr(g.items, location).add(target, position=7)
        g.player.stats.set_equipment_modifiers(g.items.equipment.modifiers())
    before = state(g)
    calls = []
    g.presets.persist = lambda: calls.append(True) or True
    preview = preview_preset(g.snapshot(), p.id)
    assert preview.valid and state(g) == before and calls == []
    change = next(c for c in preview.equipment_changes if c.target)
    assert change.item_id == target.id and change.source == (f'{location}:7' if location != 'equipped' else 'equipped:ring_2')
    assert change.destination == 'equipped:ring_2'
    with pytest.raises(FrozenInstanceError):
        change.source = 'changed'
    g._command(ApplyBuildPreset(p.id))
    assert len(calls) == 1 and dict(g.items.equipment.items())[Slot.RING_2] == target
    assert g.player.stats.derived == preview.after
    assert ownership(g) == {target.id}


def test_missing_has_no_fuzzy_fallback_and_explicit_build_only():
    g = game_for()
    target = item(); equip(g, target, 'ring_1')
    g._command(AllocateAttribute('intelligence', 7))
    p = capture(g)
    g._command(ResetAttributes())
    g.items.equipment._slots.clear()
    replacement = item(seed=8); equip(g, replacement, 'ring_1')
    before = state(g)
    preview = preview_preset(g.snapshot(), p.id)
    assert not preview.valid and 'missing exact item' in preview.reason
    assert preview.equipment_changes[0].item_id == target.id
    g._command(ApplyBuildPreset(p.id))
    assert state(g) == before
    assert preview_preset(g.snapshot(), p.id, 'build_only').valid
    g._command(ApplyBuildPreset(p.id, 'build_only'))
    assert g.attributes.allocations == p.attribute_allocations
    assert dict(g.items.equipment.items())[Slot.RING_1] == replacement
    assert ownership(g) == {replacement.id}


@pytest.mark.parametrize('inventory_capacity,stash_capacity,source,empty,rejected', [
    (1, 1, 'inventory', False, False), (1, 1, 'stash', False, False),
    (1, 1, 'inventory', True, True), (1, 1, 'stash', True, True),
    (0, 1, 'stash', False, False), (1, 0, 'inventory', False, False),
    (1, 2, 'stash', True, False), (2, 1, 'inventory', True, False),
])
def test_capacity_final_arrangement(inventory_capacity, stash_capacity, source, empty, rejected):
    g = game_for()
    target = item(); equip(g, target, 'ring_1')
    p = capture(g)
    g.items.equipment._slots.clear()
    if empty:
        p = replace(p, equipment=()); g.presets.records = (p,)
    current = item(seed=7); equip(g, current, 'ring_1')
    g.items.inventory.capacity = inventory_capacity
    g.items.stash.capacity = stash_capacity
    for label, capacity in [('inventory', inventory_capacity), ('stash', stash_capacity)]:
        collection = getattr(g.items, label)
        for n in range(capacity):
            collection.add(target if label == source and n == 0 else item(seed=100 + n + (20 if label == 'stash' else 0)))
    # Nearly full final arrangement cases leave one initially available storage position.
    if (inventory_capacity, stash_capacity) in [(1, 2), (2, 1)]:
        collection = g.items.stash if stash_capacity == 2 else g.items.inventory
        collection.remove(collection.items()[-1].id)
    before, ids = state(g), ownership(g)
    preview = preview_preset(g.snapshot(), p.id)
    assert preview.valid == (not rejected)
    g._command(ApplyBuildPreset(p.id))
    assert ownership(g) == ids
    if rejected:
        assert state(g) == before and 'capacity' in preview.reason
    else:
        assert (dict(g.items.equipment.items()).get(Slot.RING_1) == target) == (not empty)
        assert g.player.stats.derived == preview.after


def test_cyclic_ring_swap_with_zero_storage():
    g = game_for(); a, b = item(), item(seed=9)
    equip(g, a, 'ring_1'); equip(g, b, 'ring_2'); p = capture(g)
    g.items.equipment._slots = {Slot.RING_1: b, Slot.RING_2: a}
    g.items.equipment.revision += 1
    g.items.inventory.capacity = g.items.stash.capacity = 0
    preview = preview_preset(g.snapshot(), p.id)
    assert preview.valid
    g._command(ApplyBuildPreset(p.id))
    assert dict(g.items.equipment.items()) == {Slot.RING_1: a, Slot.RING_2: b}
    assert ownership(g) == {a.id, b.id}


@pytest.mark.parametrize('corruption', ['slot', 'membership', 'duplicate_ownership', 'other_character', 'version'])
def test_apply_revalidates_invalid_or_foreign_equipment(corruption):
    g = game_for(); target = item(); equip(g, target, 'ring_1'); p = capture(g)
    if corruption == 'slot':
        p = replace(p, equipment=(('weapon', target.id, 'Ring'),))
    elif corruption == 'membership':
        g.items.equipment._slots[Slot.RING_1] = replace(target, set_id='ashwalker', set_piece_id='ashwalker:helmet')
    elif corruption == 'duplicate_ownership':
        g.items.stash.add(target)
    elif corruption == 'other_character':
        other = game_for(); other.items.stash.add(target)
        g.items.equipment._slots.clear()
    else:
        p = replace(p, format_version=2)
    g.presets.records = (p,)
    before = state(g)
    assert not preview_preset(g.snapshot(), p.id).valid
    g._command(ApplyBuildPreset(p.id))
    assert state(g) == before


@pytest.mark.parametrize('failure', ['false', 'exception'])
def test_equipment_rollback_restores_every_domain(failure):
    g = game_for('barbarian'); target = item(); equip(g, target, 'ring_1')
    g._command(AllocateAttribute('strength', 9)); p = capture(g)
    g._command(ResetAttributes()); g._command(UnequipItem('ring_1'))
    g.items.stash.add(g.items.inventory.remove(target.id))
    equip(g, item(seed=7), 'ring_1')
    g.player.effects += [StatusEffect('fury_surge', 20, 0, 20, 1), StatusEffect('set:tempered:4', 3, 0, 3, 1)]
    g.skills.cooldowns['heavy_swing'] = 9
    g.player.hp = 17; g.player.stats.resource = 4
    before, ids = state(g), ownership(g)
    def persist():
        assert dict(g.items.equipment.items())[Slot.RING_1].id == target.id
        if failure == 'exception':
            raise RuntimeError('injected')
        return False
    g.presets.persist = persist
    g._command(ApplyBuildPreset(p.id))
    assert state(g) == before and ownership(g) == ids


@pytest.mark.parametrize('base', BASE_ITEMS)
def test_all_bases_exact_current_state_protection_enhancement(base):
    g = game_for(); target = replace(item(base), protected=True)
    equip(g, target); p = capture(g)
    slot = BASE_ITEMS[base].equipment_slot
    g._command(UnequipItem(slot))
    from scriptfall.game.items.generation import item_modifiers
    # Canonical replacement emulates the same immutable identity update as enhancement/reroll.
    changed = replace(target, enhancement_level=3, modifiers=item_modifiers(base, target.affixes, 3))
    g.items.inventory.replace(changed)
    preview = preview_preset(g.snapshot(), p.id)
    assert preview.valid and preview.equipment_changes[0].target.enhancement_level == 3
    g._command(ApplyBuildPreset(p.id))
    assert dict(g.items.equipment.items())[slot] == changed
    assert ownership(g) == {target.id}


@pytest.mark.parametrize('cls', ['warrior', 'mage', 'summoner', 'knight', 'barbarian', 'assassin'])
def test_controlled_a_b_a(cls):
    from tools.f24_measurements import controlled_switch
    result = controlled_switch(cls)
    assert result['a_b_a_exact'] and len(result['switches']) == 3


def test_rename_delete_overwrite_preserve_items_and_failed_recipe():
    g = game_for(); target = item(); equip(g, target, 'ring_1'); p = capture(g)
    ids = ownership(g)
    g._command(RenameBuildPreset(p.id, 'Renamed'))
    renamed = g.presets.records[0]; assert renamed.equipment == p.equipment
    g.presets.persist = lambda: False
    g._command(OverwriteBuildPreset(p.id, False))
    assert g.presets.records == (renamed,)
    g.presets.persist = lambda: True
    g._command(OverwriteBuildPreset(p.id, False))
    assert g.presets.records[0].equipment is None
    g._command(OverwriteBuildPreset(p.id, True))
    assert g.presets.records[0].equipment == p.equipment
    g._command(DeleteBuildPreset(p.id))
    assert not g.presets.records and ownership(g) == ids


@pytest.mark.parametrize('mode', ['bad', None, 1, True])
def test_api_mode_validation(mode):
    g = game_for(); p = capture(g); api = PlayerAPI(g.snapshot, g.commands.submit)
    with pytest.raises(ValueError): api.preview_build_preset(p.id, mode)
    with pytest.raises(ValueError): api.apply_build_preset(p.id, mode)


@pytest.mark.parametrize('flag', [1, 'yes', None])
def test_api_explicit_capture_flag(flag):
    g = game_for(); api = PlayerAPI(g.snapshot, g.commands.submit)
    with pytest.raises(TypeError): api.save_build_preset('A', flag)
    with pytest.raises(TypeError): api.overwrite_build_preset(str(uuid4()), flag)


def test_manual_capture_and_build_only_missing_mode():
    g = game_for(); panel = BuildPanel(open=True, presets_tab=True)
    submit = lambda c: g._command(c)
    key = lambda k: panel.handle(pygame.event.Event(pygame.KEYDOWN, key=k), g.snapshot(), submit)
    key(pygame.K_n); key(pygame.K_F3)
    panel.handle(pygame.event.Event(pygame.TEXTINPUT, text='Equipment'), g.snapshot(), submit)
    key(pygame.K_RETURN)
    p = g.presets.records[0]; assert p.equipment == ()
    target = item(); equip(g, target, 'ring_1')
    key(pygame.K_o); key(pygame.K_F3); key(pygame.K_RETURN)
    assert g.presets.records[0].equipment[0][1] == target.id
    g.items.equipment._slots.clear()
    key(pygame.K_RETURN); key(pygame.K_RETURN)
    assert panel.pending_preset is not None and 'missing' in panel.preset_message
    key(pygame.K_F4); key(pygame.K_RETURN)
    assert panel.pending_preset is None and g.events.views()[-1].type == 'preset_changed'


@pytest.mark.parametrize('location', ['equipped', 'inventory', 'stash', 'missing', 'enhanced', 'rerolled', 'set', 'legendary', 'build_only'])
def test_fresh_process_persistence(tmp_path, location):
    path = tmp_path / 'isolated.db'; app = Application.open(path, class_id='mage', new=True, log=lambda _: None)
    g = app.simulation
    if location == 'set':
        target = generate_set_piece('ashwalker', 'ashwalker:helmet', 20, Random(2))
    elif location == 'legendary':
        target = generate_item('copper_ring', Rarity.LEGENDARY, 20, Random(2), class_id='mage')
    else:
        target = item()
    equip(g, target); p = capture(g, equipment=location != 'build_only')
    if location in ('inventory', 'stash', 'missing', 'enhanced', 'rerolled'):
        g._command(UnequipItem(BASE_ITEMS[target.base_id].equipment_slot))
        if location == 'stash': g.items.stash.add(g.items.inventory.remove(target.id))
        if location == 'missing': g.items.inventory.remove(target.id)
        if location == 'enhanced':
            from scriptfall.game.items.generation import item_modifiers
            target = replace(target, enhancement_level=2, modifiers=item_modifiers(target.base_id, target.affixes, 2))
            g.items.inventory.replace(target)
        if location == 'rerolled':
            from scriptfall.game.items.generation import item_modifiers
            # Swap to valid newly rolled affixes, retaining the canonical ID.
            rolled = item(seed=10)
            target = replace(target, affixes=rolled.affixes, modifiers=rolled.modifiers, reroll_slot=0, reroll_count=1)
            g.items.inventory.replace(target)
    expected = json.dumps(asdict(p)); identity = g.character_id
    assert app.close()
    code = '''
import json, sys
from dataclasses import asdict
from scriptfall.application import Application
from scriptfall.game.presets import preview_preset
app=Application.open(sys.argv[1],character_id=sys.argv[2],log=lambda _:None)
g=app.simulation
p=g.presets.records[0]
assert asdict(p)==json.loads(sys.argv[3]) or json.dumps(asdict(p))==sys.argv[3]
preview=preview_preset(g.snapshot(),p.id)
assert preview.valid == (sys.argv[4]!='missing')
items=g.items.inventory.items()+g.items.stash.items()+tuple(i for _,i in g.items.equipment.items())
assert len({i.id for i in items})==len(items)
if sys.argv[4]!='missing':
    target=next(i for i in items if i.id==sys.argv[5])
    assert target.enhancement_level==int(sys.argv[6])
    assert target.reroll_count==int(sys.argv[7])
app.database.close()
'''
    subprocess.run([sys.executable, '-c', code, str(path), identity, expected, location, target.id,
        str(target.enhancement_level), str(target.reroll_count)], check=True, capture_output=True)


def test_old_payload_reads_without_retroactive_capture(tmp_path):
    path = tmp_path / 'old.db'; app = Application.open(path, new=True, log=lambda _: None)
    g = app.simulation; p = capture(g, equipment=False)
    # Explicit historical recipe: F25 captures even an empty Talent recipe.
    p = replace(p, talents=None)
    g.presets.records = (p,)
    equip(g, item(), 'ring_1'); assert app.close()
    with sqlite3.connect(path) as db:
        payload = json.loads(db.execute('SELECT payload_json FROM build_presets').fetchone()[0])
        assert set(payload) == {'version', 'allocations', 'ranks', 'slots'}
        assert db.execute('SELECT version FROM schema_version').fetchone()[0] == 16
    app = Application.open(path, log=lambda _: None)
    assert app.simulation.presets.records == (p,) and not p.equipment_captured
    app.database.close()


def test_persistence_failure_keeps_pending_save_and_disk_ownership(tmp_path, monkeypatch):
    path = tmp_path / 'rollback.db'; app = Application.open(path, new=True, log=lambda _: None)
    g = app.simulation; target = item(); equip(g, target, 'ring_1'); p = capture(g)
    g._command(UnequipItem('ring_1')); g.items.stash.add(g.items.inventory.remove(target.id))
    equip(g, item(seed=7), 'ring_1'); assert app.save()
    app._revision += 1
    before = state(g); pending = app._revision, app._persisted_revision
    def fail(_): raise PersistenceError('forced F24 write failure')
    monkeypatch.setattr(app.repository, 'save', fail)
    g._command(ApplyBuildPreset(p.id))
    assert state(g) == before and pending == (app._revision, app._persisted_revision) and app.pending_save
    reader = Application.open(path, log=lambda _: None)
    assert reader.simulation.items.stash.items()[0].id == target.id
    assert dict(reader.simulation.items.equipment.items())[Slot.RING_1].id != target.id
    reader.database.close(); app.database.close()


@pytest.mark.parametrize('successful', [False, True])
@pytest.mark.parametrize('cls', ['summoner', 'knight', 'barbarian', 'assassin'])
def test_full_apply_dependent_transients_only_after_commit(cls, successful):
    g = game_for(cls)
    p = capture(g)
    effect = StatusEffect('set:temporary:4', 3, 0, 3, 1)
    f19 = StatusEffect('fury_surge', 2, 0, 2, 1)
    g.player.effects += [effect, f19]
    cooldowns = dict(g.skills.cooldowns)
    g.presets.persist = lambda: successful
    g._command(ApplyBuildPreset(p.id))
    assert (effect in g.player.effects) == (not successful)
    assert (f19 in g.player.effects) == (not successful)
    assert g.skills.cooldowns == cooldowns


def test_equipment_sources_rebind_without_proximity_refresh_or_equip_proc():
    from scriptfall.game.items.powers import LEGENDARY_POWERS, PowerHook
    from scriptfall.game.stats import StatModifier
    g = game_for('warrior')
    power = next(p for p in LEGENDARY_POWERS.values() if p.hook == PowerHook.NEARBY_ARMOR)
    target = generate_item('copper_ring', Rarity.LEGENDARY, 40, Random(5), class_id='warrior', power_weights=((power.id, 1),))
    equip(g, target, 'ring_1'); p = capture(g)
    effect = StatusEffect('power:' + power.id, duration=.2, source=0, remaining=.07, movement_multiplier=1, stat_modifiers=(StatModifier('armor', flat=power.value),))
    g.player.effects.append(effect); g.sync_effect_stats()
    preview = preview_preset(g.snapshot(), p.id)
    g._command(ApplyBuildPreset(p.id))
    assert effect in g.player.effects and effect.remaining == .07
    assert g.player.stats.derived == preview.after
    empty = replace(p, equipment=()); g.presets.records = (empty,)
    preview = preview_preset(g.snapshot(), empty.id)
    g._command(ApplyBuildPreset(empty.id))
    assert effect not in g.player.effects and not g.powers.active
    assert g.player.stats.derived == preview.after
    g.presets.records = (p,)
    g._command(ApplyBuildPreset(p.id))
    assert power.id in {p.id for p in g.powers.active}
    assert not any(e.id == 'power:' + power.id for e in g.player.effects)


@pytest.mark.parametrize('successful', [False, True])
def test_full_apply_minion_source_removal_does_not_clear_before_save(successful):
    from scriptfall.game.commands import CastSkill
    g = game_for('summoner'); p = capture(g)
    g._command(LearnSkill('summon_spirit')); g._command(EquipSkill('summon_spirit', 1))
    g._command(CastSkill('summon_spirit'))
    minion = g.minions.owned[-1]; minion.actor.hp = 7
    equip(g, item(), 'ring_1')
    before = tuple(g.minions.views(g)), dict(g.navigator.routes), g.minions.order, g.minions.focus
    def persist():
        assert minion in g.minions.owned and minion.actor.hp == 7
        return successful
    g.presets.persist = persist
    g._command(ApplyBuildPreset(p.id))
    if successful:
        assert minion not in g.minions.owned
    else:
        assert before == (tuple(g.minions.views(g)), dict(g.navigator.routes), g.minions.order, g.minions.focus)


def test_complete_preview_reports_build_and_missing_equipment_separately():
    g = game_for(); target = item(); equip(g, target, 'ring_1'); p = capture(g)
    g.items.equipment._slots.clear()
    g.presets.records = (replace(p, skill_ranks=(('removed_skill', 1),)),)
    preview = preview_preset(g.snapshot(), p.id)
    assert not preview.valid and 'Unknown' in preview.build_reason
    assert any('missing' in reason for reason in preview.equipment_reasons)
    assert preview.equipment_changes[0].item_id == target.id


def test_full_apply_vitals_clamp_once_with_no_free_healing_or_resource():
    g = game_for()
    equip(g, item('flow_amulet'), 'amulet')
    p = capture(g)
    equip(g, item('silver_amulet', seed=3), 'amulet')
    g.player.hp = g.player.max_hp
    g.player.stats.resource = g.player.stats.derived.max_resource
    hp, resource = g.player.hp, g.player.stats.resource
    preview = preview_preset(g.snapshot(), p.id)
    g._command(ApplyBuildPreset(p.id))
    assert g.player.hp == min(hp, preview.after.max_health)
    assert g.player.stats.resource == min(resource, preview.after.max_resource)
    low = g.player.hp, g.player.stats.resource
    g._command(ApplyBuildPreset(p.id))
    assert (g.player.hp, g.player.stats.resource) == low


def test_ui_renders_comparisons_and_missing_preview_headlessly():
    pygame.font.init()
    g = game_for(); target = item(); equip(g, target, 'ring_1'); p = capture(g)
    g._command(UnequipItem('ring_1')); equip(g, item(seed=8), 'ring_1')
    panel = BuildPanel(open=True, presets_tab=True, pending_preset=('apply', p.id))
    surface = pygame.Surface((720, 280)); font = pygame.font.Font(None, 18)
    for scroll in range(30):
        panel.preset_detail_scroll = scroll; panel.draw_presets(surface, g.snapshot(), font)
    g.items.inventory.remove(target.id)
    panel.draw_presets(surface, g.snapshot(), font)
