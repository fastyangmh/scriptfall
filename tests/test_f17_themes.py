"""Fixed F17 geometry, placement, movement and compatibility contracts."""
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
from math import dist
from unittest.mock import patch

import pytest
from scriptfall.game.commands import (EnterDungeon, CastSkill, LearnSkill, EquipSkill,
    FocusMinions, RegroupMinions, Evade)
from scriptfall.game.dungeon.generation import DungeonConfig, DungeonGenerator, MonsterPlacement
from scriptfall.game.dungeon.themes import DUNGEON_THEMES, available_themes
from scriptfall.game.dungeon.events import prepare_guardians
from scriptfall.game.dungeon.pathfinding import find_path
from scriptfall.game.monsters.ai import Brain
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation, STEP
from scriptfall.scripting.api import WorldAPI
from tools.f17_measurements import SEEDS, THEMES, OBJECTIVES, topology

NEW = THEMES[1:]
OLD = json.loads((Path(__file__).parent/'data/f17_old_layouts.json').read_text())


def entered(theme, seed=7, objective='boss_hunt', cls='warrior', tier=3):
    g=Simulation(cls, seed, start='town',progression=Progression(20),dungeon_config=DungeonConfig(objective=objective))
    g._command(EnterDungeon(seed=seed,tier=tier,theme=theme))
    assert g.world.layout.theme==theme
    return g


def open_geometry(g):
    # Declared movement fixture: doors opened, terrain discovered, roster removed.
    for o in g.world.objects.values():
        if o.kind=='door': o.state='open'
    g.world.discovered={(x,y) for y in range(g.world.terrain.height) for x in range(g.world.terrain.width)}
    g.enemies=[];g.clear_navigation();g.world.changed()


def test_registry_stable_ids_and_level_selection():
    assert tuple(DUNGEON_THEMES)==('ashen_catacombs','infernal_crypt',*NEW)
    assert available_themes(1)==('ashen_catacombs',)
    assert available_themes(10)==tuple(DUNGEON_THEMES)
    assert [DUNGEON_THEMES[t].name for t in NEW]==['Winding Ossuary','Ember Halls']
    assert all(DUNGEON_THEMES[t].layout is None for t in THEMES[:1]+('infernal_crypt',))


@pytest.mark.parametrize('theme,seed,tier,digest',OLD)
def test_old_theme_layouts_exact(theme,seed,tier,digest):
    # F18 intentionally substitutes monster IDs after every historical draw.
    # Keep the historical golden intact and check all unchanged facts exactly.
    with patch('scriptfall.game.monsters.archetypes.compose', side_effect=lambda layout: layout):
        layout=DungeonGenerator(seed,tier=tier,theme=theme).generate()
    assert sha256(repr(asdict(layout)).encode()).hexdigest()==digest
    current=DungeonGenerator(seed,tier=tier,theme=theme).generate()
    assert replace(current, monsters=layout.monsters)==layout
    assert len(current.monsters)==len(layout.monsters)
    for old, new in zip(layout.monsters, current.monsters):
        assert replace(new, monster_id=old.monster_id)==old


@pytest.mark.parametrize('theme',NEW)
@pytest.mark.parametrize('seed',SEEDS)
@pytest.mark.parametrize('objective',OBJECTIVES)
def test_deterministic_placements_objectives_and_fog(theme,seed,objective):
    a,b=entered(theme,seed,objective),entered(theme,seed,objective)
    assert a.world.layout==b.world.layout
    assert a.world.objective.view()==b.world.objective.view()
    assert [(o.kind,o.cell,o.effect) for o in a.world.objects.values()]==[(o.kind,o.cell,o.effect) for o in b.world.objects.values()]
    w=a.world;l=w.layout
    for cell in [l.start,l.exit]+[m.cell for m in l.monsters]+[o.cell for o in w.objects.values()]:
        assert find_path(l.terrain,l.start,cell)
        assert l.terrain.can_stand(*l.terrain.center(cell),frozenset())
    seals=[o for o in w.objects.values() if o.kind=='seal']
    assert len(seals)==(3 if objective=='seal_breaker' else 0)
    api=WorldAPI(a.snapshot,a.commands.submit)
    assert not api.seals()
    for o in w.objects.values():
        if o.kind in ('seal','event'):
            assert o.cell not in {m.cell for m in l.monsters}
            assert o.cell not in (l.start,l.exit)
            if o.cell not in w.discovered:
                assert not api.path_to(*w.terrain.center(o.cell))
    if objective=='purge':
        assert w.objective.required==len(l.monsters)
        assert w.objective.remaining=={e.id for e in a.enemies}


