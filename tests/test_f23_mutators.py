"""Run-local mechanics, exact authority and unchanged ordinary inputs."""
from dataclasses import FrozenInstanceError, replace
from itertools import combinations
import pytest
import scriptfall
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import EnterDungeon, ExitDungeon, UseConsumable
from scriptfall.game.dungeon.mutators import (MUTATORS, select, validate, views, challenge_value,
    reward_percent, reward_bonus, recovery, prepare_layout, apply_enemy)
from scriptfall.game.dungeon.generation import DungeonGenerator
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from scriptfall.game.stats import StatModifier


def entered(seed=1):
    g = Simulation('warrior', seed, start='town', progression=Progression(40))
    g.world.normal_completed.add(7)
    g.commands.submit(EnterDungeon(seed=seed, tier=7, challenge=1))
    g.tick()
    assert g.world.kind == 'dungeon'
    return g


def test_registry_and_immutable_public_observations():
    assert len(MUTATORS) == 6
    assert all(m.id == id and m.name and m.description and m.challenge in (1, 2) for id,m in MUTATORS.items())
    g = entered(); scriptfall.bind(g)
    observed = scriptfall.world.mutators()
    assert observed == views(g.world.mutator_ids)
    if observed:
        with pytest.raises(FrozenInstanceError): observed[0].name = 'changed'
    assert scriptfall.world.mutator_challenge() == challenge_value(g.world.mutator_ids)
    assert scriptfall.world.mutator_reward_percent() == reward_percent(g.world.mutator_ids)


@pytest.mark.parametrize('count', range(4))
def test_selection_counts_repeatability_budget_and_independent_stream(count):
    seed = next(s for s in range(100) if len(select(s,7,1)) == count)
    ids = select(seed,7,1)
    assert ids == select(seed,7,1)
    assert len(set(ids)) == count and challenge_value(ids) <= 6
    assert select(seed,7,0) == select(seed,10,1) == ()
    layout = DungeonGenerator(seed,tier=7).generate()
    prepared = prepare_layout(layout,ids)
    assert prepared.terrain == layout.terrain and prepared.objects == layout.objects
    assert prepare_layout(layout,()) is layout


@pytest.mark.parametrize('ids', [('unknown',), ('ironclad','ironclad'), tuple(MUTATORS)])
def test_invalid_selection(ids):
    with pytest.raises(ValueError): validate(ids)


def test_all_pairs_triples_and_budget_boundary():
    for count in (2,3):
        for ids in combinations(MUTATORS,count):
            assert validate(ids) == ids
            assert reward_percent(ids) <= 130
    assert challenge_value(('relentless','elite_vanguard','restless_ground')) == 6
    assert reward_percent(('relentless','elite_vanguard','restless_ground')) == 130


@pytest.mark.parametrize('seconds,expected', [(1,.8),(.3,.4),(2,1.6)])
def test_recovery_floor(seconds,expected):
    assert recovery(seconds,('relentless',)) == expected
    assert recovery(seconds,()) == seconds


@pytest.mark.parametrize('cls', CLASSES)
def test_resource_effective_path_and_cleanup_all_classes(cls):
    g=Simulation(cls,start='town',progression=Progression(40))
    g.player.stats.recalculate((StatModifier('resource_regeneration',flat=2,percent=.5),))
    g.sync_effect_stats(); normal=g.player.stats.derived.resource_regeneration
    g.world.mutator_ids=('drought','thin_vials','ironclad')
    g.sync_effect_stats()
    assert g.player.stats.derived.resource_regeneration == pytest.approx(normal*.8)
    g.sync_effect_stats()
    assert g.player.stats.derived.resource_regeneration == pytest.approx(normal*.8)
    g.world.town();g.sync_effect_stats()
    assert g.player.stats.derived.resource_regeneration == normal
    base=Simulation(cls).player.stats.derived.resource_regeneration
    if cls=='barbarian': assert base==0


