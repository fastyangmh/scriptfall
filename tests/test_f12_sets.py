"""Dedicated Sets: real committed outcomes, isolated persistence and cleanup."""
from dataclasses import asdict, replace
import os
from pathlib import Path
from random import Random
import subprocess
import sys
import pytest
from scriptfall.application import Application
from scriptfall.game.commands import (CastSkill, EquipItem, UnequipItem, UnequipSkill,
    SaveBuildPreset, ApplyBuildPreset, AllocateAttribute, ResetAttributes, AllocateParagon,
    DepositItem, WithdrawItem, SetItemProtected, ExecuteItemBatch)
from scriptfall.game.combat.actions import prepare_skill, cast_skill
from scriptfall.game.combat.effects import advance_effects
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece, equipped_sets
from scriptfall.game.item_safety import preview_batch, execute_batch
from scriptfall.game.skills import DamageType
from scriptfall.game.town import NPCS
from scriptfall.scripting.api import PlayerAPI
from tools.f12_measurements import SETS, POWERS, fixture, run


def effect(g, id):
    return next((e for e in g.player.effects if e.id == id), None)


def cast(g, id, **kwargs):
    g._command(CastSkill(id, **kwargs))


@pytest.mark.parametrize('cls', SETS)
@pytest.mark.parametrize('power_index', [None, 0, 1])
def test_controlled_comparisons_replay_and_intended_dimension(cls, power_index):
    power = None if power_index is None else POWERS[cls][power_index]
    cases = [run(cls, power, n) for n in (0, 2, 4)]
    assert cases == [run(cls, power, n) for n in (0, 2, 4)]
    assert all(c['initial'] == cases[0]['initial'] for c in cases)
    assert all(c['completion'] and c['deaths'] == c['potions_used'] == 0 for c in cases)
    assert cases[1]['mechanic_facts']['resource_spent'] < cases[0]['mechanic_facts']['resource_spent']
    assert cases[2]['set_triggers'] and not cases[1]['set_triggers']
    if cls == 'summoner':
        assert cases[2]['peak_minion_attack_speed'] > cases[0]['peak_minion_attack_speed']
        assert cases[2]['minion_damage'] > cases[0]['minion_damage']
        assert cases[2]['focus_regroup_orders'] == cases[0]['focus_regroup_orders']
    elif cls == 'barbarian':
        assert cases[2]['berserk_seconds'] == pytest.approx(4)
        assert cases[0]['berserk_seconds'] == pytest.approx(3)
    elif cls == 'assassin':
        assert all(c['mechanic_facts']['marks_consumed'] == 2 for c in cases)
        assert all(t['cooldown_reduced'] > 0 for t in cases[2]['set_triggers'])
    else:
        assert cases[2]['qualifying_guards'] == cases[0]['qualifying_guards'] == 2
        assert cases[2]['sanctuary_seconds'] > cases[0]['sanctuary_seconds']


def test_knight_front_first_hit_prime_expiry_and_rejected_cast():
    g = fixture('knight', count=4)
    cast(g, 'shield_guard', direction=(1, 0))
    enemy = g.enemies[0]
    enemy.x = g.player.x - 16
    g.enemy_damage(enemy, DamageType.PHYSICAL)
    assert effect(g, 'set:vigilant:4') is None
    enemy.x = g.player.x + 16
    g.enemy_damage(enemy, DamageType.FIRE)
    assert effect(g, 'set:vigilant:4') is None
    g.enemy_damage(enemy, DamageType.PHYSICAL)
    prime = effect(g, 'set:vigilant:4')
    assert prime.remaining == 2
    advance_effects(g.player, .5)
    g.enemy_damage(enemy, DamageType.PHYSICAL)
    assert prime.remaining == 1.5
    g.player.stats.resource = 0
    cast(g, 'sanctuary')
    assert effect(g, 'set:vigilant:4') is prime
    g.player.stats.resource = 100
    cast(g, 'sanctuary')
    assert effect(g, 'set:vigilant:4') is None
    assert effect(g, 'sanctuary').duration == 3.5
    assert effect(g, 'sanctuary').radius == 40
    g.skills.cooldowns['sanctuary'] = 0
    cast(g, 'sanctuary')
    assert effect(g, 'sanctuary').duration == 2.5


def test_knight_existing_absolute_and_cooldown_window_caps():
    g = fixture('knight', count=4)
    g.sets.guarded(g)
    g.skills.ranks['sanctuary'] = 10
    prepared = prepare_skill(g.skills.definition('sanctuary'), g.player, g.skills, g.powers, g.sets)
    assert prepared.zone_duration <= 4
    from scriptfall.game.stats import StatModifier
    g.player.stats.set_effect_modifiers((StatModifier('attack_speed', flat=100),))
    prepared = prepare_skill(g.skills.definition('sanctuary'), g.player, g.skills, g.powers, g.sets)
    from scriptfall.game.combat.actions import skill_cooldown
    assert prepared.zone_duration <= skill_cooldown(prepared, g.player) * .6


