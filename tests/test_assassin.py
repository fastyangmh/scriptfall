"""F10 mark authority, transactions and isolated real-character progression."""
from dataclasses import FrozenInstanceError, replace
from unittest.mock import patch
import pytest
from scriptfall.application import Application
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, Stats, StatModifier
from scriptfall.game.skills import SKILLS
from scriptfall.game.commands import CastSkill, LearnSkill, EquipSkill, UnequipSkill, UpgradeSkill, RespecSkills, SaveBuildPreset, ApplyBuildPreset, AllocateAttribute, EnterDungeon, ResetParagon
from scriptfall.game.combat.actions import cast_skill, prepare_skill
from scriptfall.game.combat.damage import DamageRequest
from scriptfall.game.combat.effects import StatusEffect, advance_effects
from scriptfall.scripting.api import PlayerAPI


def arena(level=40):
    g = Simulation('assassin', seed=7, start='town', progression=Progression(level))
    g.world.visible = lambda *args: True
    g.enemies = [Entity(1, 'Threat', g.player.x+16, g.player.y,
        CharacterStats(Stats(max_health=10000, attack_power=20, critical_chance=0, movement_speed=0))),
        Entity(2, 'Other', g.player.x+18, g.player.y,
        CharacterStats(Stats(max_health=10000, movement_speed=0)))]
    return g


def learn(g, skill, slot):
    g._command(LearnSkill(skill)); g._command(EquipSkill(skill,slot))


def mark(g, ready=False):
    g._cast(CastSkill('patient_mark',target_id=1))
    assert g.skills.mechanics.mark is not None
    if ready: g.skills.mechanics.advance(1,g)
    return g.skills.mechanics.mark


def test_real_defaults_reload_and_isolation(tmp_path):
    a=Application.open(tmp_path/'game.db',new=True,class_id='assassin');g=a.simulation
    identity=g.character_id
    assert g.skills.ranks=={'assassin_cut':1,'patient_mark':1}
    assert g.skills.slots==['assassin_cut','patient_mark',None,None]
    assert g.skills.skill_points==2 and g.progression.level==1
    assert not g.items.equipment.items() and g.consumables.quantities['health_potion']==0
    assert g.player.stats.resource==70 and g.player.hp==88
    g.start_training();g._cast(CastSkill('patient_mark',target_id=g.enemies[0].id))
    assert g.skills.mechanics.mark and a.save()
    a.close();assert g.skills.mechanics.mark is None
    b=Application.open(tmp_path/'game.db',character_id=identity)
    assert b.simulation.skills.mechanics.mark is None
    assert b.simulation.skills.ranks=={'assassin_cut':1,'patient_mark':1}
    b.close()
    c=Application.open(tmp_path/'game.db',new=True,class_id='rogue')
    assert c.simulation.character_id!=identity and 'patient_mark' not in c.simulation.skills.catalog
    c.close()


@pytest.mark.parametrize('equipped',[True,False])
def test_zero_energy_basic_rank_semantics(equipped):
    g=arena();g._command(UpgradeSkill('assassin_cut'))
    if not equipped:g._command(UnequipSkill(0))
    g.player.stats.resource=0
    g._cast(CastSkill('assassin_cut',target_id=1),basic_attack=True)
    expected=g.player.damage*(.99 if equipped else .9)
    assert g.damage_events[-1].amount==pytest.approx(expected*(g.player.stats.derived.critical_damage if g.damage_events[-1].critical else 1))
    assert g.player.stats.resource==0


@pytest.mark.parametrize('invalid',['absent','dead','far','hidden','self','friendly'])
def test_target_validation_no_spend(invalid):
    g=arena();tid=1
    if invalid=='absent':tid=99
    if invalid=='dead':g.enemies[0].hp=0
    if invalid=='far':g.enemies[0].x+=200
    if invalid=='hidden':g.world.visible=lambda *a:False
    if invalid=='self':tid=0
    if invalid=='friendly':tid=999 # friendly actors are not in hostile roster
    before=g.player.stats.resource;state=g.rng.getstate()
    g._cast(CastSkill('patient_mark',target_id=tid))
    assert g.skills.mechanics.mark is None and g.player.stats.resource==before
    assert g.rng.getstate()==state and not g.skills.cooldowns


def test_one_mark_cap_recast_rejection_and_no_move():
    g=arena();m=mark(g);g.skills.cooldowns.clear();before=g.player.stats.resource
    g._cast(CastSkill('patient_mark',target_id=2))
    assert g.skills.mechanics.mark is m and m.target_id==1
    assert g.player.stats.resource==before
    assert 'one mark' in g.events.views()[-1].data['message']
    g.skills.mechanics.advance(3,g)
    g._cast(CastSkill('patient_mark',target_id=2));assert g.skills.mechanics.mark.target_id==2