@pytest.mark.parametrize('theme',NEW)
def test_bounded_rejection_and_explicit_host_config(theme):
    config=DungeonConfig(width=20,height=20,min_rooms=4,max_rooms=4,min_room_size=9,max_room_size=9,attempts=11)
    generator=DungeonGenerator(7,config,theme=theme)
    assert generator.config==config
    from random import Random
    with patch('scriptfall.game.dungeon.generation.Random',wraps=Random) as rng:
        for _ in range(2):
            with pytest.raises(ValueError,match='Cannot fit minimum room count'):
                generator.generate()
        assert rng.call_count==2  # No recursive/whole-map regeneration.


def test_fixed_matrix_topology_differences():
    from statistics import mean
    rows={t:[topology(DungeonGenerator(s,theme=t).generate()) for s in SEEDS] for t in THEMES}
    area=lambda t:mean(r['mean_room_area'] for r in rows[t])
    assert area(NEW[0])<area(THEMES[0])<area(NEW[1])
    assert all(r['planned_alternate_links']==1 for r in rows[NEW[0]])
    assert all(r['planned_alternate_links']==4 for r in rows[NEW[1]])
    assert mean(r['walkable_tiles'] for r in rows[NEW[1]])>mean(r['walkable_tiles'] for r in rows[NEW[0]])
    assert all(sum(r['corridor_branch_cells'] for r in rows[t])>0 for t in NEW)


@pytest.mark.parametrize('theme',NEW)
@pytest.mark.parametrize('effect',('blood_altar','cursed_cache','gold_wager','elite_hunt','trial_chamber'))
def test_optional_content_room_capacity_and_paths(theme,effect):
    g=entered(theme,123,'purge');w=g.world
    obj=next(o for o in w.objects.values() if o.kind=='event')
    obj.effect=effect
    room=next(r for r in w.layout.rooms if r.contains(obj.cell))
    # Room entry through ordinary doors; retained initial occupants are respected.
    for o in w.objects.values():
        if o.kind=='door':o.state='open'
    g.player.x,g.player.y=w.terrain.center(obj.cell)
    initial=set(w.objective.remaining)
    if effect in ('cursed_cache','elite_hunt','trial_chamber'):
        for wave in ((1,2) if effect=='trial_chamber' else (0,)):
            guardians=prepare_guardians(g,obj,wave)
            assert len(guardians)==(3 if effect=='cursed_cache' else 2)
            for e in guardians:
                cell=w.terrain.cell(e.x,e.y)
                assert room.contains(cell)
                assert find_path(w.terrain,cell,obj.cell,w.closed_doors)
                assert w.terrain.can_stand(e.x,e.y,w.closed_doors)
    assert w.objective.remaining==initial


@pytest.mark.parametrize('theme',NEW)
@pytest.mark.parametrize('actor_kind',('player','enemy','guard','spirit'))
def test_actors_traverse_all_room_routes_without_evade(theme,actor_kind):
    g=entered(theme,cls='summoner' if actor_kind in ('guard','spirit') else 'warrior');open_geometry(g);w=g.world
    actor=g.player
    if actor_kind=='enemy':
        actor=spawn_monster(g.next_enemy_id(),MonsterPlacement('skeleton',w.layout.start,0),w.terrain)
    elif actor_kind in ('guard','spirit'):
        if actor_kind=='spirit':
            w.kind='town';g._command(LearnSkill('summon_spirit'));g._command(EquipSkill('summon_spirit',2));w.kind='dungeon'
        g._command(CastSkill('summon_'+actor_kind));actor=g.minions.owned[-1].actor
    for room in w.layout.rooms[1:]:
        goal=w.terrain.center(room.center)
        for _ in range(12000):
            g.navigator.advance(actor,goal,STEP,w,g._move,player=actor_kind=='player')
            if dist((actor.x,actor.y),goal)<2:break
        else:pytest.fail('bounded player route did not finish')
        assert dist((actor.x,actor.y),goal)<2
    assert g.events.count('evade_started')==0
    g.clear_navigation();assert not g.navigator.routes


