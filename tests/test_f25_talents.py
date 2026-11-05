"""F25 finite recipes, all node effects, shared authority and durable transactions."""
from dataclasses import FrozenInstanceError, asdict, replace
from random import Random
import json
import sqlite3
import subprocess
import sys
import pygame
import pytest
from tests.support.sets import socket_skills
from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import AllocateTalent, ResetTalents, SaveBuildPreset, ApplyBuildPreset, LearnSkill, EquipSkill, CastSkill, FocusMinions, RegroupMinions, Evade
from scriptfall.game.combat.actions import cast_skill
from scriptfall.game.combat.assassin import TargetMark
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression, XP_TABLE
from scriptfall.game.presets import preview_preset
from scriptfall.game.skills import SKILLS, F19_SKILLS
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import CharacterStats, Stats, StatModifier
from scriptfall.game.talents import NODES, GRANT_LEVELS, earned_points, validate_allocations, proposed_allocation, modifiers, prepare, target_factor, preview_snapshot, committed
from scriptfall.persistence import PersistenceError
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.builds import BuildPanel


def game(cls='warrior', level=40):
    return Simulation(cls,123,start='town',progression=Progression(level))


def paths(cls):
    return tuple(tuple(n for n in NODES.values() if n.class_id == cls and n.path_id == path)
        for path in dict.fromkeys(n.path_id for n in NODES.values() if n.class_id == cls))


def invest(g,nodes):
    for node in nodes:
        g._command(AllocateTalent(node.id))
        assert g.events.views()[-1].type == 'talents_changed',g.logs


def enable(g,n):
    m=g.skills.mechanics
    caster=g.player
    if n.condition.startswith('effect:'):
        id=n.condition[7:].split('|')[0]
        caster.effects.append(StatusEffect(id,3,caster.id,3,1))
    if n.condition.startswith('after:'):
        m.talent_previous=n.condition[6:];m.talent_sequence_remaining=3
    if n.condition == 'calm_after_strike':m.talent_previous='fury_strike';m.talent_sequence_remaining=3
    if n.condition == 'combo_full':m.combo_points=3
    if n.condition == 'flow_full':m.flow=3
    if n.condition == 'paired':
        from scriptfall.game.commands import LearnSkill
        if 'summon_spirit' not in g.skills.ranks:
            g.skills.execute(LearnSkill('summon_spirit'), in_town=True)
        socket_skills(g, 'summon_guard', 'summon_spirit')
    if n.condition == 'counter_followup':m.talent_counter_remaining=3
    if n.condition == 'command_window':m.talent_command_remaining=3
    if n.condition == 'mark_ready':m.mark=TargetMark(0,1,0,2,.75,1)
    if n.condition == 'in_sanctuary':caster.effects.append(StatusEffect('sanctuary',3,0,3,1,position=(caster.x,caster.y),radius=32))


@pytest.mark.parametrize('cls',CLASSES)
def test_catalog_contract(cls):
    a,b=paths(cls)
    assert len(a)==len(b)==3
    for path in (a,b):
        assert [n.cost for n in path]==[1,1,2]
        assert [n.tier for n in path]==[1,2,3]
        assert [n.prerequisite for n in path]==[None,path[0].id,path[1].id]
        assert len({n.id for n in path})==3
        assert all(s in SKILLS for n in path for s in n.skills)
    assert any(F19_SKILLS[cls][0] in n.skills for n in a+b)
    assert a[2].condition != 'always' and b[2].condition != 'always'
    assert len(NODES)==54 and len({n.path_id for n in NODES.values()})==18


@pytest.mark.parametrize('level,points',[(1,0),(19,0),(20,1),(23,1),(24,2),(27,2),(28,3),(31,3),(32,4),(35,4),(36,5),(39,5),(40,6)])
def test_grant_boundaries(level,points):
    assert earned_points(level)==points
    assert GRANT_LEVELS==(20,24,28,32,36,40)


