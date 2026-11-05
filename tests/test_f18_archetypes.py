"""F18 deterministic combat, composition and lifecycle contracts."""
from dataclasses import replace
from math import dist
from unittest.mock import patch
import json
from pathlib import Path
import pytest
from tests.support.f16_encounters import fixture, step, kill, AFFIXES
from scriptfall.game.monsters.archetypes import IDS, WEIGHTS, SUPPORT_CAP
from scriptfall.game.monsters.definitions import MONSTERS
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.monsters.ai import GroundEffect
from scriptfall.game.dungeon.generation import DungeonGenerator, MonsterPlacement
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.combat.actions import apply_damage
from scriptfall.game.combat.damage import DamageRequest
from scriptfall.game.skills import DamageType
from scriptfall.game.commands import Evade, CastSkill
import scriptfall.game.dungeon.navigation as nav


def add(g, kind='skeleton', cell=(4, 2), affixes=()):
    e = spawn_monster(102 + len(g.enemies), MonsterPlacement(kind, cell, 0, elite_modifiers=affixes), g.world.terrain)
    e.cooldown = 100
    g.enemies.append(e)
    return e


@pytest.mark.parametrize('kind', IDS)
def test_catalog_scaling_metadata(kind):
    assert len(MONSTERS) == 18 and len(set(MONSTERS)) == 18
    d = MONSTERS[kind]
    assert not d.boss and d.xp == 20 and d.loot_profile == 'normal'
    g, e, _ = fixture(kind=kind)
    assert e.hp > 0 and e.stats.derived.attack_speed > 0
    scaled = spawn_monster(200, MonsterPlacement(kind, (3, 2), 0, level=40, tier=10), g.world.terrain)
    assert scaled.max_hp > e.max_hp
    manifest = json.loads(Path('src/scriptfall/assets/manifest.json').read_text())
    assert Path('src/scriptfall/assets', manifest['sprites'][kind]).is_file()
    actor = manifest['actors'][kind]
    assert actor == manifest['actors'][{'bone_skirmisher':'skeleton_archer','ossuary_brute':'zombie','cinder_hexer':'cultist','crypt_keeper':'bone_knight'}[kind]]
    assert all(state in actor['states'] for state in ('idle', 'walk', 'attack'))


@pytest.mark.parametrize('theme', WEIGHTS)
@pytest.mark.parametrize('tier', (1, 3, 8))
def test_spawn_substitution_boundaries(theme, tier):
    counts = dict.fromkeys(IDS, 0)
    for seed in range(24):
        with patch('scriptfall.game.monsters.archetypes.compose', side_effect=lambda x:x):
            old = DungeonGenerator(seed, theme=theme, tier=tier).generate()
        new = DungeonGenerator(seed, theme=theme, tier=tier).generate()
        assert new == DungeonGenerator(seed, theme=theme, tier=tier).generate()
        assert replace(new, monsters=old.monsters) == old
        assert len(new.monsters) == len(old.monsters)
        changed = {}
        for a, b in zip(old.monsters, new.monsters):
            assert replace(b, monster_id=a.monster_id) == a
            if a.monster_id != b.monster_id:
                assert b.monster_id in IDS
                counts[b.monster_id] += 1
                changed[b.room_id] = changed.get(b.room_id, 0) + 1
        assert all(n == 1 for n in changed.values())
        for room in changed:
            assert any(m.monster_id not in IDS for m in new.monsters if m.room_id == room)
    assert all(counts.values())


def test_skirmisher_attack_reposition_finite_legal_and_melee_fightable():
    g,e,b = fixture(kind=IDS[0]); e.cooldown=0
    step(g); assert e.cooldown > 0
    step(g); assert b.tactical_goal is not None
    goal=b.tactical_goal; origin=(e.x,e.y)
    assert dist(origin,goal) <= 24
    assert g.world.terrain.can_stand(*goal,g.world.closed_doors)
    step(g,60)
    assert b.tactical_goal is None and b.tactical_cooldown > 2
    assert dist(origin,(e.x,e.y)) <= e.stats.derived.movement_speed * .75 + 1
    assert e.distance(g.player) <= e.reach