@pytest.mark.parametrize('theme',NEW)
@pytest.mark.parametrize('kind',('guard','spirit'))
def test_minion_focus_regroup_target_replacement_and_cleanup(theme,kind):
    g=entered(theme,cls='summoner');open_geometry(g);w=g.world
    if kind=='spirit':
        # Learning/equipping is town-only; initialized fixture returns to dungeon.
        w.kind='town';g._command(LearnSkill('summon_spirit'));g._command(EquipSkill('summon_spirit',2));w.kind='dungeon'
    g._command(CastSkill('summon_'+kind));m=g.minions.owned[-1]
    room=w.layout.rooms[1]
    e=spawn_monster(g.next_enemy_id(),MonsterPlacement('skeleton',room.center,room.id),w.terrain)
    g.enemies=[e]
    # Visible focus target; navigation is through the actual generated terrain.
    g.player.x,g.player.y=w.terrain.center((room.x+1,room.y+1))
    g._command(FocusMinions(e.id));g.minions.update(g,STEP)
    assert g.minions.focus==e.id
    g._command(RegroupMinions());assert m.actor.id not in g.navigator.routes
    g._command(FocusMinions(e.id));e.hp=0;g.minions.update(g,STEP)
    assert g.minions.focus is None
    m.actor.hp=0;g.minions.reconcile(g)
    assert not g.minions.owned and m.actor.id not in g.navigator.routes
    g.clear_navigation();assert not g.navigator.routes


@pytest.mark.parametrize('theme',NEW)
def test_failed_search_cadence_and_evade_collision(theme):
    g=entered(theme);open_geometry(g);w=g.world
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=find_path) as search:
        for _ in range(60):
            assert not g.navigator.advance(g.player,w.terrain.center((0,0)),STEP,w,g._move)
        assert 1<=search.call_count<=4
    assert len(g.navigator.routes)<=1
    assert not any(r.points for r in g.navigator.routes.values())
    room=w.layout.rooms[0]
    g.player.x,g.player.y=w.terrain.center((room.x,room.y))
    g._command(Evade(-1,0))
    for _ in range(20):g.tick()
    assert w.terrain.can_stand(g.player.x,g.player.y,w.closed_doors)
    g.clear_navigation();assert not g.navigator.routes


@pytest.mark.parametrize('theme',NEW)
@pytest.mark.parametrize('affix',('volatile','warden','pursuer','arcane_zone'))
def test_f16_affixes_on_generated_geometry(theme,affix):
    g=entered(theme);open_geometry(g);w=g.world;r=w.layout.rooms[0]
    e=spawn_monster(g.next_enemy_id(),MonsterPlacement('skeleton',(r.x+2,r.y+2),r.id,elite_modifiers=(affix,)),w.terrain)
    g.enemies=[e];e.cooldown=100
    g.player.x,g.player.y=w.terrain.center((r.x+3,r.y+2))
    g.ai.brains[e.id]=Brain((e.x,e.y))
    if affix=='volatile':
        g.ai.enemy_died(g,e);e.hp=0
        assert len(g.ai.ground_effects)==1
        assert w.terrain.can_stand(*next(iter(g.ai.ground_effects.values())).position,w.closed_doors)
    for _ in range(250):g.tick()
    for hazard in g.ai.ground_effects.values():
        assert w.terrain.can_stand(*hazard.position,w.closed_doors)
    if affix in ('warden','pursuer'):
        assert any(s.id.startswith(affix+'_') for s in e.effects)
    if affix=='arcane_zone':assert e.id in g.ai.ground_effects
    g.enemies=[];g.clear_navigation()
    assert not g.ai.ground_effects and not g.ai.brains and not g.navigator.routes