@pytest.mark.parametrize('cls',CLASSES)
def test_weighted_budget_prerequisites_reset(cls):
    g=game(cls);a,b=paths(cls)
    with pytest.raises(ValueError,match='prerequisite'):proposed_allocation(cls,40,(),a[1].id)
    with pytest.raises(ValueError,match='prerequisite'):proposed_allocation(cls,40,((a[0].id,1),),a[2].id)
    invest(g,a+b[:2])
    assert validate_allocations(cls,40,g.talents.allocations)==0
    before=g.talents.allocations
    g._command(AllocateTalent(b[2].id))
    assert g.talents.allocations==before
    assert 'Insufficient Talent Points' in g.events.views()[-1].data['message']
    g._command(ResetTalents())
    assert validate_allocations(cls,40,g.talents.allocations)==6
    assert g.talents.allocations==g.skills.talent_allocations==()
    invest(g,b[:2]);g._command(ResetTalents())
    assert validate_allocations(cls,40,g.talents.allocations)==6
    with pytest.raises(ValueError,match='Insufficient'):validate_allocations(cls,40,tuple((n.id,1) for n in a+b))
    g=game(cls,28);invest(g,a[:2]);g._command(AllocateTalent(a[2].id))
    assert len(g.talents.allocations)==2 # available 1 cannot buy two-point capstone
    g=game(cls,19);g._command(AllocateTalent(a[0].id));assert not g.talents.allocations


@pytest.mark.parametrize('id',NODES)
def test_exact_node_effect_isolated_and_bounded(id):
    n=NODES[id];g=game(n.class_id);enable(g,n)
    g.skills.talent_allocations=((id,1),) # isolated effect test; domain recipe validation tested separately
    if n.field in ('max_health','max_resource'):
        assert modifiers(((id,1),))==(StatModifier(n.field,flat=n.magnitude),)
        return
    s=SKILLS[n.skills[0]].at_rank(1)
    if n.field=='target_damage':
        target=Entity(1,'Fixture',g.player.x+12,g.player.y,CharacterStats(Stats(max_health=1000)))
        assert target_factor(s,g.skills,g.player,target)==1
        status=n.condition[7:];target.effects.append(StatusEffect(status,3,0,3,1))
        assert target_factor(s,g.skills,g.player,target)==pytest.approx(1+n.magnitude)
        assert target_factor(s,g.skills,g.player,target)==pytest.approx(1+n.magnitude) # no accumulating multiplier
    else:
        prepared=prepare(s,g.skills,g.player)
        expected=(s.resource_cost*(1-n.magnitude) if n.field=='discount' else getattr(s,n.field)+n.magnitude)
        if n.field!='discount' and n.cap is not None:
            expected=max(n.cap,expected) if n.magnitude<0 else min(n.cap,expected)
        assert getattr(prepared,'resource_cost' if n.field=='discount' else n.field)==pytest.approx(expected)
        assert prepare(s,g.skills,g.player)==prepared
        if n.field != 'discount' and n.cap is not None:
            high=replace(s,**{n.field:100 if n.magnitude>0 else 0})
            assert getattr(prepare(high,g.skills,g.player),n.field)==(n.cap if n.magnitude<0 else 100) # no reduction of existing ranked windows
    assert g.rng.getstate()==Random(123).getstate()


@pytest.mark.parametrize('id',[id for id,n in NODES.items() if n.condition not in ('always','calm')])
def test_conditional_node_does_not_activate_without_condition(id):
    n=NODES[id];g=game(n.class_id);g.skills.talent_allocations=((id,1),)
    s=SKILLS[n.skills[0]].at_rank(1)
    if n.field=='target_damage':
        target=Entity(1,'Fixture',g.player.x+12,g.player.y,CharacterStats(Stats(max_health=1000)))
        assert target_factor(s,g.skills,g.player,target)==1
    else:
        assert prepare(s,g.skills,g.player)==s