def test_thin_vials_run_only_inventory_cooldown_contract():
    g=Simulation(start='town');g.world.mutator_ids=('thin_vials',)
    g.consumables.quantities['health_potion']=2
    g.player.hp=1;hp=g.player.max_hp
    g.consumables.execute(g,UseConsumable('health_potion'))
    assert g.player.hp == pytest.approx(1+hp*.24)
    assert g.consumables.quantities['health_potion']==1
    assert g.consumables.cooldowns['health_potion']==30
    g.world.town();g.consumables.cooldowns['health_potion']=0;g.player.hp=1
    g.consumables.execute(g,UseConsumable('health_potion'))
    assert g.player.hp==pytest.approx(1+hp*.30)


def test_elites_and_defense_keep_geometry_hp_and_two_affix_cap():
    layout=DungeonGenerator(42,tier=7).generate()
    prepared=prepare_layout(layout,('elite_vanguard',))
    old=sum(bool(m.elite) for m in layout.monsters)
    ordinary=sum(not m.elite and not m.elite_modifiers for m in layout.monsters[:-1])
    assert sum(bool(m.elite) for m in prepared.monsters)==old+ordinary*15//100
    for a,b in zip(layout.monsters,prepared.monsters):
        assert a.cell==b.cell and a.monster_id==b.monster_id
        assert len(b.elite_modifiers)<=2
        e=spawn_monster(1,b,layout.terrain);hp=e.max_hp;armor=e.stats.derived.armor
        # Existing percentage armor modifiers apply through the normal flat stat path.
        apply_enemy(e,('ironclad',))
        assert e.max_hp==hp and e.stats.derived.armor>=armor


@pytest.mark.parametrize('ids', [('drought',), ('relentless','elite_vanguard','restless_ground')])
@pytest.mark.parametrize('base', [0,1,19,20,101,100000])
def test_integer_reward_rounding(base,ids):
    assert reward_bonus(base,ids)==base*(reward_percent(ids)-100)//100


def test_exit_reward_exactly_once_and_failure_cleanup():
    g=entered();g.world.mutator_ids=('relentless','elite_vanguard','restless_ground')
    g.world.mutator_base_xp=101
    portal=next(o for o in g.world.objects.values() if o.kind=='exit')
    portal.state='active';g.player.x,g.player.y=g.world.terrain.center(portal.cell)
    before=g.paragon.xp
    g.commands.submit(ExitDungeon());g.tick()
    assert g.paragon.xp==before+30
    g.commands.submit(ExitDungeon());g.tick()
    assert g.paragon.xp==before+30 and g.events.count('mutator_reward')==1
    assert g.world.mutator_ids==() and g.world.mutator_base_xp==0
    g=entered();g.player.hp=0;g.recover_from_death()
    assert g.world.mutator_ids==() and g.world.mutator_base_xp==0


@pytest.mark.parametrize('cls', CLASSES)
@pytest.mark.parametrize('ids', list(combinations(MUTATORS,3)))
def test_all_triples_preserve_nine_class_basic_legal_actions(cls,ids):
    from tools.f16_measurements import fixture
    from scriptfall.game.commands import Attack
    g,e=fixture(cls)
    g.world.mutator_ids=ids;g.sync_effect_stats()
    g.player.x=e.x-12;g.player.y=e.y
    g.player.stats.resource=0
    g.player.stats.health=1e9
    for _ in range(120): g.tick()
    e.stats.health=e.stats.derived.max_health
    before=e.hp
    g.commands.submit(Attack(e.id));g.tick()
    assert e.hp < before, (cls,ids,list(g.logs))
    if cls=='barbarian': assert g.player.stats.resource>0


def test_hazard_recovery_caps_and_unchanged_brute_warning():
    from tools.f18_measurements import initialized, IDS
    from scriptfall.game.monsters.ai import SLAM_WARNING
    g=initialized('warrior',IDS,('arcane_zone',))
    g.world.mutator_ids=('restless_ground','relentless','ironclad')
    g.player.stats.health=1e9
    for _ in range(600):
        g.tick()
        assert len(g.ai.ground_effects)<=len(g.enemies)
        for e in g.enemies:
            b=g.ai.brains.get(e.id)
            if b and e.monster_id=='cinder_hexer': assert b.special_cooldown<=6
            if b and b.special_position is not None: assert b.special_remaining<=SLAM_WARNING
    assert SLAM_WARNING==1.2