@pytest.mark.parametrize('theme',NEW)
def test_existing_art_and_audio_assets_resolve(theme):
    from scriptfall.ui.assets import Assets
    assets=Assets();family=DUNGEON_THEMES[theme].asset_theme
    for kind in ('floor','wall'):
        for variant in range(3):assert assets.path('sprites',f'{family}_{kind}_{variant}').is_file()
    assert assets.path('sounds',family).is_file()


@pytest.mark.parametrize('theme',NEW)
@pytest.mark.parametrize('objective',OBJECTIVES)
def test_mandatory_completion_keeps_optional_content_optional(theme,objective):
    from scriptfall.game.combat.damage import DamageEvent
    from scriptfall.game.skills import DamageType
    from scriptfall.game.commands import Interact
    g=entered(theme,objective=objective)
    for enemy in tuple(g.enemies):
        enemy.hp=0
        g._record_damage(DamageEvent(0,enemy.id,DamageType.PHYSICAL,10000,False))
    for seal in tuple(g.world.objects.values()):
        if seal.kind=='seal':
            g.player.x,g.player.y=g.world.terrain.center(seal.cell)
            g.world.discover((g.player.x,g.player.y))
            g._command(Interact(seal.id))
    assert g.world.objective.completed
    assert g.events.count('objective_completed')==1
    assert all(o.state in ('unused','available') for o in g.world.objects.values() if o.kind=='event')


@pytest.mark.parametrize('theme',NEW)
def test_grave_warden_or_ash_tyrant_geometry_and_behavior(theme):
    g=entered(theme);w=g.world
    boss=next(e for e in g.enemies if e.is_boss)
    expected=DUNGEON_THEMES[theme].boss_id
    assert boss.monster_id==expected
    # Initialized engaged boss fixture in its unmodified generated room.
    g.enemies=[boss]
    for o in w.objects.values():
        if o.kind=='door':o.state='open'
    r=w.layout.rooms[w.layout.boss_room]
    g.player.x,g.player.y=w.terrain.center((r.center[0]+1,r.center[1]))
    boss.cooldown=100
    if expected=='grave_warden':boss.hp=boss.max_hp/2
    for _ in range(240):g.tick()
    if expected=='grave_warden':
        assert g.ai.brains[boss.id].phase==2
        assert sum(e.type=='boss_ability' and e.data.get('ability')=='phase_2' for e in g.events.views())==1
    for e in g.enemies:
        assert w.terrain.can_stand(e.x,e.y,w.closed_doors)
    g.enemies=[];g.clear_navigation()
    assert not g.ai.brains and not g.navigator.routes and not g.ai.ground_effects


@pytest.mark.parametrize('theme',NEW)
def test_save_generic_theme_id_and_town_only_restore(tmp_path,theme):
    from scriptfall.application import Application
    app=Application.open(tmp_path/'isolated.db',class_id='warrior')
    app.simulation=Simulation('warrior',7,start='town',progression=Progression(20))
    app.simulation._command(EnterDungeon(seed=7,theme=theme))
    assert app.simulation.world.layout.theme==theme
    assert app.save()
    app.close()
    loaded=Application.open(tmp_path/'isolated.db')
    assert loaded.simulation.world.kind=='town' and loaded.simulation.world.layout is None
    assert loaded.runs[-1].theme==theme
    loaded.close()


@pytest.mark.parametrize('theme',NEW)
def test_world_render_uses_existing_tiles_without_display(theme):
    import pygame
    from scriptfall.ui.presentation import Presentation
    from scriptfall.ui.world import draw_world
    pygame.font.init()
    try:
        g=entered(theme)
        state=g.snapshot()
        presentation=Presentation(audio=False)
        presentation.update(state)
        draw_world(pygame.Surface((360,210)),state,pygame.font.Font(None,12),presentation)
    finally:pygame.font.quit()