@pytest.mark.parametrize('cls',CLASSES)
def test_duplicate_other_class_bad_type(cls):
    n=paths(cls)[0][0];other=next(n for n in NODES.values() if n.class_id!=cls)
    with pytest.raises(ValueError):validate_allocations(cls,40,((n.id,1),(n.id,1)))
    for invalid in (((n.id,True),),((n.id,2),),((other.id,1),),[]):
        with pytest.raises(ValueError):validate_allocations(cls,40,invalid)
    with pytest.raises(ValueError):earned_points(41)
    with pytest.raises(ValueError):earned_points(True)


@pytest.mark.parametrize('cls',('warrior','mage'))
def test_vitals_absolute_clamp_and_full_rollback(cls):
    g=game(cls);a,b=paths(cls);nodes=b if cls=='warrior' else a
    before=g.player.stats.derived;g.player.hp=19;g.player.stats.resource=2
    g.skills.cooldowns={'fixture':7.5}
    invest(g,nodes)
    assert (g.player.hp,g.player.stats.resource)==(19,2)
    assert g.player.stats.derived!=before
    g.skills.mechanics.talent_sequence_remaining=2
    stats=asdict(g.player.stats);allocation=g.talents.allocations
    g.talents.persist=lambda:False
    g._command(ResetTalents())
    assert asdict(g.player.stats)==stats and g.talents.allocations==allocation
    assert g.skills.mechanics.talent_sequence_remaining==2
    g.talents.persist=lambda:True
    g._command(ResetTalents())
    assert (g.player.hp,g.player.stats.resource)==(19,2)
    assert g.player.stats.derived==before and g.skills.cooldowns=={'fixture':7.5}
    assert g.skills.mechanics.talent_sequence_remaining==0
    invest(g,nodes)
    g.player.hp=g.player.max_hp;g.player.stats.resource=g.player.stats.derived.max_resource
    expected_hp=min(g.player.hp,before.max_health);expected_resource=min(g.player.stats.resource,before.max_resource)
    g._command(ResetTalents())
    assert (g.player.hp,g.player.stats.resource)==(expected_hp,expected_resource)


@pytest.mark.parametrize('cls',CLASSES)
def test_presets_capture_capstones_preview_apply_and_legacy(cls):
    g=game(cls);a,b=paths(cls);invest(g,a+b[:2]);g._command(SaveBuildPreset('A'))
    recipe=g.presets.records[0]
    assert recipe.talents==g.talents.allocations
    g._command(ResetTalents());invest(g,b+a[:2])
    g.player.hp=19;g.player.stats.resource=2
    expected=g.talents.allocations
    preview=preview_preset(g.snapshot(),recipe.id)
    assert preview.talent_points==0 and len(preview.talent_changes)==2
    assert any(n.cost==2 for n in preview.talent_effects)
    old_skills=dict(g.skills.ranks);old_paragon=g.paragon.view()
    g.presets.persist=lambda:False;g._command(ApplyBuildPreset(recipe.id))
    assert g.talents.allocations==expected and g.skills.talent_allocations==expected
    g.presets.persist=lambda:True;g._command(ApplyBuildPreset(recipe.id))
    assert g.talents.allocations==recipe.talents and g.skills.talent_allocations==recipe.talents
    assert g.paragon.view()==old_paragon and g.skills.ranks==old_skills
    assert (g.player.hp,g.player.stats.resource)==(19,2)
    g.presets.records=(replace(recipe,talents=None),)
    g._command(ResetTalents());invest(g,b)
    old=g.talents.allocations;preview=preview_preset(g.snapshot(),recipe.id)
    assert not preview.talent_changes
    g._command(ApplyBuildPreset(recipe.id));assert g.talents.allocations==old


