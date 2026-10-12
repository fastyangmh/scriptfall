"""F3 boundaries, shared authority, pure resolution and isolated persistence."""
from dataclasses import FrozenInstanceError
import json
import sqlite3
import subprocess
import sys
import pygame
import pytest
from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import AllocateParagon, ResetParagon, AllocateAttribute, SaveBuildPreset, ApplyBuildPreset
from scriptfall.game.paragon import Paragon, NODES, ZERO, XP_TABLE, preview_snapshot
from scriptfall.game.progression import Progression, XP_TABLE as NORMAL_XP
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import StatModifier, calculate_stats
from scriptfall.persistence import PersistenceError
from scriptfall.game.presets import preview_preset
from scriptfall.scripting.api import PlayerAPI
from scriptfall.scripting.observations import observation_batch, observed_read
from scriptfall.ui.builds import BuildPanel


def game_for(class_id='warrior', level=40):
    return Simulation(class_id, seed=123, start='town', progression=Progression(level))

@pytest.mark.parametrize('amount', [0, 1, 99])
def test_below_cap(amount):
    g=game_for(level=1); g.grant_xp(amount, 'test')
    assert g.progression.level==1 and g.progression.xp==amount
    assert g.paragon.view()==Paragon().view()

@pytest.mark.parametrize('excess', [0, 1, 9999, 10000, 22000, sum(XP_TABLE), 10**100])
def test_normal_cap_crossing(excess):
    g=game_for(level=39); g.progression.xp=100
    points=g.skills.skill_points
    g.grant_xp(NORMAL_XP[-1]-100+excess, 'test')
    p=Paragon();p.grant(excess)
    assert g.paragon.view()==p.view()
    assert (g.progression.level,g.progression.xp,g.skills.skill_points)==(40,0,points+2)
    normal=[e for e in g.events.views() if e.type=='xp_gained']
    assert normal[-1].data['amount']==NORMAL_XP[-1]-100

@pytest.mark.parametrize('level', range(1,21))
def test_exact_and_multiple_thresholds(level):
    g=game_for();points=g.skills.skill_points
    g.grant_xp(sum(XP_TABLE[:level])-1, 'test')
    assert g.paragon.level==level-1 and g.paragon.xp==XP_TABLE[level-1]-1
    g.grant_xp(1,'test')
    assert (g.paragon.level,g.paragon.xp)==(level,0)
    assert g.paragon.view().available_points==level
    g.grant_xp(0,'test')
    assert g.skills.skill_points==points and g.progression.level==40

def test_cap_discards_bank_and_grants_no_rewards():
    g=game_for();g.grant_xp(10**100,'test');before=g.paragon.view()
    g.grant_xp(10**100,'test')
    assert g.paragon.view()==before and before.capped and before.xp_required==0
    assert g.skills.skill_points==80

@pytest.mark.parametrize('class_id', CLASSES)
@pytest.mark.parametrize('node', NODES)
def test_nodes_preview_purity_caps_vitals(class_id,node):
    g=game_for(class_id);g.grant_xp(sum(XP_TABLE),'test');s=g.player.stats
    s.recalculate((StatModifier('max_health',percent=.1),))
    s.health=20;s.resource=10;g.skills.cooldowns['test']=3
    baseline=calculate_stats(s.base,s.primary,s.modifiers+s.level_modifiers+s.equipment_modifiers+s.effect_modifiers+s.allocation_modifiers)
    assert s.derived==baseline
    state=g.snapshot();rng=g.rng.getstate();events=g.events.views();vitals=s.health,s.resource
    preview=preview_snapshot(state,node,10)
    assert g.snapshot()==state and g.rng.getstate()==rng and g.events.views()==events
    assert preview.cost==10 and preview.remaining==10 and preview.node_cap==10
    assert getattr(preview.after,node)>getattr(preview.before,node)
    g._command(AllocateParagon(node,10));assert s.derived==preview.after
    assert (s.health,s.resource)==vitals and g.skills.cooldowns['test']==3
    allocated=g.paragon.view();g._command(AllocateParagon(node));assert g.paragon.view()==allocated
    g._command(ResetParagon());assert s.derived==baseline and g.paragon.level==20
    assert (s.health,s.resource)==vitals and g.skills.cooldowns['test']==3
    for _ in range(4):g.sync_effect_stats()
    assert g.paragon.allocations==ZERO