def test_skirmisher_failed_goal_retains_f15_retry_then_falls_back():
    g,e,b = fixture(kind=IDS[0]); b.tactical_goal=(0.,0.); b.tactical_remaining=.75; b.tactical_cooldown=4
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=nav.find_path) as search:
        step(g,44)
        assert search.call_count == 3
        assert g.navigator.routes[e.id].failed
        step(g,2)
        assert b.tactical_goal is None and e.id not in g.navigator.routes
        assert search.call_count == 3


@pytest.mark.parametrize('cls', ('warrior','knight'))
@pytest.mark.parametrize('mode', ('normal','away','evade','guard'))
def test_brute_warning_single_resolution_recovery(cls,mode):
    g,e,b = fixture(kind=IDS[1],cls=cls)
    g.player.x=e.x-16;g.player.y=e.y
    if mode == 'guard':
        g.player.effects.append(StatusEffect('shield_guard',5,0,5,1,direction=(1,0)))
    hp=g.player.hp
    step(g,72); assert g.player.hp==hp and b.special_position is not None
    if mode == 'away': g.player.y += 48
    if mode == 'evade': g._command(Evade(0,1))
    step(g)
    assert b.special_position is None and b.state == 'recovery'
    if mode in ('away','evade'): assert g.player.hp == hp
    else: assert g.player.hp < hp
    after=g.player.hp;step(g,30);assert g.player.hp==after
    assert b.special_cooldown > 4
    assert g.events.count('knight_guarded') == (1 if mode=='guard' else 0)


def test_brute_ordinary_attack_available_between_heavy_attacks():
    g,e,b=fixture(kind=IDS[1]);g.player.x=e.x-16;g.player.y=e.y
    b.special_cooldown=3;e.cooldown=0
    hp=g.player.hp;step(g);assert g.player.hp<hp and b.special_position is None


@pytest.mark.parametrize('affixes', ((),('arcane_zone',)))
def test_hexer_warning_hazard_cap_evade_guard_and_cleanup(affixes):
    g,e,b=fixture(affixes,kind=IDS[2],cls='knight')
    hp=g.player.hp;step(g)
    zone=g.ai.ground_effects[e.id]
    assert zone.label=='HEX WARNING' and zone.position==(g.player.x,g.player.y)
    assert zone.warning==1.2 and zone.active==3
    step(g,71);assert g.player.hp==hp
    g.player.effects.append(StatusEffect('shield_guard',5,0,5,1,direction=(1,0)))
    # Direct Evade immunity never suppresses hazard damage at resolution.
    g.evade.window=.2
    assert g.evade.active
    step(g);assert g.player.hp<hp and g.events.count('knight_guarded')==0
    for _ in range(600):
        step(g);assert len(g.ai.ground_effects)<=1
    kill(g,e);assert not g.ai.ground_effects
    g.enemies.clear();step(g);assert not g.ai.brains


@pytest.mark.parametrize('kind', IDS)
def test_hidden_target_not_used_to_acquire_tactics(kind):
    g,e,b=fixture(kind=kind)
    g.player.x,g.player.y=1000,1000
    step(g,10)
    assert b.tactical_goal is None and b.special_position is None and not g.ai.ground_effects
    assert g.snapshot().enemies == ()


def test_keeper_cap_nonstack_radius_and_source_cleanup():
    g,e,b=fixture(kind=IDS[3]);allies=[add(g,cell=(4,2)) for _ in range(6)]
    step(g)
    assert sum(any(s.id=='keeper_cover' for s in a.effects) for a in allies)==SUPPORT_CAP
    assert len(g.ai.supported[e.id])==SUPPORT_CAP
    e2=add(g,IDS[3],(3,3));step(g)
    assert all(sum(s.id=='keeper_cover' for s in a.effects)<=1 for a in allies)
    assert not g.player.effects and not e.effects and not e2.effects
    supported=next(a for a in allies if any(s.id=='keeper_cover' and s.source==e.id for s in a.effects))
    supported.x+=200;step(g)
    assert not any(s.id=='keeper_cover' for s in supported.effects)
    kill(g,e)
    assert not any(s.source==e.id and s.id=='keeper_cover' for a in allies for s in a.effects)
    g.enemies.remove(e2);step(g)
    assert not any(s.id=='keeper_cover' for a in allies for s in a.effects)
    assert not g.ai.supported