@pytest.mark.parametrize('cls',CLASSES)
def test_independent_reload_old_and_new_saves(tmp_path,cls):
    path=tmp_path/'fixture.db';app=Application.open(path,new=True,class_id=cls,log=lambda _:None)
    app.simulation.grant_xp(sum(XP_TABLE),'fixture');g=app.simulation
    assert earned_points(g.progression.level)==6 and not g.talents.allocations
    assert app.save();app.database.close()
    # Legacy JSON has no Talent field. All other character fields survive exactly.
    with sqlite3.connect(path) as db:
        raw=db.execute('SELECT skill_build_json FROM characters').fetchone()[0]
        assert 'talents' not in json.loads(raw)
    app=Application.open(path,log=lambda _:None);g=app.simulation
    assert earned_points(g.progression.level)==6 and not g.talents.allocations
    invest(g,paths(cls)[0]+paths(cls)[1][:2]);g._command(SaveBuildPreset('Talents',True))
    expected=g.talents.allocations;assert app.close()
    code="""import json,sys
from scriptfall.application import Application
from scriptfall.game.talents import validate_allocations
app=Application.open(sys.argv[1],log=lambda _:None)
g=app.simulation
assert validate_allocations(g.class_definition.id,g.progression.level,g.talents.allocations)==0
assert g.presets.records[0].talents==g.talents.allocations
assert g.skills.talent_allocations==g.talents.allocations
print(json.dumps(g.talents.allocations))
app.database.close()
"""
    result=subprocess.run([sys.executable,'-c',code,str(path)],text=True,capture_output=True,check=True)
    assert tuple(tuple(p) for p in json.loads(result.stdout))==expected


def test_ui_keyboard_mouse_api_parity_and_immutable():
    g=game();panel=BuildPanel(open=True,talents_tab=True);api=PlayerAPI(g.snapshot,g.commands.submit)
    state=g.snapshot();nodes=api.talents()
    assert api.talent_points==6 and len(nodes)==6
    with pytest.raises(FrozenInstanceError):nodes[0].state='available'
    with pytest.raises(FrozenInstanceError):nodes[0].node.cost=99
    key=lambda k:pygame.event.Event(pygame.KEYDOWN,key=k)
    panel.handle(key(pygame.K_RETURN),state,g.commands.submit)
    assert panel.pending_talent==nodes[0].id and not g.commands.drain()
    panel.handle(key(pygame.K_RETURN),state,g.commands.submit)
    command,=g.commands.drain();api.allocate_talent(nodes[0].id)
    assert g.commands.drain()==(command,)==(AllocateTalent(nodes[0].id),)
    panel.handle(key(pygame.K_r),state,g.commands.submit)
    panel.handle(key(pygame.K_ESCAPE),state,g.commands.submit)
    assert panel.open and panel.pending_talent is None
    panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(20,96)),state,g.commands.submit)
    assert panel.talent_selected==3
    panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(20,242)),state,g.commands.submit)
    assert panel.pending_talent==nodes[3].id
    panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(20,242)),state,g.commands.submit)
    assert g.commands.drain()==(AllocateTalent(nodes[3].id),)
    pygame.font.init();surface=pygame.Surface((480,270));panel.draw(surface,state,pygame.font.Font(None,12))
    for i in range(5):panel.handle(key(pygame.K_RIGHTBRACKET),state,g.commands.submit)
    assert panel.talents_tab # wraps through all five tabs


def test_sequence_expiry_once_and_counter_not_evade():
    g=game('martial_artist');invest(g,paths('martial_artist')[1])
    g.skills.mechanics.talent_counter_remaining=3
    s=SKILLS['flurry'];nodes=__import__('scriptfall.game.talents',fromlist=['active_nodes']).active_nodes(s,g.skills,g.player)
    committed(s,g.skills,g.player,nodes)
    assert g.skills.mechanics.talent_counter_remaining==0
    g.skills.mechanics.talent_sequence_remaining=3;g.skills.mechanics.advance(3,g)
    assert g.skills.mechanics.talent_sequence_remaining==0
    g._command(Evade(1,0));assert not g.skills.mechanics.talent_counter_remaining