@pytest.mark.parametrize('node,quantity', [('bad',1), ('armor',0), ('armor',-1),('armor',True),('armor',1.5),('armor',21),('armor',11),([],1)])
def test_invalid_atomic(node,quantity):
    g=game_for();g.paragon.grant(sum(XP_TABLE));state=g.snapshot()
    g._command(AllocateParagon(node,quantity))
    assert g.paragon.view()==state.paragon and g.player.stats.derived==state.stats
    assert g.events.views()[-1].type=='paragon_rejected'

@pytest.mark.parametrize('condition',['dead','dungeon','below'])
def test_execution_live_eligibility(condition):
    g=game_for();g.paragon.grant(XP_TABLE[0]);g.commands.submit(AllocateParagon('armor'))
    if condition=='dead':g.player.hp=0
    elif condition=='dungeon':g.world.kind='dungeon'
    else:g.progression.level=39
    g._command(g.commands.drain()[0]);assert g.paragon.allocations==ZERO

@pytest.mark.parametrize('class_id',CLASSES)
def test_presets_attributes_preserve_paragon(class_id):
    g=game_for(class_id);g.grant_xp(sum(XP_TABLE),'test')
    g._command(AllocateParagon('max_health',10));g._command(AllocateParagon('resource_regeneration',10))
    old=g.paragon.view();g._command(SaveBuildPreset('A'));recipe=g.presets.records[0]
    assert not hasattr(recipe,'paragon')
    g._command(AllocateAttribute('strength',5))
    preview=preview_preset(g.snapshot(),recipe.id)
    g._command(ApplyBuildPreset(recipe.id))
    assert g.paragon.view()==old and g.player.stats.derived==preview.after

def test_failed_transaction_rolls_back_without_replay():
    g=game_for();g.grant_xp(XP_TABLE[0],'test');s=g.player.stats;s.health=10;s.resource=5
    state=g.paragon.view();stats=s.derived
    g.paragon.persist=lambda:False;g._command(AllocateParagon('armor'))
    assert g.paragon.view()==state and s.derived==stats and (s.health,s.resource)==(10,5)
    g.paragon.persist=lambda:True;g.tick();assert g.paragon.view()==state
    g._command(AllocateParagon('armor'));allocated=g.paragon.view()
    g.paragon.persist=lambda:False;g._command(ResetParagon());assert g.paragon.view()==allocated

@pytest.mark.parametrize('level,xp,allocations',[(True,0,ZERO),(21,0,ZERO),(0,-1,ZERO),(20,1,ZERO),(0,10000,ZERO),(0,0,(('armor',0),)),(1,0,tuple((id,2) for id in NODES))])
def test_invalid_state(level,xp,allocations):
    with pytest.raises(ValueError):Paragon(level,xp,allocations)

def test_api_immutable_reuses_snapshot_and_commands():
    g=game_for();g.grant_xp(XP_TABLE[0],'test');reads=[]
    def read():reads.append(1);return g.snapshot()
    api=PlayerAPI(observed_read(read),g.commands.submit)
    with observation_batch():
        assert api.paragon.level==1;assert api.paragon.available_points==1
        assert api.preview_paragon('armor').remaining==0
    assert len(reads)==1
    with pytest.raises(FrozenInstanceError):api.paragon.level=4
    api.allocate_paragon('armor');assert g.paragon.allocations==ZERO
    g._command(g.commands.drain()[0]);assert dict(g.paragon.allocations)['armor']==1
    api.reset_paragon();g._command(g.commands.drain()[0]);assert g.paragon.allocations==ZERO