def test_keeper_mitigation_composes_with_warden_without_mutating_stats():
    g,e,b=fixture(kind=IDS[3]);ally=add(g,affixes=('warden',));step(g)
    stats=ally.stats.derived;hp=ally.hp
    event=apply_damage(DamageRequest(0,ally.id,DamageType.PHYSICAL,10,can_crit=False),g.player,ally,g.rng)
    expected=event.amount
    ally.effects.append(StatusEffect('warden_active',2,ally.id,2,1));ally.hp=hp
    event=apply_damage(DamageRequest(0,ally.id,DamageType.PHYSICAL,10,can_crit=False),g.player,ally,g.rng)
    assert event.amount==pytest.approx(expected*.5)
    kill(g,e);assert ally.stats.derived==stats
    assert not any(s.id=='keeper_cover' for s in ally.effects)


def keeper_fog_fixture():
    from tests.support.dungeon import arena, terrain
    g=arena()
    g.world.terrain=terrain(('############','#..........#','#..........#','#..........#','############'))
    g.player.x,g.player.y=g.world.terrain.center((4,2))
    g.world.discovered={(x,y) for y in range(5) for x in range(12)}
    keeper=add(g,'crypt_keeper',(10,2))
    ally=add(g,cell=(7,2))
    step(g)
    assert any(effect.source==keeper.id for effect in ally.effects)
    return g,keeper,ally


def test_effect_source_views_follow_visibility_without_mutating_ownership():
    from dataclasses import FrozenInstanceError
    g,keeper,ally=keeper_fog_fixture()
    g.player.effects.append(StatusEffect('elite_frozen',2,keeper.id,2,.5))
    observed=[]
    for cell,expected in (((1,2),'unseen'),((4,2),keeper.id),((1,2),'unseen')):
        g.player.x,g.player.y=g.world.terrain.center(cell)
        state=g.snapshot()
        victim=next(enemy for enemy in state.enemies if enemy.id==ally.id)
        cover=next(effect for effect in victim.effects if effect.id=='keeper_cover')
        assert cover.source==expected
        assert state.player.effects[0].source==expected
        observed.append(cover)
    assert [effect.source for effect in observed]==['unseen',keeper.id,'unseen']
    with pytest.raises(FrozenInstanceError):
        observed[0].source=keeper.id
    assert next(effect for effect in ally.effects if effect.id=='keeper_cover').source==keeper.id
    assert g.player.effects[0].source==keeper.id
    kill(g,keeper)
    assert not any(effect.id=='keeper_cover' for effect in ally.effects)


def test_discovery_and_death_events_do_not_expose_hidden_keeper_source():
    g,keeper,ally=keeper_fog_fixture()
    g.player.x,g.player.y=g.world.terrain.center((1,2))
    g.observe()
    spotted=next(event for event in g.events.views()
                 if event.type=='enemy_spotted' and event.target_id==ally.id)
    assert all(effect.source!=keeper.id for effect in spotted.data['enemy'].effects)
    assert next(effect for effect in spotted.data['enemy'].effects
                if effect.id=='keeper_cover').source=='unseen'
    kill(g,ally)
    died=next(event for event in g.events.views()
              if event.type=='enemy_died' and event.target_id==ally.id)
    assert next(effect for effect in died.data['enemy'].effects
                if effect.id=='keeper_cover').source=='unseen'
    assert not any(event.target_id==keeper.id for event in g.events.views()
                   if event.type=='enemy_spotted')


@pytest.mark.parametrize('kind', IDS)
@pytest.mark.parametrize('affix', AFFIXES)
def test_elite_generic_once_rewards_and_lifecycle(kind,affix):
    g,e,b=fixture((affix,),kind=kind)
    ally=add(g);step(g,240)
    assert len(g.ai.ground_effects)<=1
    event=kill(g,e);xp=g.progression.xp;loot=tuple(g.items.ground)
    g._record_damage(event)
    assert g.progression.xp==xp and tuple(g.items.ground)==loot and g.events.count('enemy_died')==1
    assert e.id not in g.ai.brains and e.id not in g.navigator.routes
    step(g,80)
    assert not any(s.id=='keeper_cover' and s.source==e.id for s in ally.effects)
    g.clear_navigation()
    assert not g.ai.brains and not g.ai.ground_effects and not g.ai.supported and not g.navigator.routes