def test_pending_save_and_effect_rollback(tmp_path,monkeypatch):
    app=Application.open(tmp_path/'save.db',new=True,log=lambda _:None)
    g=app.simulation;g.grant_xp(sum(XP_TABLE),'fixture');invest(g,paths('warrior')[1])
    g.player.effects.append(StatusEffect('bulwark',4,0,4,1,(StatModifier('armor',flat=35),)))
    g.sync_effect_stats();old=asdict(g.player.stats);effects=tuple(g.player.effects)
    app._revision+=1;pending=app.pending_save
    def failure(state, **kwargs):raise PersistenceError('injected')
    monkeypatch.setattr(app.repository,'save',failure)
    g._command(ResetTalents())
    assert tuple(g.player.effects)==effects and asdict(g.player.stats)==old
    assert app.pending_save==pending
    app.database.close()


@pytest.mark.parametrize('cls',CLASSES)
def test_f24_full_equipment_and_talent_a_b_a(cls):
    from tools.f25_measurements import controlled_loadouts
    result=controlled_loadouts(cls)
    assert result['a_b_a_exact'] and len(result['switches'])==3
    assert all(s['after']['talents'] for s in result['switches'])


@pytest.mark.parametrize('cls',CLASSES)
def test_manual_api_allocation_and_reset_parity(cls):
    g=game(cls);api=PlayerAPI(g.snapshot,g.commands.submit)
    a,b=paths(cls)
    for node in a+b[:2]:
        quote=api.preview_talent(node.id)
        assert quote.cost==node.cost
        api.allocate_talent(node.id)
        command,=g.commands.drain();g._command(command)
        assert api.talent_points==quote.available
        assert g.talents.allocations==quote.allocations
        assert g.player.stats.derived==quote.after
    api.reset_talents();command,=g.commands.drain();assert command==ResetTalents()
    g._command(command);assert api.talent_points==6
    with pytest.raises(TypeError):api.allocate_talent(123)


def test_refund_shared_budget_and_training_talent_telemetry():
    g=game();invest(g,paths('warrior')[0]);g.training.start(permanent=True)
    g.skills.mechanics.talent_refund_remaining=3
    assert g.skills.mechanics.bounded_refund(2)==2
    assert g.skills.mechanics.bounded_refund(2)==1
    assert g.skills.mechanics.bounded_refund(2)==0
    g.skills.mechanics.talent_refund_remaining=None
    assert g.skills.mechanics.bounded_refund(2)==2
    g._command(LearnSkill('heavy_strike'));g._command(EquipSkill('heavy_strike',0))
    target=g.enemies[0];g.player.x,g.player.y=target.x-15,target.y
    g._cast(CastSkill('heavy_strike',target_id=target.id))
    assert g.events.count('talent_triggered')==1
    assert g.skills.mechanics.talent_refund_remaining is None


def test_real_multihit_discount_has_no_resource_generation():
    g=game('martial_artist')
    for id in ('flurry','flow_refund'):
        if id not in g.skills.catalog:continue
        g._command(LearnSkill(id))
    g._command(EquipSkill('flurry',0))
    refund=next(id for id in g.skills.catalog if SKILLS[id].passive_hook=='multihit_refund')
    g._command(LearnSkill(refund));g._command(EquipSkill(refund,1))
    from scriptfall.game.commands import UpgradeSkill
    for _ in range(4):g._command(UpgradeSkill(refund));g._command(UpgradeSkill('flurry'))
    invest(g,paths('martial_artist')[0]);g.skills.mechanics.flow=3
    target=g.enemies[0];g.player.x,g.player.y=target.x-15,target.y
    before=g.player.stats.resource
    g._cast(CastSkill('flurry',target_id=target.id))
    assert g.skills.action_sequence==1
    assert g.player.stats.resource<before


def test_removed_windows_only_reconcile_after_success():
    g=game();invest(g,paths('warrior')[1])
    g.player.effects.append(StatusEffect('bulwark',4,0,4,1,(StatModifier('armor',flat=35),)))
    g.sync_effect_stats();preview=preview_snapshot(g.snapshot())
    g._command(ResetTalents())
    assert not any(e.id=='bulwark' for e in g.player.effects)
    assert g.player.stats.derived==preview.after


