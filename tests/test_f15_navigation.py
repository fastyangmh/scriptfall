"""Navigation contracts measured in calls/state, never wall-clock budgets."""
from unittest.mock import patch
import pytest
from scriptfall.game.dungeon.navigation import Navigator
from scriptfall.game.dungeon.pathfinding import find_path
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.world import WorldState, WorldObject
from scriptfall.game.simulation import Simulation, STEP
from scriptfall.game.commands import MoveTo, Evade, CastSkill, LearnSkill, EquipSkill, FocusMinions, RegroupMinions
from scriptfall.game.progression import Progression
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.monsters.ai import Brain


def fixture(rows=('########', '#......#', '#......#', '########')):
    g=Simulation(start='town');g.enemies=[];w=g.world;w.kind='dungeon';w.objects={}
    w.terrain=TileMap(len(rows[0]),len(rows),16,tuple(tuple(Tile.WALL if c=='#' else Tile.DOOR if c=='D' else Tile.FLOOR for c in r) for r in rows))
    w.discovered={(x,y) for y in range(len(rows)) for x in range(len(rows[0]))}
    g.player.x,g.player.y=w.terrain.center((1,1))
    return g


def advance(g,cell=(6,1),**kwargs):
    return g.navigator.advance(g.player,g.world.terrain.center(cell),STEP,g.world,g._move,**kwargs)


@pytest.mark.parametrize('goal,reachable',[((6,1),True),((0,0),False),((1,1),True)])
def test_search_contract(goal,reachable):
    g=fixture();path=find_path(g.world.terrain,(1,1),goal)
    assert bool(path)==reachable
    if reachable:assert path[0]==(1,1) and path[-1]==goal


def test_unchanged_destination_reuses_route():
    g=fixture()
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=find_path) as search:
        for _ in range(60):assert advance(g,player=True)
        assert search.call_count==1


def test_unreachable_retry_is_bounded_and_door_change_retries_immediately():
    g=fixture(('########','#..D...#','########'))
    door=WorldObject('d','door','Door',(3,1),'closed');g.world.objects={'d':door}
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=find_path) as search:
        for _ in range(60):assert not advance(g)
        assert 1<=search.call_count<=4
        calls=search.call_count;door.state='open';g.world.changed()
        assert advance(g) and search.call_count==calls+1


def test_failed_replan_releases_old_waypoints():
    g=fixture(('########','#..D...#','########'))
    assert advance(g)
    g.world.objects={'d':WorldObject('d','door','Door',(3,1),'closed')};g.world.changed()
    assert not advance(g)
    route=g.navigator.routes.get(g.player.id)
    assert route is None or not route.points


@pytest.mark.parametrize('change', ['terrain','world','run','doors','knowledge','movement','displacement'])
def test_route_invalidates_actual_inputs(change):
    g=fixture();assert advance(g,player=True)
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=find_path) as search:
        if change=='terrain':g.world.terrain=TileMap(8,4,16,g.world.terrain.tiles)
        elif change=='world':
            old=g.world;g.world=WorldState();g.world.terrain=old.terrain;g.world.discovered=set(old.discovered)
        elif change=='run':g.world.run+=1
        elif change=='doors':g.world.objects={'d':WorldObject('d','door','Door',(3,1),'closed')}
        elif change=='knowledge':g.world.discovered.remove((3,1))
        elif change=='displacement':g.player.x,g.player.y=g.world.terrain.center((1,2))
        assert advance(g,player=change!='movement')
        assert search.call_count==1
        if change in ('doors','knowledge'):
            assert all(g.world.terrain.cell(*p)!=(3,1) for p in g.navigator.routes[g.player.id].points)


def test_failure_retries_on_new_knowledge_and_changed_origin():
    g=fixture();g.world.discovered={(1,1)}
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=find_path) as search:
        assert not advance(g,player=True)
        g.world.discovered.update((x,y) for y in range(4) for x in range(8))
        assert advance(g,player=True);assert search.call_count==2
        g.navigator.clear(g.player.id)
        assert not advance(g,(0,0),player=True)
        g.player.x,g.player.y=g.world.terrain.center((2,1))
        assert not advance(g,(0,0),player=True);assert search.call_count==4


def test_chase_one_cell_tolerance_and_large_motion():
    g=fixture()
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=find_path) as search:
        assert advance(g,(5,1),chase=True)
        assert advance(g,(6,1),chase=True);assert search.call_count==1
        assert advance(g,(3,1),chase=True);assert search.call_count==2


def test_evade_cancels_navigation_without_search():
    g=fixture();g.commands.submit(MoveTo(*g.world.terrain.center((6,1))));g.tick()
    assert g.navigator.routes
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=find_path) as search:
        g.commands.submit(Evade(1,0));g.tick()
        assert g._destination is None and g.player.id not in g.navigator.routes
        g.tick();assert search.call_count==0