@pytest.mark.parametrize('objective', ['boss_hunt','purge','seal_breaker'])
def test_objective_inputs_unchanged_and_zero_run_rng(objective):
    from scriptfall.game.dungeon.world import WorldState
    from scriptfall.game.dungeon.generation import DungeonConfig
    from scriptfall.game.challenges import modify_layout
    from scriptfall.game.dungeon.events import add_events
    config=DungeonConfig(objective=objective)
    seed=next(s for s in range(100) if not select(s,7,1))
    w=WorldState('town');w.enter(seed,config,7,challenge=1)
    expected=add_events(modify_layout(DungeonGenerator(seed,config,7).generate(),1))
    assert w.layout==expected and w.mutator_ids==()
    assert w.objective is None  # Actual Trials retain their existing boss-only contract.
    normal=WorldState('town');normal.enter(seed,config,7)
    assert normal.objective.kind==objective and normal.mutator_ids==()


def test_defensive_windows_remain_finite_and_no_immunity():
    from tools.f16_measurements import fixture
    from scriptfall.game.combat.effects import StatusEffect
    from scriptfall.game.commands import Attack
    g,e=fixture('warrior',('warden',))
    apply_enemy(e,('ironclad',));g.world.mutator_ids=('ironclad',)
    g.player.x=e.x-12;g.player.y=e.y
    e.effects.extend([StatusEffect('warden_active',2,e.id,2,1),StatusEffect('keeper_cover',1,102,1,1)])
    hp=e.hp;g.commands.submit(Attack(e.id));g.tick()
    assert 0<e.hp<hp
    for _ in range(180): g.tick()
    assert not any(x.id=='keeper_cover' for x in e.effects)


def test_completion_xp_level_paragon_boundary_and_cap():
    from scriptfall.game.progression import XP_TABLE
    from scriptfall.game.paragon import PARAGON_CAP
    g=Simulation(progression=Progression(39,XP_TABLE[38]-1))
    bonus=reward_bonus(101,('relentless','elite_vanguard','restless_ground'))
    g.grant_xp(bonus,'Dungeon Mutators')
    assert g.progression.level==40 and g.paragon.xp==29
    from scriptfall.game.paragon import Paragon
    g.paragon=Paragon(PARAGON_CAP)
    before=g.paragon.xp;g.grant_xp(bonus,'Dungeon Mutators')
    assert g.paragon.xp==before


def test_optional_combat_uses_rules_but_event_payout_is_separate():
    from scriptfall.game.dungeon.events import prepare_guardians, reward
    from scriptfall.game.dungeon.world import WorldObject
    from scriptfall.game.items.currency import Gold
    g=entered(42)
    obj=next(o for o in g.world.objects.values() if o.kind=='event')
    obj.effect='elite_hunt'
    g.world.mutator_ids=()
    base=prepare_guardians(g,obj)
    g.world.mutator_ids=('elite_vanguard','ironclad','drought')
    modified=prepare_guardians(g,obj)
    assert all(len(e.elite_modifiers)==2 for e in modified)
    assert all(a.max_hp==b.max_hp and b.stats.derived.armor>a.stats.derived.armor for a,b in zip(base,modified))
    g.items.ground.clear();reward(g,obj,'elite',2)
    assert sum(x.item.amount for x in g.items.ground.values() if isinstance(x.item,Gold))==70
    assert g.world.mutator_base_xp==0  # Explicit encounter payout is outside combat XP.


def test_ui_preview_all_triplets_fit_existing_canvas():
    import pygame
    from scriptfall.ui.fonts import ui_font
    pygame.font.init();font=ui_font(12)
    for combo in combinations(MUTATORS.values(),3):
        y=38
        for rule in combo:
            y+=12;line=''
            for word in rule.description.split():
                candidate=(line+' '+word).strip()
                if font.size(candidate)[0]>342:
                    assert font.size(line)[0]<=342
                    y+=12;line=word
                else:line=candidate
            assert font.size(line)[0]<=342
            y+=16
        assert y<=206