def test_barbarian_prime_once_paid_hit_and_recovery_drawback():
    g = fixture('barbarian', count=4)
    cast(g, 'ground_slam')
    prime = effect(g, 'set:tempered:4')
    assert prime.remaining == 3
    advance_effects(g.player, .5)
    g.skills.cooldowns['ground_slam'] = 0
    cast(g, 'ground_slam')
    assert effect(g, 'set:tempered:4') is prime and prime.remaining == 2.5
    cast(g, 'berserk')
    assert effect(g, 'berserk').duration == 4
    assert g.skills.cooldowns['berserk'] >= 8
    assert effect(g, 'set:tempered:4') is None
    cast(g, 'berserk')
    assert effect(g, 'berserk').duration == 4
    g.skills.cooldowns['heavy_swing'] = 0
    cast(g, 'heavy_swing', target_id=1)
    assert effect(g, 'set:tempered:4') is None
    # Drawback uses the existing single authoritative incoming calculation.
    calm = fixture('barbarian', count=4)
    assert g.enemy_damage(g.enemies[0], DamageType.PHYSICAL).amount == pytest.approx(
        calm.enemy_damage(calm.enemies[0], DamageType.PHYSICAL).amount * 1.2)
    advance_effects(g.player, 4)
    g.skills.cooldowns['berserk'] = 0
    g.player.stats.resource = 100
    cast(g, 'berserk')
    assert effect(g, 'berserk').duration == 3


def test_barbarian_miss_and_expired_prime_no_reward():
    g = fixture('barbarian', count=4)
    g.enemies[0].x += 100
    cast(g, 'ground_slam')
    assert effect(g, 'set:tempered:4') is None
    g.enemies[0].x = g.player.x + 16
    cast(g, 'heavy_swing', target_id=1)
    assert effect(g, 'set:tempered:4')
    advance_effects(g.player, 3)
    g.player.stats.resource = 100
    cast(g, 'berserk')
    assert effect(g, 'berserk').duration == 3


def test_assassin_one_multihit_consumption_no_secondary_and_no_refresh():
    g = fixture('assassin', count=4)
    cast(g, 'patient_mark', target_id=1)
    g.skills.mechanics.mark.preparation_remaining = 0
    g.skills.cooldowns['measured_step'] = 6
    skill = replace(g.skills.definition('precision_strike'), hits=3)
    original = g.skills.definition
    g.skills.definition = lambda id: skill if id == skill.id else original(id)
    events = cast_skill(CastSkill(
        'precision_strike', target_id=1), g.player, g.enemies, g.skills, g.rng, sets=g.sets)
    assert len(events) == 3
    assert g.skills.cooldowns['measured_step'] == 4
    assert g.skills.mechanics.mark is None
    assert g.events.count('mark_consumed') == 1
    g.skills.cooldowns['precision_strike'] = 0
    cast(g, 'precision_strike', target_id=1)
    assert g.skills.cooldowns['measured_step'] == 4


def test_summoner_orders_require_both_types_gate_no_new_summons_and_no_healing():
    from scriptfall.game.commands import FocusMinions, RegroupMinions
    g = fixture('summoner', count=4)
    cast(g, 'summon_guard')
    g._command(FocusMinions(1))
    assert effect(g, 'set:concordant:4:cooldown') is None
    cast(g, 'summon_spirit')
    g._command(FocusMinions(1))
    assert len(g.minions.owned) == 2
    gate = effect(g, 'set:concordant:4:cooldown')
    assert gate.remaining == 6
    for m in g.minions.owned:
        assert len([e for e in m.actor.effects if e.id == 'set:concordant:4']) == 1
    advance_effects(g.player, .5)
    g._command(RegroupMinions())
    g._command(FocusMinions(1))
    assert effect(g, 'set:concordant:4:cooldown') is gate and gate.remaining == 5.5
    guard = g.minions.owned[0]
    guard.actor.hp = 10
    g._command(UnequipItem('boots'))
    assert not any(e.id.startswith('set:') for m in g.minions.owned for e in m.actor.effects)
    assert effect(g, 'set:concordant:4:cooldown') is None
    g._command(UnequipItem('gloves'))
    assert guard.actor.hp == 10
    assert guard.actor.max_hp < guard.signature.max_health * 1.15