def test_dead_and_removed_enemy_routes_do_not_accumulate():
    g=fixture()
    for i in range(100):
        e=spawn_monster(i+1,MonsterPlacement('skeleton',(6,1),0),g.world.terrain)
        g.enemies=[e];g.ai.brains[e.id]=Brain((e.x,e.y),'chase');g.ai.update(g,STEP)
        assert e.id in g.navigator.routes
        e.hp=0;g.ai.update(g,STEP)
        assert e.id not in g.navigator.routes
        assert len(g.ai.brains)<=1 and len(g.navigator.routes)<=1
    g.enemies=[];g.ai.update(g,STEP);assert not g.ai.brains and not g.navigator.routes


def test_failed_destinations_retain_only_one_state_per_entity():
    g=fixture()
    for i in range(1000):assert not advance(g,(i+100,0))
    assert len(g.navigator.routes)<=1
    assert sum(len(r.points) for r in g.navigator.routes.values())==0
    g.clear_navigation();assert not g.navigator.routes


@pytest.mark.parametrize('kind',['guard','spirit'])
def test_minion_focus_regroup_death_and_transition_cleanup(kind):
    g=Simulation('summoner',7,start='town',progression=Progression(20));g.enemies=[]
    if kind=='spirit':g._command(LearnSkill('summon_spirit'));g._command(EquipSkill('summon_spirit',2))
    g._command(CastSkill('summon_'+kind));m=g.minions.owned[-1]
    m.actor.x,m.actor.y=g.player.x-48,g.player.y
    e=spawn_monster(1,MonsterPlacement('skeleton',(16,8),0),g.world.terrain);g.enemies=[e]
    g._command(FocusMinions(e.id));g.minions.update(g,STEP)
    assert m.actor.id in g.navigator.routes
    g._command(RegroupMinions());assert m.actor.id not in g.navigator.routes and g.minions.focus is None
    g.navigator.advance(m.actor,(e.x,e.y),STEP,g.world,g._move,player=True)
    m.actor.hp=0;g.minions.reconcile(g)
    assert not g.minions.owned and m.actor.id not in g.navigator.routes
    g.clear_navigation();assert not g.navigator.routes


def test_removed_living_enemy_clears_route_and_brain():
    g=fixture();e=spawn_monster(1,MonsterPlacement('skeleton',(6,1),0),g.world.terrain)
    g.enemies=[e];g.ai.update(g,STEP);assert e.id in g.navigator.routes
    g.enemies=[];g.ai.update(g,STEP)
    assert not g.navigator.routes and not g.ai.brains


def test_dead_player_pursuit_target_clears_route():
    from scriptfall.game.commands import Attack
    g=fixture();e=spawn_monster(1,MonsterPlacement('skeleton',(6,1),0),g.world.terrain)
    g.enemies=[e];g.commands.submit(Attack(e.id));g.tick();assert g.player.id in g.navigator.routes
    e.hp=0;g.tick()
    assert g._target is None and g.player.id not in g.navigator.routes


def test_context_does_not_retain_discarded_world_or_terrain():
    import gc
    from weakref import ref
    g=fixture();assert advance(g)
    world=ref(g.world);terrain=ref(g.world.terrain)
    g.world=WorldState();gc.collect()
    assert world() is None and terrain() is None
    assert g.navigator.advance(g.player,(80,80),STEP,g.world,g._move)
    assert not g.navigator.routes


def test_same_size_knowledge_edit_invalidates_failed_route():
    g=fixture();g.world.discovered.remove((3,1));g.world.discovered.remove((3,2))
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=find_path) as search:
        assert not advance(g,player=True)
        g.world.discovered.remove((0,0));g.world.discovered.add((3,1))
        assert advance(g,player=True) and search.call_count==2


def test_repeated_map_run_transitions_keep_only_current_route():
    g=fixture()
    for _ in range(100):
        g.world.run+=1;g.world.terrain=TileMap(8,4,16,g.world.terrain.tiles)
        assert advance(g)
        assert len(g.navigator.routes)==1
    g.clear_navigation();assert not g.navigator.routes and g.navigator._world is None


def test_failure_destination_change_bypasses_retry_delay():
    g=fixture()
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=find_path) as search:
        assert not advance(g,(0,0))
        assert advance(g) and search.call_count==2


def test_temporarily_hidden_pursuit_target_preserves_existing_resume_semantics():
    from scriptfall.game.commands import Attack
    g=fixture();e=spawn_monster(1,MonsterPlacement('skeleton',(6,1),0),g.world.terrain)
    g.enemies=[e];g.commands.submit(Attack(e.id));g.tick()
    old=g.world.terrain
    rows=list(old.tiles);row=list(rows[1]);row[3]=Tile.WALL;rows[1]=tuple(row)
    g.world.terrain=TileMap(old.width,old.height,old.tile_size,tuple(rows))
    before=(g.player.x,g.player.y);g.tick()
    assert g._target==e.id and (g.player.x,g.player.y)==before
    g.world.terrain=old;g.tick()
    assert g._target==e.id and (g.player.x,g.player.y)!=before