@pytest.mark.parametrize('seconds,preparing,exists',[(.999,True,True),(1,False,True),(2.999,False,True),(3,False,False),(3.1,False,False)])
def test_time_boundaries(seconds,preparing,exists):
    g=arena();mark(g);g.skills.mechanics.advance(seconds,g)
    assert bool(g.skills.mechanics.mark)==exists
    if exists:assert (g.skills.mechanics.mark.preparation_remaining>1e-9)==preparing
    assert g.events.count('mark_ready')==(0 if preparing else 1)


@pytest.mark.parametrize('skill',['assassin_cut','precision_strike'])
def test_preparing_ordinary_then_ready_once_and_rng(skill):
    g=arena();h=arena()
    if skill=='precision_strike':learn(g,skill,2);learn(h,skill,2)
    mark(g);g._cast(CastSkill(skill,target_id=1));h._cast(CastSkill(skill,target_id=1))
    assert g.damage_events[-1]==h.damage_events[-1] and g.skills.mechanics.mark
    g.skills.mechanics.advance(1,g);g.skills.cooldowns.clear();h.skills.cooldowns.clear()
    g._cast(CastSkill(skill,target_id=1));h._cast(CastSkill(skill,target_id=1))
    assert g.damage_events[-1].amount==pytest.approx(h.damage_events[-1].amount*1.75)
    assert g.rng.getstate()==h.rng.getstate() and g.skills.mechanics.mark is None
    g.skills.cooldowns.clear();h.skills.cooldowns.clear()
    g._cast(CastSkill(skill,target_id=1));h._cast(CastSkill(skill,target_id=1))
    assert g.damage_events[-1]==h.damage_events[-1] and g.events.count('mark_consumed')==1


@pytest.mark.parametrize('mode',['wrong_target','cooldown','energy','zero','periodic','secondary'])
def test_nonqualifying_actions_preserve_mark(mode):
    g=arena();learn(g,'precision_strike',2);m=mark(g,True)
    if mode=='wrong_target':g._cast(CastSkill('assassin_cut',target_id=2))
    if mode=='cooldown':g.skills.cooldowns['assassin_cut']=2;g._cast(CastSkill('assassin_cut',target_id=1))
    if mode=='energy':g.player.stats.resource=0;g._cast(CastSkill('precision_strike',target_id=1))
    if mode=='zero':
        g.player.stats.recalculate((StatModifier('attack_power',percent=-1),))
        g._cast(CastSkill('assassin_cut',target_id=1));assert g.damage_events[-1].amount==0
    if mode=='periodic':
        t=g.enemies[0];t.effects.append(StatusEffect('poison',2,0,2,1,tick_interval=1,tick_remaining=0,tick_damage=1))
        advance_effects(t,.1)
    if mode=='secondary':
        from scriptfall.game.combat.actions import apply_damage
        g._record_damage(apply_damage(DamageRequest(0,1,SKILLS['assassin_cut'].damage_type,5,0,'proc'),g.player,g.enemies[0],g.rng))
    assert g.skills.mechanics.mark is m and g.events.count('mark_consumed')==0


def test_multihit_primary_only_and_recursive_proc_boundary():
    g=arena();h=arena();mark(g,True)
    original=g.skills.definition('assassin_cut')
    g.skills._definitions[('assassin_cut',1)]=replace(original,hits=3,area_of_effect=20)
    h.skills._definitions[('assassin_cut',1)]=replace(original,hits=3,area_of_effect=20)
    class Powers:
        def prepare(self,s,c):return s
        def after_cast(self,*args):
            assert g.skills.mechanics.mark is None
            return (DamageRequest(0,1,original.damage_type,5,0,'secondary'),)
        def on_kills(self,*a):pass
        def trigger(self, hook, caster):
            assert hook == 'mark_prime' and g.skills.mechanics.mark is None
    ge=cast_skill(CastSkill('assassin_cut',target_id=1),g.player,g.enemies,g.skills,g.rng,powers=Powers())
    he=cast_skill(CastSkill('assassin_cut',target_id=1),h.player,h.enemies,h.skills,h.rng)
    assert ge[0].amount==pytest.approx(he[0].amount*1.75)
    assert ge[1:6]==he[1:6] and len(ge)==7
    assert g.events.count('mark_consumed')==1


@pytest.mark.parametrize('change',['target_death','owner_death','run','reset','source'])
def test_lifecycle(change):
    g=arena();mark(g)
    if change=='target_death':g.enemies[0].hp=0
    if change=='owner_death':g.player.hp=0;g._record_player_death()
    if change=='run':g.world.run+=1
    if change=='reset':g.reset_mechanics()
    if change=='source':g.skills.set_board(g.skills.board.remove('patient_mark'))
    g.skills.mechanics.advance(.01,g);assert g.skills.mechanics.mark is None