def test_preview_invalid_talent_recipe_returns_rejection():
    g=game();g._command(SaveBuildPreset('A'));recipe=g.presets.records[0]
    g.presets.records=(replace(recipe,talents=(('missing.node',1),)),)
    preview=preview_preset(g.snapshot(),recipe.id)
    assert not preview.valid and 'Talent' in preview.reason


def test_source_identity_bounds_counter_and_command_windows():
    g=game('summoner');invest(g,paths('summoner')[0])
    g._cast(CastSkill('summon_guard'))
    assert g.minions.owned
    g._command(FocusMinions(g.enemies[0].id))
    assert g.skills.mechanics.talent_command_remaining==3
    g.skills.mechanics.advance(1,g)
    g._command(RegroupMinions())
    assert g.skills.mechanics.talent_command_remaining==2
    g.skills.mechanics.advance(5,g)
    assert g.skills.mechanics.talent_command_remaining==0
    g._command(RegroupMinions());assert g.skills.mechanics.talent_command_remaining==3


@pytest.mark.parametrize('id',[id for id,n in NODES.items() if n.skills and n.field not in ('discount','target_damage')])
def test_high_rank_windows_do_not_reduce_existing_ranked_effects(id):
    n=NODES[id];g=game(n.class_id);enable(g,n);g.skills.talent_allocations=((id,1),)
    skill=SKILLS[n.skills[0]].at_rank(10);result=prepare(skill,g.skills,g.player)
    if n.magnitude>0:
        assert getattr(result,n.field)>getattr(skill,n.field), 'Talent should benefit an unpowered rank-10 skill'
        if n.cap is not None:assert getattr(result,n.field)<=n.cap
    else:assert getattr(result,n.field)>=n.cap


def test_six_earned_points_never_duplicate_after_level_load_reset():
    g=game(level=19);a,b=paths('warrior')
    for level in range(20,41):
        g.grant_xp(g.progression.required,'fixture')
        assert earned_points(g.progression.level)==sum(level>=x for x in GRANT_LEVELS)
    invest(g,a+b[:2]);before=g.talents.allocations
    g.grant_xp(100000,'fixture')
    assert g.progression.level==40 and g.talents.allocations==before
    assert validate_allocations('warrior',40,before)==0
    for _ in range(3):
        g._command(ResetTalents());assert earned_points(40)==6
        invest(g,a+b[:2]);assert validate_allocations('warrior',40,g.talents.allocations)==0


@pytest.mark.parametrize('payload',[
    '{"points":80,"ranks":{},"slots":[],"talents":[]}',
    '{"points":80,"ranks":{},"slots":[],"talents":{"warrior.vanguard.measured_spending":1,"warrior.vanguard.measured_spending":1}}',
    '{"points":80,"ranks":{"slash":1,"whirlwind":1,"charge":1,"war_cry":1},"slots":["slash","whirlwind","charge","war_cry"],"talents":{"warrior.vanguard.advance_commitment":1}}',
])
def test_corrupt_talent_json_is_rejected(tmp_path,payload):
    path=tmp_path/'corrupt.db';app=Application.open(path,new=True,log=lambda _:None)
    app.simulation.grant_xp(sum(XP_TABLE),'fixture');assert app.close()
    with sqlite3.connect(path) as db:db.execute('UPDATE characters SET skill_build_json=?',(payload,))
    from scriptfall.persistence.database import Database
    from scriptfall.persistence.repositories import SaveRepository
    database=Database(path)
    with pytest.raises(PersistenceError):SaveRepository(database).load()
    database.close()