@pytest.mark.parametrize('cls', ('summoner', 'knight', 'barbarian'))
@pytest.mark.parametrize('change', ['skill', 'preset', 'attribute', 'reset', 'paragon'])
def test_transient_cleanup_after_success_only_and_preset_save_no_refresh(cls, change):
    g = fixture(cls, count=4)
    id = 'set:' + SETS[cls] + ':4'
    g.sets._effect(g.player, id, 2)
    if change == 'preset':
        g._command(SaveBuildPreset('F12'))
        assert effect(g, id).remaining == 2
        command = ApplyBuildPreset(g.presets.records[0].id); owner = g.presets
    elif change == 'skill': command = UnequipSkill(1); owner = g.skills
    elif change == 'attribute': command = AllocateAttribute('strength', 1); owner = g.attributes
    elif change == 'reset': command = ResetAttributes(); owner = g.attributes
    else:
        g.paragon.level = 1; command = AllocateParagon('max_health', 1); owner = g.paragon
    before = g.snapshot(); prior = effect(g, id)
    owner.persist = lambda: False
    g._command(command)
    assert effect(g, id) is prior and prior.remaining == 2
    assert g.player.stats.derived == before.stats
    owner.persist = lambda: True
    g._command(command)
    assert effect(g, id) is None
    assert len(g.items.equipment.items()) == 5


@pytest.mark.parametrize('cls', SETS)
def test_ownership_stash_protection_bulk_and_offclass(tmp_path, cls):
    app = Application.open(tmp_path/'save.db', class_id=cls, new=True, log=lambda _: None)
    g = app.simulation
    pieces = EQUIPMENT_SETS[SETS[cls]].pieces
    items = [generate_set_piece(SETS[cls], p.id, 20, Random(n)) for n, p in enumerate(pieces)]
    for i in items: g.items.inventory.add(i)
    assert not g.sets.active
    assert not any(b.active for s in equipped_sets(tuple((p.slot, i) for p, i in zip(pieces, items)), 'mage') for b in s.bonuses)
    g.player.x, g.player.y = NPCS['town:stash'].position
    g._command(SetItemProtected(items[0].id, True, g.character_id))
    g._command(DepositItem(items[0].id, g.character_id))
    assert g.items.stash.get(items[0].id).set_id == SETS[cls]
    assert not g.sets.active
    assert app.save(); app.close()
    app = Application.open(tmp_path/'save.db', log=lambda _: None); g = app.simulation
    assert g.items.stash.get(items[0].id).protected
    g.player.x, g.player.y = NPCS['town:stash'].position
    g._command(WithdrawItem(items[0].id, g.character_id))
    g.player.x, g.player.y = NPCS['town:blacksmith'].position
    assert not preview_batch(g.snapshot(), 'salvage', (items[0].id,)).executable
    g._command(SetItemProtected(items[0].id, False, g.character_id))
    quote = preview_batch(g.snapshot(), 'salvage', (items[0].id,))
    assert quote.executable
    execute_batch(g, ExecuteItemBatch(quote))
    assert all(i.id != items[0].id for i in g.items.inventory.items())
    app.close()


@pytest.mark.parametrize('cls', SETS)
def test_fresh_process_restore_does_not_persist_transients(tmp_path, cls):
    path = tmp_path/'save.db'
    app = Application.open(path, class_id=cls, new=True, log=lambda _: None)
    g = app.simulation
    for n, p in enumerate(EQUIPMENT_SETS[SETS[cls]].pieces):
        i = generate_set_piece(SETS[cls], p.id, 20, Random(n))
        g.items.inventory.add(i); g._command(EquipItem(i.id, p.slot))
    g.sets._effect(g.player, 'set:' + SETS[cls] + ':4', 2)
    assert app.save(); app.close()
    code = '''import sys
from scriptfall.application import Application
app=Application.open(sys.argv[1],log=lambda _:None)
g=app.simulation
assert [b.pieces for b in g.sets.active]==[2,3,4]
assert not any(e.id.startswith('set:') for e in g.player.effects)
assert len(g.items.equipment.items())==4
assert app.close()
'''
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]/'src'))
    subprocess.run([sys.executable, '-c', code, str(path)], env=env, check=True, capture_output=True)