@pytest.mark.parametrize('command',[UnequipSkill(1),RespecSkills(),UpgradeSkill('patient_mark'),AllocateAttribute('intelligence'),ResetParagon()])
@pytest.mark.parametrize('success',[True,False])
def test_build_transaction_mark_contract(command,success):
    g=arena();m=mark(g,True);before=(dict(g.skills.ranks),list(g.skills.slots),g.skills.skill_points,g.player.hp,g.player.stats.resource,g.attributes.allocations)
    g.skills.persist=g.attributes.persist=g.paragon.persist=lambda:success
    cooldowns=dict(g.skills.cooldowns)
    g._command(command)
    if success:assert g.skills.mechanics.mark is None
    else:
        assert g.skills.mechanics.mark is m
        assert before==(dict(g.skills.ranks),list(g.skills.slots),g.skills.skill_points,g.player.hp,g.player.stats.resource,g.attributes.allocations)
    assert cooldowns==g.skills.cooldowns


@pytest.mark.parametrize('success',[True,False])
def test_preset_save_preview_and_apply(success):
    g=arena();m=mark(g,True)
    g._command(SaveBuildPreset('opportunity'));assert g.skills.mechanics.mark is m
    snap=g.snapshot();assert snap.mark.ready and g.skills.mechanics.mark is m
    record=g.presets.records[0]
    assert 'mark' not in record.__dict__
    g.presets.persist=lambda:success
    g._command(ApplyBuildPreset(record.id))
    assert (g.skills.mechanics.mark is None) if success else (g.skills.mechanics.mark is m)


@pytest.mark.parametrize('rank',range(1,11))
def test_rank_timing_and_attribute_preview(rank):
    g=arena();s=prepare_skill(SKILLS['patient_mark'].at_rank(rank),g.player,g.skills)
    assert s.buff_duration==1 and s.slow_duration==2 and s.status_bonus==.75
    from scriptfall.game.attributes import preview_snapshot
    preview=preview_snapshot(g.snapshot(),'intelligence',2)
    g._command(AllocateAttribute('intelligence',2))
    assert preview.after==g.player.stats.derived
    assert g.player.stats.derived.max_resource==72


def test_passive_slot_window_snapshot_and_public_fog_immutable_parity():
    g=arena();learn(g,'patient_focus',2)
    for _ in range(9):g._command(UpgradeSkill('patient_focus'))
    m=mark(g);assert m.ready_remaining==pytest.approx(2.75)
    p=PlayerAPI(g.snapshot,g.commands.submit);snap=g.snapshot();assert p.mark==snap.mark
    with pytest.raises(FrozenInstanceError):snap.mark.target_id=2
    g.world.visible=lambda *a:False
    hidden=g.snapshot().mark;assert hidden.target_id is None and hidden.preparation_remaining==1
    assert not g.snapshot().enemies and m.target_id==1
    g.world.visible=lambda *a:True
    g.skills.mechanics.advance(1,g);p.cast('assassin_cut',target=1);g.tick()
    assert g.skills.mechanics.mark is None


def test_precision_cost_and_movement_block_rejection():
    g=arena();learn(g,'precision_strike',2);learn(g,'measured_step',3)
    before=g.player.stats.resource;g._cast(CastSkill('precision_strike',target_id=1))
    assert before-g.player.stats.resource==18
    g.world.discovered.clear();before=g.player.stats.resource;position=(g.player.x,g.player.y)
    g._cast(CastSkill('measured_step',position=(g.player.x+10,g.player.y)))
    assert (g.player.x,g.player.y)==position and g.player.stats.resource==before


def test_rewards_purge_and_paragon_exactly_once():
    from scriptfall.game.combat.damage import DamageEvent
    from scriptfall.game.skills import DamageType
    g=Simulation('assassin',start='town',progression=Progression(40))
    entrance=next(o for o in g.world.object_views() if o.kind=='entrance')
    g.player.x,g.player.y=entrance.position;g._command(EnterDungeon(tier=1,seed=123))
    enemy=g.enemies[0];g.player.x=enemy.x-1;g.player.y=enemy.y
    g.world.discover((g.player.x,g.player.y))
    assert g.world.known((enemy.x,enemy.y))
    assert g.world.visible((g.player.x,g.player.y),(enemy.x,enemy.y))
    g._cast(CastSkill('patient_mark',target_id=enemy.id));g.skills.mechanics.advance(1,g)
    assert g.world.objective.kind=='purge' and g.world.objective.progress==0
    enemy.hp=1;g._cast(CastSkill('assassin_cut',target_id=enemy.id))
    assert g.skills.mechanics.mark is None and g.events.count('mark_consumed')==1
    assert g.world.objective.progress==1 and g.paragon.xp>0
    durable=(g.paragon.view(),len(g.items.ground),g.world.objective.progress)
    g._record_damage(DamageEvent(0,enemy.id,DamageType.PHYSICAL,100,False))
    assert g.events.count('enemy_died')==1
    assert durable==(g.paragon.view(),len(g.items.ground),g.world.objective.progress)