def test_f25_ui_rejects_gameplay_and_respects_name_focus():
    g=game();panel=BuildPanel(open=True,talents_tab=True)
    for key in (pygame.K_w,pygame.K_SPACE,pygame.K_1,pygame.K_q):
        assert panel.handle(pygame.event.Event(pygame.KEYDOWN,key=key),g.snapshot(),g.commands.submit)
    assert not g.commands.drain()
    panel.talents_tab=False;panel.presets_tab=True;panel.name_action=('save','');panel.name_text=''
    panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_TAB,unicode='\t'),g.snapshot(),g.commands.submit)
    assert panel.naming and not panel.talents_tab


@pytest.mark.parametrize('cls,skill,expected', [('warrior','cleave',7),('mage','arcane_pulse',14)])
def test_generators_once_per_primary_action_not_per_victim(cls,skill,expected):
    g=game(cls);invest(g,paths(cls)[0][:2])
    if skill not in g.skills.ranks:g._command(LearnSkill(skill))
    g._command(EquipSkill(skill,0));g.player.stats.resource=0
    targets=[Entity(i+10,'Fixture',g.player.x+12,g.player.y+i,CharacterStats(Stats(max_health=1000))) for i in range(3)]
    events=cast_skill(CastSkill(skill,direction=(1,0)) if skill=='cleave' else CastSkill(skill),g.player,targets,g.skills,g.rng)
    assert len(events)==3 and g.player.stats.resource==expected
    g.skills.cooldowns.clear();g.player.stats.resource=0
    trigger_count=g.events.count('talent_triggered')
    cast_skill(CastSkill(skill,direction=(1,0)) if skill=='cleave' else CastSkill(skill),g.player,[],g.skills,g.rng)
    assert g.player.stats.resource==0
    assert g.events.count('talent_triggered')==trigger_count


@pytest.mark.parametrize('cls',CLASSES)
def test_full_equipment_talent_preset_failure_restores_exact_state(cls):
    from scriptfall.game.commands import EquipItem
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    g=game(cls);a,b=paths(cls)
    first=generate_item('copper_ring',Rarity.RARE,40,Random(1))
    second=generate_item('guard_ring',Rarity.RARE,40,Random(2))
    g.items.inventory.add(first);g._command(EquipItem(first.id,'ring_1'))
    invest(g,a+b[:2]);g._command(SaveBuildPreset('A',True));recipe=g.presets.records[0]
    g.items.inventory.add(second);g._command(EquipItem(second.id,'ring_1'))
    g.items.stash.add(g.items.inventory.remove(first.id))
    g._command(ResetTalents());invest(g,b+a[:2]);g.player.hp=19;g.player.stats.resource=2
    def facts():return (g.talents.allocations,g.skills.talent_allocations,asdict(g.player.stats),g.items.inventory.slots(),g.items.stash.slots(),g.items.equipment.items(),g.items.equipment.revision,tuple(g.player.effects),dict(g.skills.cooldowns),g.paragon.view())
    before=facts();g.presets.persist=lambda:False;g._command(ApplyBuildPreset(recipe.id))
    assert facts()==before
    g.presets.persist=lambda:True;g._command(ApplyBuildPreset(recipe.id,'build_only'))
    assert g.items.equipment.items()==before[5] and g.items.stash.slots()==before[4]
    assert g.talents.allocations==recipe.talents


def test_class_counter_opens_once_and_evade_does_not_refresh():
    g=game('martial_artist');invest(g,paths('martial_artist')[1]);enemy=g.enemies[0]
    g.player.x,g.player.y=enemy.x-15,enemy.y
    g._cast(CastSkill('counter'))
    assert g.skills.mechanics.talent_counter_remaining==0
    g.enemy_damage(enemy,SKILLS["jab"].damage_type)
    assert g.skills.mechanics.talent_counter_remaining==3
    g.skills.mechanics.advance(1,g);g._command(Evade(1,0))
    assert g.skills.mechanics.talent_counter_remaining==2
    g.enemy_damage(enemy,SKILLS["jab"].damage_type)
    assert g.skills.mechanics.talent_counter_remaining==2