@pytest.mark.parametrize('cls', SETS)
def test_observation_and_preview_immutable_equipment_rollback_and_lifecycle(cls):
    g = fixture(cls, count=4)
    id = 'set:' + SETS[cls] + ':4'
    g.sets._effect(g.player, id, 2)
    api = PlayerAPI(g.snapshot, g.commands.submit)
    before = (g.rng.getstate(), g.player.stats.resource, g.events.views(), tuple(asdict(e) for e in g.player.effects))
    for _ in range(3):
        api.equipment_sets(); api.active_set_bonuses(); api.skills(); api.skill_ready(g.skills.slots[0])
        g.skills.catalog_views(g.player, g.powers, g.sets)
    assert before == (g.rng.getstate(), g.player.stats.resource, g.events.views(), tuple(asdict(e) for e in g.player.effects))
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    fillers = []
    while not g.items.inventory.full:
        item = generate_item('copper_ring', Rarity.COMMON, 1, Random(1000+len(fillers)))
        g.items.inventory.add(item); fillers.append(item)
    g._command(UnequipItem('boots'))
    assert len(g.sets.active) == 3 and effect(g, id) is not None
    for item in fillers: g.items.inventory.remove(item.id)
    g._command(UnequipItem('boots'))
    assert len(g.sets.active) == 2 and effect(g, id) is None
    g.sets._effect(g.player, id, 2); g.reset_mechanics()
    assert effect(g, id) is None
    g.sets._effect(g.player, id, 2); g.player.hp = 1
    g.enemy_damage(g.enemies[0], DamageType.PHYSICAL, multiplier=10000)
    assert g.player.hp == 0 and effect(g, id) is None


@pytest.mark.parametrize('cls', SETS)
def test_map_transition_clears_opportunities_and_keeps_thresholds(cls):
    from scriptfall.game.commands import EnterDungeon
    g = fixture(cls, count=4)
    id = 'set:' + SETS[cls] + ':4'
    g.sets._effect(g.player, id, 2)
    entrance = next(o for o in g.world.object_views() if o.kind == 'entrance')
    g.player.x, g.player.y = entrance.position
    g._command(EnterDungeon(tier=1))
    assert g.world.kind == 'dungeon'
    assert effect(g, id) is None and len(g.sets.active) == 3
    assert not g.minions.owned


@pytest.mark.parametrize('cls', SETS)
def test_character_switch_preserves_identity_and_never_activates_on_other_class(tmp_path, cls):
    path = tmp_path/'characters.db'
    app = Application.open(path, class_id=cls, new=True, log=lambda _: None)
    first = app.state.character_id
    for n, p in enumerate(EQUIPMENT_SETS[SETS[cls]].pieces):
        item = generate_set_piece(SETS[cls], p.id, 20, Random(n))
        app.simulation.items.inventory.add(item)
        app.simulation._command(EquipItem(item.id, p.slot))
    app.simulation.sets._effect(app.simulation.player, 'set:' + SETS[cls] + ':4', 2)
    assert app.close()
    other = Application.open(path, class_id='mage', new=True, log=lambda _: None)
    assert not other.simulation.sets.active and not other.simulation.items.equipment.items()
    assert other.close()
    restored = Application.open(path, character_id=first, log=lambda _: None)
    assert len(restored.simulation.sets.active) == 3
    assert all(i.set_id == SETS[cls] for _, i in restored.simulation.items.equipment.items())
    assert not any(e.id.startswith('set:') for e in restored.simulation.player.effects)
    assert restored.close()


@pytest.mark.parametrize('cls', SETS)
def test_dedicated_tooltips_show_class_thresholds_and_fit_existing_detail_area(cls):
    import pygame
    from scriptfall.ui.fonts import ui_font
    from scriptfall.ui.items import set_tooltip_lines
    from scriptfall.game.items.views import item_view
    pygame.font.init()
    g = fixture(cls, count=4)
    item = next(i for _, i in g.items.equipment.items() if i.set_id == SETS[cls])
    lines = set_tooltip_lines(g.snapshot(), item_view(item))
    assert 'Requires ' + cls in lines[0] and '4/4' in lines[0]
    assert all('[ACTIVE] ' + str(n) + ':' in lines[n-1] for n in (2,3,4))
    assert all(ui_font(12).size(line)[0] <= 468 for line in lines)


def test_active_set_cache_reuses_derivation_and_tracks_content_rollback(monkeypatch):
    import scriptfall.game.combat.sets as module
    g = fixture('barbarian', count=4)
    original = module.active_bonuses
    calls = []
    def counted(items, class_id):
        calls.append(items)
        return original(items, class_id)
    monkeypatch.setattr(module, 'active_bonuses', counted)
    # A fresh consumer makes cache boundaries explicit.
    sets = module.SetEffects(g.items.equipment, 'barbarian')
    before = sets.active
    assert len(before) == 3
    assert sets.active is before and len(calls) == 1
    saved = dict(g.items.equipment._slots)
    revision = g.items.equipment.revision
    g.items.equipment._slots.pop(next(slot for slot, item in saved.items() if item.set_id == 'tempered'))
    assert len(sets.active) == 2
    # Transaction rollback may retain/reuse the same revision.
    g.items.equipment._slots = saved
    g.items.equipment.revision = revision
    assert sets.active == before and len(calls) == 3
    sets.class_id = 'mage'
    assert not sets.active and len(calls) == 4