@pytest.mark.parametrize('kind', IDS)
@pytest.mark.parametrize('killer', ['guard', 'spirit'])
def test_summoner_guard_spirit_target_and_owner_paragon_attribution(kind, killer):
    from tests.support.summoner import game, summon
    from scriptfall.game.commands import LearnSkill, EquipSkill, FocusMinions
    g=game(40,True)
    g._command(LearnSkill('summon_spirit'));g._command(EquipSkill('summon_spirit',2))
    g.world.enter(123,g.dungeon_config,1)
    g.player.x,g.player.y=g.world.terrain.center(g.world.layout.start)
    g.world.discover((g.player.x,g.player.y));g.enemies=[]
    guard=summon(g)
    spirit=summon(g,'summon_spirit')
    assert guard is not spirit and (guard.type, spirit.type) == ('guard', 'spirit')
    # Inspect both targeting decisions before the explicitly attributed lethal hit.
    guard.actor.cooldown = spirit.actor.cooldown = 1
    e=spawn_monster(1000,MonsterPlacement(kind,g.world.terrain.cell(guard.actor.x,guard.actor.y),-1),g.world.terrain)
    g.enemies=[e];g._command(FocusMinions(e.id));g.minions.update(g,.01)
    assert all(m.target_id==e.id for m in (guard,spirit))
    assert not any(s.id=='keeper_cover' for m in g.minions.owned for s in m.actor.effects)
    attacker = guard if killer == 'guard' else spirit
    event=apply_damage(DamageRequest(attacker.actor.id,e.id,DamageType.PHYSICAL,99999,0),attacker.actor,e,g.rng)
    g._record_damage(event);xp=g.paragon.xp;loot=len(g.items.ground)
    assert xp>0 and loot>0
    g._record_damage(event)
    assert (g.paragon.xp,len(g.items.ground))==(xp,loot)
    assert g.events.count('enemy_died')==1


@pytest.mark.parametrize('kind', IDS)
def test_barbarian_drawback_and_assassin_mark_unchanged(kind):
    g,e,b=fixture(kind=kind,cls='barbarian')
    g.player.effects.append(StatusEffect('berserk',5,0,5,1))
    state=g.rng.getstate();boost=g.enemy_damage(e,DamageType.PHYSICAL)
    g.player.effects.clear();g.rng.setstate(state);plain=g.enemy_damage(e,DamageType.PHYSICAL)
    assert boost.amount==pytest.approx(plain.amount*1.2)
    g,e,b=fixture(kind=kind,cls='assassin')
    g._cast(CastSkill('patient_mark',target_id=e.id))
    mark=g.skills.mechanics.mark;assert mark is not None
    g._command(Evade(1,0));assert g.skills.mechanics.mark is mark
    assert g.events.count('skill_cast')==1


@pytest.mark.parametrize('kind', IDS)
@pytest.mark.parametrize('objective', ('purge','boss_hunt','seal_breaker'))
def test_ordinary_objective_membership_and_reward_once(kind,objective):
    from tests.support.f17_themes import entered
    g=entered('winding_ossuary',objective=objective)
    e=next(e for e in g.enemies if not e.is_boss)
    replacement=spawn_monster(e.id,MonsterPlacement(kind,g.world.terrain.cell(e.x,e.y),0,level=e.level,tier=e.dungeon_tier),g.world.terrain)
    g.enemies[g.enemies.index(e)]=replacement;e=replacement
    before=g.world.objective.progress;required=g.world.objective.required
    assert objective!='purge' or e.id in g.world.objective.remaining
    event=kill(g,e);progress=g.world.objective.progress
    assert progress==before+(objective=='purge')
    xp=g.progression.xp;loot=tuple(g.items.ground)
    g._record_damage(event)
    assert g.world.objective.progress==progress and g.world.objective.required==required
    assert (g.progression.xp,tuple(g.items.ground))==(xp,loot)