@pytest.mark.parametrize('class_id',CLASSES)
def test_save_retry_fresh_reader_and_isolation(tmp_path,class_id):
    path=tmp_path/'save.db';app=Application.open(path,new=True,class_id=class_id,log=lambda _:None)
    g=app.simulation;g.grant_xp(sum(NORMAL_XP)+10001,'test')
    save=app.repository.save
    def fail(state, **kwargs):raise PersistenceError('injected')
    app.repository.save=fail;app.tick()
    assert app.pending_save and g.paragon.level==1 and g.paragon.xp==1
    g._command(AllocateParagon('armor'));assert g.paragon.allocations==ZERO
    app.repository.save=save;g.grant_xp(100,'test');assert app.save() and not app.pending_save
    g._command(AllocateParagon('armor'));expected=g.paragon.view();id=app.state.character_id
    app.close()
    source="from scriptfall.application import Application; import sys,json; from dataclasses import asdict; a=Application.open(sys.argv[1],character_id=sys.argv[2],log=lambda _:None);print(json.dumps(asdict(a.simulation.paragon.view())));a.database.close()"
    result=subprocess.check_output([sys.executable,'-c',source,str(path),id],text=True)
    assert json.loads(result)==json.loads(json.dumps(dict(level=expected.level,xp=expected.xp,xp_required=expected.xp_required,allocations=expected.allocations)))
    other=Application.open(path,new=True,class_id=class_id,log=lambda _:None)
    assert other.simulation.paragon.view()==Paragon().view();other.close()
    old=Application.open(path,character_id=id,log=lambda _:None);assert old.simulation.paragon.view()==expected;old.close()

def test_frozen_schema13_forward_migration_and_corruption(tmp_path):
    path=tmp_path/'save.db';app=Application.open(path,new=True,log=lambda _:None)
    app.simulation.grant_xp(sum(NORMAL_XP),'test');app.close()
    # Synthetic frozen-migration layout, rather than a relabeled current schema.
    from tools.historical_save_fixture import historical_fixture
    historical_fixture(path,13)
    with sqlite3.connect(path) as c:
        assert 'protected' not in {r[1] for r in c.execute('PRAGMA table_info(item_instances)')}
        assert 'paragon_json' not in {r[1] for r in c.execute('PRAGMA table_info(characters)')}
    old=Application.open(path,log=lambda _:None)
    assert old.simulation.progression.level==40 and old.simulation.paragon.view()==Paragon().view()
    old.close()
    with sqlite3.connect(path) as c:
        from scriptfall.persistence.migrations import CURRENT_VERSION
        assert c.execute('SELECT version FROM schema_version').fetchone()[0]==CURRENT_VERSION
        assert c.execute('SELECT * FROM stash_slots').fetchall()==[]
        c.execute("UPDATE characters SET paragon_json=?",('{"level":1,"xp":0,"allocations":{"max_health":2,"armor":0,"max_resource":0,"resource_regeneration":0}}',))
    with pytest.raises(PersistenceError):Application.open(path,log=lambda _:None)

def test_stale_repository_save_rejected(tmp_path):
    app=Application.open(tmp_path/'save.db',new=True,log=lambda _:None);stale=app.state
    app.simulation.grant_xp(sum(NORMAL_XP)+10001,'test');app.save()
    with pytest.raises(PersistenceError,match='Stale'):app.repository.save(stale)
    assert app.repository.load().paragon_xp==1;app.close()

def test_ui_preview_confirm_cancel_reset():
    g=game_for();g.grant_xp(XP_TABLE[0],'test');panel=BuildPanel(open=True,paragon_tab=True)
    def key(k):panel.handle(pygame.event.Event(pygame.KEYDOWN,key=k),g.snapshot(),g.commands.submit)
    key(pygame.K_RETURN);assert panel.pending_paragon=='max_health' and not g.commands.pending()
    key(pygame.K_ESCAPE);assert panel.pending_paragon is None
    key(pygame.K_RETURN);key(pygame.K_RETURN);g._command(g.commands.drain()[0])
    assert dict(g.paragon.allocations)['max_health']==1
    key(pygame.K_r);key(pygame.K_RETURN);g._command(g.commands.drain()[0]);assert g.paragon.allocations==ZERO

@pytest.mark.parametrize('elite',[False,True])
def test_postcap_monster_reward_exactly_once(elite):
    from scriptfall.game.monsters.spawning import spawn_monster
    from scriptfall.game.dungeon.generation import MonsterPlacement
    from scriptfall.game.commands import Attack
    from scriptfall.game.difficulty import xp_reward
    from scriptfall.game.monsters.definitions import MONSTERS
    g=game_for();enemy=spawn_monster(101,MonsterPlacement('skeleton',(12,8),0,'armored' if elite else None,50,10),g.world.terrain)
    g.world.kind='dungeon';g.player.x=enemy.x-10;enemy.hp=1;g.enemies=[enemy]
    g._command(Attack(enemy.id));g.tick();expected=Paragon();expected.grant(xp_reward(MONSTERS['skeleton'].xp,50,10,elite))
    assert enemy.hp==0 and g.paragon.view()==expected.view()
    g._record_damage(g.damage_events[-1]);assert g.paragon.view()==expected.view()