def test_same_tick_command_order_and_ready_boundary():
    g=arena();g.commands.submit(CastSkill('patient_mark',target_id=1));g.commands.submit(CastSkill('assassin_cut',target_id=1));g.tick()
    assert g.events.count('mark_applied')==1 and g.events.count('mark_consumed')==0
    assert g.skills.mechanics.mark.preparation_remaining==1
    g.skills.mechanics.advance(1-1/60,g);g.skills.cooldowns.clear()
    g.commands.submit(CastSkill('assassin_cut',target_id=1));g.commands.submit(CastSkill('precision_strike',target_id=1));g.tick()
    assert g.events.count('mark_ready')==1 and g.events.count('mark_consumed')==1


@pytest.mark.parametrize('skill',['patient_mark','assassin_cut','precision_strike','measured_step'])
def test_manual_python_command_parity_and_observation_purity(skill):
    a,b=arena(),arena()
    if skill in ('precision_strike','measured_step'):
        learn(a,skill,2);learn(b,skill,2)
    api=PlayerAPI(b.snapshot,b.commands.submit)
    if skill=='measured_step':
        position=(a.player.x+10,a.player.y)
        a._command(CastSkill(skill,position=position));api.cast(skill,position=position)
    else:a._command(CastSkill(skill,target_id=1));api.cast(skill,target=1)
    for cmd in b.commands.drain():b._command(cmd)
    assert a.player.stats.resource==b.player.stats.resource and a.enemies[0].hp==b.enemies[0].hp
    assert a.skills.cooldowns==b.skills.cooldowns and a.skills.mechanics.mark==b.skills.mechanics.mark
    before=(b.rng.getstate(),b.player.stats.resource,b.skills.action_sequence,b.skills.mechanics.mark)
    for _ in range(10):api.skills();api.skill_ready(skill);api.mark
    assert before==(b.rng.getstate(),b.player.stats.resource,b.skills.action_sequence,b.skills.mechanics.mark)


def test_pending_autosave_failed_build_preserves_transient(tmp_path):
    a=Application.open(tmp_path/'pending.db',new=True,class_id='assassin');g=a.simulation
    g.start_training();g._cast(CastSkill('patient_mark',target_id=g.enemies[0].id));m=g.skills.mechanics.mark
    a._observe();a._revision+=1
    with patch.object(a.repository,'save',side_effect=RuntimeError('isolated failed save')):
        g._command(UnequipSkill(1))
    assert g.skills.mechanics.mark is m and a.pending_save
    assert a.save();a.close()


def test_shared_paragon_and_gear_resource_effects():
    from scriptfall.game.paragon import Paragon
    g=arena();g._command(AllocateAttribute('intelligence',10))
    g.paragon=Paragon(4,0,(("max_health",1),("armor",1),("max_resource",1),("resource_regeneration",1)))
    g.player.stats.set_paragon_modifiers(g.paragon.modifiers())
    before=g.player.stats.derived
    g.player.stats.set_equipment_modifiers((StatModifier('max_resource',flat=5),StatModifier('resource_regeneration',flat=1)))
    assert before.max_resource==82 and before.resource_regeneration==pytest.approx(8.2)
    assert g.player.stats.derived.max_resource==87 and g.player.stats.derived.resource_regeneration==pytest.approx(9.2)
    assert g.skills.skill_points==80


def test_assets_mark_hud_and_effective_facts(monkeypatch):
    import pygame
    from scriptfall.ui.presentation import Presentation
    from scriptfall.ui.world import draw_world
    from scriptfall.ui.builds import BuildPanel
    monkeypatch.setenv('SDL_VIDEODRIVER','dummy');pygame.display.init();pygame.font.init()
    pygame.display.set_mode((480,270))
    try:
        g=arena();mark(g);scene=Presentation(audio=False)
        for visible,ready in ((True,False),(True,True),(False,True)):
            if ready and g.skills.mechanics.mark.preparation_remaining:g.skills.mechanics.advance(1,g)
            g.world.visible=lambda *a:visible
            state=g.snapshot();scene.update(state)
            assert scene.actor_sprite(state.player,state).get_width()>0
            draw_world(pygame.Surface((480,270)),state,pygame.font.Font(None,12),scene)
        assert all(scene.assets.sprite('icon_'+s).get_width()>0 for s in g.class_definition.active_skills)
        g.reset_mechanics();s=prepare_skill(g.skills.definition('patient_mark'),g.player,g.skills)
        assert any('Prepare 1s / ready 2s' in line for line in BuildPanel.facts(s))
    finally:pygame.display.quit()