@pytest.mark.parametrize('kind', IDS)
def test_removal_cleanup_does_not_retain_enemy(kind):
    import weakref, gc
    g,e,b=fixture(kind=kind);step(g,20)
    ref=weakref.ref(e);g.enemies.clear();step(g);del e;gc.collect()
    assert ref() is None
    assert not g.ai.brains and not g.ai.ground_effects and not g.ai.supported and not g.navigator.routes


@pytest.mark.parametrize('kind', IDS)
@pytest.mark.parametrize('affix', ('fast','armored','vampiric','fire_enchanted','frozen','teleporting'))
def test_legacy_elite_legality_and_behavior(kind,affix):
    if kind=='bone_skirmisher' and affix=='teleporting':
        with pytest.raises(ValueError,match='Skirmisher requires ordinary movement'):
            fixture((affix,),kind=kind)
        return
    g,e,b=fixture((affix,),kind=kind);step(g,300)
    assert e.hp>0 and len(g.ai.ground_effects)<=1
    g.clear_navigation()
    assert not g.ai.brains and not g.ai.supported and not g.ai.ground_effects


@pytest.mark.parametrize('trial', (4,7,13,15))
def test_trial_affix_reassignment_preserves_legality_counts_and_determinism(trial):
    from scriptfall.game.challenges import modify_layout
    for seed in range(24):
        normal=DungeonGenerator(seed,tier=7).generate()
        layout=modify_layout(normal,trial)
        assert layout==modify_layout(normal,trial)
        for m in layout.monsters:
            assert len(m.elite_modifiers)==len(set(m.elite_modifiers))<=2
            e=spawn_monster(100,m,layout.terrain)
            assert e.hp>0
            if m.monster_id=='bone_skirmisher':assert 'teleporting' not in m.elite_modifiers


def test_schema16_save_discards_all_f18_transients(tmp_path):
    from scriptfall.application import Application
    from scriptfall.game.commands import EnterDungeon
    app=Application.open(tmp_path/'isolated.db',class_id='warrior')
    g=app.simulation;g._command(EnterDungeon(seed=42,theme='ashen_catacombs'))
    assert g.world.kind=='dungeon'
    g.enemies=[]
    for kind in IDS:add(g,kind)
    for e in g.enemies:
        from scriptfall.game.monsters.ai import Brain
        g.ai.brains[e.id]=Brain((e.x,e.y),tactical_goal=(e.x+16,e.y),special_position=(e.x,e.y),special_remaining=1)
    g.ai.ground_effects[g.enemies[2].id]=GroundEffect(g.enemies[2],(g.player.x,g.player.y),'HEX WARNING',active=3)
    assert app.save();app.close()
    app=Application.open(tmp_path/'isolated.db');g=app.simulation
    assert g.world.kind=='town'
    assert not g.ai.brains and not g.ai.ground_effects and not g.ai.supported and not g.navigator.routes
    assert not any(e.monster_id in IDS for e in g.enemies)
    app.close()
    import sqlite3
    with sqlite3.connect(tmp_path/'isolated.db') as db:
        assert db.execute('select version from schema_version').fetchone() == (17,)


def test_brute_frozen_heavy_hit_procs_belong_to_minion_target():
    from tests.support.summoner import summon
    g,e,b=fixture(('frozen',),kind='ossuary_brute',cls='summoner')
    m=summon(g);m.actor.x,m.actor.y=e.x+8,e.y
    g.player.x,g.player.y=e.x-40,e.y
    b.special_position=e.x,e.y;b.special_remaining=1/60
    step(g)
    assert any(s.id=='elite_frozen' for s in m.actor.effects)
    assert not any(s.id=='elite_frozen' for s in g.player.effects)


def test_keeper_approaches_preferred_spacing_through_navigation():
    g,e,b=fixture(kind='crypt_keeper');g.player.x=24;e.x=74;g.player.y=e.y
    before=e.distance(g.player);step(g,60)
    assert e.distance(g.player)<before and e.distance(g.player)<=33