def test_dummy_remains_ineligible_even_at_cap():
    from scriptfall.game.combat.damage import DamageEvent
    from scriptfall.game.skills import DamageType
    g=game_for();g.start_training();dummy=g.enemies[0]
    dummy.hp=0
    event=DamageEvent(0,dummy.id,DamageType.PHYSICAL,100,False)
    g._record_damage(event)
    assert g.paragon.view()==Paragon().view() and dummy.hp==dummy.max_hp

def test_stale_live_application_cannot_overwrite(tmp_path):
    path=tmp_path/'save.db';a=Application.open(path,new=True,log=lambda _:None)
    b=Application.open(path,log=lambda _:None)
    a.simulation.grant_xp(sum(NORMAL_XP)+10000,'test');assert a.save()
    b.simulation.grant_xp(sum(NORMAL_XP)+5,'test');assert not b.save() and b.pending_save
    b.database.close()
    assert a.repository.load().paragon_level==1;a.close()

def test_pending_save_preview_does_not_change_revision(tmp_path):
    app=Application.open(tmp_path/'save.db',new=True,log=lambda _:None)
    app.simulation.grant_xp(sum(NORMAL_XP)+10000,'test')
    app.repository.save=lambda state, **kwargs: (_ for _ in ()).throw(PersistenceError('injected'))
    app.tick();before=(app._revision,app._persisted_revision,app._retry_at,app.simulation.paragon.view())
    preview_snapshot(app.simulation.snapshot(),'max_health')
    assert before==(app._revision,app._persisted_revision,app._retry_at,app.simulation.paragon.view())
    app.database.close()

@pytest.mark.parametrize('amount',[-1,True,1.5,'100'])
def test_invalid_xp_does_not_mutate(amount):
    g=game_for();state=g.snapshot()
    with pytest.raises(ValueError):g.grant_xp(amount,'invalid')
    assert g.snapshot()==state

def test_total_budget_and_reset_vitals_no_generation():
    g=game_for();g.grant_xp(sum(XP_TABLE),'test');s=g.player.stats
    base_health,base_resource=s.derived.max_health,s.derived.max_resource
    g._command(AllocateParagon('max_health',10));g._command(AllocateParagon('max_resource',10))
    assert g.paragon.view().available_points==0
    before=g.paragon.view();g._command(AllocateParagon('armor'));assert g.paragon.view()==before
    s.health=base_health+100;s.resource=base_resource+20
    g._command(ResetParagon());assert (s.health,s.resource)==(base_health,base_resource)
    g._command(AllocateParagon('max_health',10));g._command(AllocateParagon('max_resource',10))
    assert (s.health,s.resource)==(base_health,base_resource)

def test_reset_preview_and_five_tab_cycle(monkeypatch):
    from scriptfall.game.paragon import preview_reset_snapshot
    g=game_for();g.grant_xp(sum(XP_TABLE),'test');g._command(AllocateParagon('armor',10))
    state=g.snapshot();rng=g.rng.getstate();after=preview_reset_snapshot(state)
    assert g.snapshot()==state and g.rng.getstate()==rng
    g._command(ResetParagon());assert g.player.stats.derived==after
    panel=BuildPanel(open=True)
    for expected in (1, 2, 3, 4, 0):
        panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RIGHTBRACKET),g.snapshot(),g.commands.submit)
        assert panel.tab_index == expected
        assert sum((panel.attributes_tab,panel.presets_tab,panel.paragon_tab,panel.talents_tab)) == bool(expected)
    pygame.font.init();panel.select_tab(3)
    from scriptfall.ui import builds
    original = builds.draw_text_view
    rendered = []
    def record(surface, font, rect, lines, scroll):
        rendered.extend(lines)
        return original(surface, font, rect, lines, scroll)
    monkeypatch.setattr(builds, 'draw_text_view', record)
    surface=pygame.Surface((480,270));font=pygame.font.Font(None,12)
    panel.draw(surface,g.snapshot(),font)
    panel.pending_paragon='reset';panel.draw(surface,g.snapshot(),font)
    assert any(line.startswith('Current final ') for line in rendered)
    assert any(line.startswith('RESET PARAGON:') for line in rendered)
