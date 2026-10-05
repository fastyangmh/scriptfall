"""F11 deterministic outcomes, identity and transactions; no owned save inputs."""
from dataclasses import FrozenInstanceError, replace
from random import Random
import pytest
from scriptfall.application import Application
from scriptfall.game.commands import (CastSkill, EquipItem, UnequipItem, UnequipSkill,
    SaveBuildPreset, ApplyBuildPreset, AllocateAttribute, ResetAttributes, AllocateParagon,
    DepositItem, WithdrawItem, SetItemProtected, ExecuteItemBatch, RegroupMinions, FocusMinions)
from scriptfall.game.items.powers import LEGENDARY_POWERS, PowerHook
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.views import item_view
from scriptfall.game.combat.effects import advance_effects
from scriptfall.game.combat.actions import prepare_skill, cast_skill, apply_damage
from scriptfall.game.combat.damage import DamageRequest
from scriptfall.game.skills import DamageType
from scriptfall.game.town import NPCS
from scriptfall.game.item_safety import preview_batch, execute_batch
from scriptfall.scripting.api import PlayerAPI
from tools.f11_measurements import POWERS, fixture, run

IDS = tuple(id for powers in POWERS.values() for id in powers)


def gear(id, seed=19):
    return generate_item('copper_ring', Rarity.LEGENDARY, 20, Random(seed),
                         class_id=LEGENDARY_POWERS[id].class_id, power_weights=((id, 1),))


def effect(g, id):
    return next((e for e in g.player.effects if e.id == 'power:'+id), None)


def cast(g, id, **kwargs):
    g._command(CastSkill(id, **kwargs))


def arm(g, id):
    # Synthetic setup only for lifecycle/transaction tests; activation tests below
    # reach effects exclusively through committed class commands/outcomes.
    g.powers._buff(g.player, LEGENDARY_POWERS[id], duration=2)
    g.sync_effect_stats()


@pytest.mark.parametrize('id', IDS)
def test_generation_eligibility_off_class_and_duplicate_policy(id):
    p = LEGENDARY_POWERS[id]
    for base in BASE_ITEMS.values():
        assert p.eligible(base.item_type, 20, p.class_id) == (base.item_type in p.allowed_item_types)
        assert not p.eligible(base.item_type, 20, 'mage')
    assert not p.eligible(BASE_ITEMS['copper_ring'].item_type, 0, p.class_id)
    g = fixture(p.class_id, id)
    item = gear(id, 20);g.items.inventory.add(item);g._command(EquipItem(item.id, 'ring_2'))
    assert [p.id for p in g.powers.active].count(id) == 1
    other = fixture('knight' if p.class_id != 'knight' else 'summoner')
    other.items.inventory.add(gear(id));other._command(EquipItem(gear(id).id, 'ring_2'))
    assert id not in {p.id for p in other.powers.active}
    original = item_view(item).legendary_power
    assert original.id == id and original.class_id == p.class_id
    with pytest.raises(FrozenInstanceError): original.id = 'changed'
    with pytest.raises(ValueError):
        generate_item('copper_ring', Rarity.LEGENDARY, 20, Random(7), class_id='mage', power_weights=((id, 1),))


@pytest.mark.parametrize('id', IDS)
def test_item_save_stash_protection_and_bulk_identity(tmp_path, id):
    p=LEGENDARY_POWERS[id];path=tmp_path/(id+'.db')
    app=Application.open(path,class_id=p.class_id,new=True,log=lambda _:None)
    g=app.simulation;item=gear(id);g.items.inventory.add(item)
    g._command(SetItemProtected(item.id,True,g.character_id));item=g.items.inventory.get(item.id)
    g.player.x,g.player.y=NPCS['town:stash'].position
    g._command(DepositItem(item.id,g.character_id));assert g.items.stash.get(item.id)==item
    assert app.save();app.close()
    app=Application.open(path,log=lambda _:None);g=app.simulation
    assert g.items.stash.get(item.id)==item
    g.player.x,g.player.y=NPCS['town:stash'].position
    g._command(WithdrawItem(item.id,g.character_id));assert g.items.inventory.get(item.id)==item
    g.player.x,g.player.y=NPCS['town:blacksmith'].position
    assert not preview_batch(g.snapshot(),'salvage',(item.id,)).executable
    g._command(SetItemProtected(item.id,False,g.character_id))
    quote=preview_batch(g.snapshot(),'salvage',(item.id,));assert quote.executable
    assert id not in g.crafting.unlocked
    execute_batch(g,ExecuteItemBatch(quote))
    assert id in g.crafting.unlocked and not g.items.inventory.items()
    execute_batch(g,ExecuteItemBatch(quote));assert g.events.count('item_batch_completed')==1
    app.close()


@pytest.mark.parametrize('id', IDS)
@pytest.mark.parametrize('change', ['skill', 'preset', 'attribute', 'reset', 'paragon'])
def test_successful_build_cleanup_and_failed_transaction_restoration(id,change):
    g=fixture(LEGENDARY_POWERS[id].class_id,id)
    g.world.kind='town'
    if change=='preset':
        g._command(SaveBuildPreset('F11'));command=ApplyBuildPreset(g.presets.records[0].id);owner=g.presets
    elif change=='skill': command=UnequipSkill(1);owner=g.skills
    elif change=='attribute': command=AllocateAttribute('strength',1);owner=g.attributes
    elif change=='reset': command=ResetAttributes();owner=g.attributes
    else:
        g.paragon.level=1;command=AllocateParagon('max_health',1);owner=g.paragon
    arm(g,id);before=(g.player.stats.resource,g.player.stats.health,list(g.skills.slots),g.player.stats.derived)
    existing=effect(g,id);owner.persist=lambda:False
    g._command(command)
    assert effect(g,id) is existing and existing.remaining==2
    assert (g.player.stats.resource,g.player.stats.health,list(g.skills.slots),g.player.stats.derived)==before
    owner.persist=lambda:True;g._command(command)
    assert effect(g,id) is None


@pytest.mark.parametrize('id', IDS)
def test_death_run_unequip_cleanup_and_observation_purity(id):
    g=fixture(LEGENDARY_POWERS[id].class_id,id);arm(g,id)
    before=(g.rng.getstate(),g.player.stats.resource,tuple(g.player.effects),g.events.views())
    api=PlayerAPI(g.snapshot,g.commands.submit)
    first=api.equipment();second=api.equipment()
    assert first==second and first['ring_1'].legendary_power.id==id
    assert before==(g.rng.getstate(),g.player.stats.resource,tuple(g.player.effects),g.events.views())
    g._command(UnequipItem('ring_1'));assert effect(g,id) is None
    item=g.items.inventory.items()[0];g._command(EquipItem(item.id,'ring_1'));arm(g,id)
    g.reset_mechanics();assert effect(g,id) is None
    arm(g,id);g.player.hp=1
    g.enemy_damage(g.enemies[0],DamageType.PHYSICAL,multiplier=1000)
    assert g.player.hp==0 and effect(g,id) is None


def test_guard_authoritative_front_first_hit_and_combination():
    g=fixture('knight','guarded_rebuke');item=gear('sanctified_advance',20)
    g.items.inventory.add(item);g._command(EquipItem(item.id,'ring_2'))
    cast(g,'shield_guard',direction=(1,0));enemy=g.enemies[0]
    enemy.x=g.player.x-16;g.enemy_damage(enemy,DamageType.PHYSICAL);assert not effect(g,'guarded_rebuke')
    enemy.x=g.player.x+16;g.enemy_damage(enemy,DamageType.FIRE);assert not effect(g,'guarded_rebuke')
    g.enemy_damage(enemy,DamageType.PHYSICAL);buff=effect(g,'guarded_rebuke');assert buff.remaining==2
    advance_effects(g.player,.5);g.enemy_damage(enemy,DamageType.PHYSICAL)
    assert effect(g,'guarded_rebuke') is buff and buff.remaining==1.5
    cast(g,'sanctuary');assert effect(g,'sanctified_advance').remaining==3
    prepared=prepare_skill(g.skills.definition('judgment'),g.player,g.skills,g.powers)
    assert prepared.damage_multiplier==pytest.approx(2.2*1.35*1.3)
    cast(g,'judgment',target_id=1)
    assert not effect(g,'guarded_rebuke') and not effect(g,'sanctified_advance')
    assert g.skills.mechanics.mark is None


@pytest.mark.parametrize('id,trigger,follow', [
    ('sanctified_advance','sanctuary','judgment'),
    ('measured_reserves','measured_step','assassin_cut')])
def test_cast_buffs_rejected_commands_and_exact_expiry(id,trigger,follow):
    g=fixture(LEGENDARY_POWERS[id].class_id,id)
    kwargs={'position':(g.player.x,g.player.y+8)} if trigger=='measured_step' else {}
    g.player.stats.resource=0;cast(g,trigger,**kwargs);assert not effect(g,id)
    g.player.stats.resource=g.player.stats.derived.max_resource;cast(g,trigger,**kwargs)
    e=effect(g,id);assert e and e.remaining==LEGENDARY_POWERS[id].duration
    advance_effects(g.player,.25);cast(g,trigger,**kwargs)
    assert effect(g,id) is e and e.remaining==LEGENDARY_POWERS[id].duration-.25
    advance_effects(g.player,e.remaining);assert not effect(g,id)
    assert prepare_skill(g.skills.definition(follow),g.player,g.skills,g.powers).damage_multiplier==g.skills.definition(follow).damage_multiplier


@pytest.mark.parametrize('active', [False,True])
def test_barbarian_costs_bounds_observations_and_two_power_interaction(active):
    g=fixture('barbarian','berserk_economy');item=gear('measured_slam',20)
    g.items.inventory.add(item);g._command(EquipItem(item.id,'ring_2'))
    if active: cast(g,'berserk')
    before=g.player.stats.resource
    heavy=prepare_skill(g.skills.definition('heavy_swing'),g.player,g.skills,g.powers)
    slam=prepare_skill(g.skills.definition('ground_slam'),g.player,g.skills,g.powers)
    assert heavy.resource_cost==(10 if active else 20)
    assert slam.resource_cost==(15 if active else 11.25)
    assert g.player.stats.resource==before
    cast(g,'heavy_swing',target_id=1);assert before-g.player.stats.resource==heavy.resource_cost
    before=g.player.stats.resource;cast(g,'heavy_swing',target_id=1);assert g.player.stats.resource==before
    g.player.stats.resource=0;g.skills.cooldowns.clear();cast(g,'ground_slam');assert g.player.stats.resource==0
    if active:
        berserk=next(e for e in g.player.effects if e.id=='berserk');advance_effects(g.player,berserk.remaining)
        assert prepare_skill(g.skills.definition('heavy_swing'),g.player,g.skills,g.powers).resource_cost==20
        assert g.skills.cooldowns.get('berserk',0)==0  # manually cleared fixture, no power modifies it


def test_mark_primary_multihit_followup_once_secondary_and_combination():
    g=fixture('assassin','patient_followthrough');item=gear('measured_reserves',20)
    g.items.inventory.add(item);g._command(EquipItem(item.id,'ring_2'))
    cast(g,'patient_mark',target_id=1)
    cast(g,'assassin_cut',target_id=1);assert not effect(g,'patient_followthrough')
    g.skills.mechanics.mark.preparation_remaining=0;g.skills.cooldowns.clear()
    base=g.skills.definition('assassin_cut');g.skills._definitions[('assassin_cut',1)]=replace(base,hits=3)
    events=cast_skill(CastSkill('assassin_cut',target_id=1),g.player,g.enemies,g.skills,g.rng,powers=g.powers)
    assert len(events)==3 and g.events.count('mark_consumed')==1
    assert effect(g,'patient_followthrough').remaining==2
    cast(g,'measured_step',position=(g.player.x,g.player.y+8))
    assert effect(g,'measured_reserves') and effect(g,'patient_followthrough')
    g.skills.cooldowns.clear();cast(g,'assassin_cut',target_id=1)
    assert not effect(g,'patient_followthrough')
    g.skills.cooldowns.clear();cast(g,'patient_mark',target_id=1);g.skills.mechanics.mark.preparation_remaining=0
    apply_damage(DamageRequest(0,1,DamageType.PHYSICAL,5,0,'secondary'),g.player,g.enemies[0],g.rng)
    assert g.skills.mechanics.mark is not None and not effect(g,'patient_followthrough')


def minions(g):
    cast(g,'summon_guard');cast(g,'summon_spirit')
    return g.minions.owned


def hit(g,m,target=None):
    target=target or g.enemies[0];m.attack_sequence+=1
    e=apply_damage(DamageRequest(m.actor.id,target.id,m.actor.damage_type,0,1),m.actor,target,g.rng)
    g.powers.minion_hit(g,m,target,e)
    return e


@pytest.mark.parametrize('delta,triggered',[(1.999,True),(2,False),(2.001,False)])
def test_concord_exact_window_dedup_owner_and_discarded_guard(delta,triggered):
    g=fixture('summoner','bound_concord');guard,spirit=minions(g)
    hit(g,guard);advance_effects(g.enemies[0],delta);e=hit(g,spirit)
    assert bool(effect(g,'bound_concord'))==triggered
    g.powers.minion_hit(g,spirit,g.enemies[0],e)
    assert g.events.count('legendary_triggered')==int(triggered)
    g.clear_legendary_transients();hit(g,guard);guard.actor.hp=0;g.minions.reconcile(g)
    assert not any(e.id=='concord_guard' for e in g.enemies[0].effects)
    hit(g,spirit);assert not effect(g,'bound_concord')
    spirit.owner_id='foreign';hit(g,spirit);assert not effect(g,'bound_concord')


def test_concord_cooldown_multi_target_and_regroup_combination():
    g=fixture('summoner','bound_concord');item=gear('regrouping_stride',20)
    g.items.inventory.add(item);g._command(EquipItem(item.id,'ring_2'));guard,spirit=minions(g)
    hit(g,guard);hit(g,spirit);assert effect(g,'bound_concord')
    other=replace(g.enemies[0],id=2,effects=[]);g.enemies.append(other)
    hit(g,guard,other);hit(g,spirit,other);assert g.events.count('legendary_triggered')==1
    advance_effects(g.player,4);hit(g,guard);hit(g,spirit);assert g.events.count('legendary_triggered')==2
    g._command(RegroupMinions());assert len(g.minions.owned)==2
    g.minions.update(g,0)
    assert all(m.actor.stats.derived.movement_speed==135 for m in g.minions.owned)
    g._command(RegroupMinions());assert g.events.count('legendary_triggered')==3
    for m in g.minions.owned: advance_effects(m.actor,2)
    g.minions.update(g,0);assert all(m.actor.stats.derived.movement_speed==90 for m in g.minions.owned)
    g._command(FocusMinions(1));assert g.events.count('legendary_triggered')==3
    advance_effects(g.player,6);g._command(RegroupMinions());assert g.events.count('legendary_triggered')==4
    g._command(UnequipItem('ring_2'))
    assert all(not any(e.id.startswith('power:') for e in m.actor.effects) for m in g.minions.owned)


@pytest.mark.parametrize('class_id', POWERS)
def test_three_way_controlled_mechanic_comparison(class_id):
    cases=[run(class_id,p) for p in (None,*POWERS[class_id])]
    assert all(c['initial']==cases[0]['initial'] for c in cases)
    assert all(c['completion'] and c['deaths']==0 and c['duration_seconds']==12 for c in cases)
    assert cases==[run(class_id,p) for p in (None,*POWERS[class_id])]
    a,b,c=cases
    if class_id=='summoner':
        assert b['mechanic_facts']['legendary_activations']>a['mechanic_facts']['legendary_activations']
        assert c['peak_minion_speed']==135 and a['peak_minion_speed']==90
    elif class_id=='knight':
        assert b['damage_dealt']>a['damage_dealt'] and c['damage_dealt']>a['damage_dealt']
        assert a['qualifying_guards']==b['qualifying_guards']==c['qualifying_guards']
    elif class_id=='barbarian':
        assert b['mechanic_facts']['resource_spent']<a['mechanic_facts']['resource_spent']
        assert c['mechanic_facts']['resource_spent']<a['mechanic_facts']['resource_spent']
    else:
        assert b['damage_dealt']>a['damage_dealt']
        assert c['mechanic_facts']['legendary_activations']>a['mechanic_facts']['legendary_activations']


@pytest.mark.parametrize('id', IDS)
def test_off_class_owned_save_and_duplicate_equipped_roundtrip(tmp_path,id):
    other='mage';p=tmp_path/(id+'-offclass.db')
    app=Application.open(p,class_id=other,new=True,log=lambda _:None);g=app.simulation
    item=gear(id);g.items.inventory.add(item);g._command(EquipItem(item.id,'ring_1'))
    assert not g.powers.active and app.save();app.close()
    app=Application.open(p,log=lambda _:None);g=app.simulation
    assert g.items.equipment.items()[0][1]==item and not g.powers.active
    assert item_view(g.items.equipment.items()[0][1]).legendary_power.class_id==LEGENDARY_POWERS[id].class_id
    app.close()
    app=Application.open(tmp_path/(id+'-duplicates.db'),class_id=LEGENDARY_POWERS[id].class_id,new=True,log=lambda _:None)
    g=app.simulation
    for slot,seed in [('ring_1',19),('ring_2',20)]:
        item=gear(id,seed);g.items.inventory.add(item);g._command(EquipItem(item.id,slot))
    assert [p.id for p in g.powers.active]==[id]
    arm(g,id);assert app.save();app.close()
    app=Application.open(tmp_path/(id+'-duplicates.db'),log=lambda _:None);g=app.simulation
    assert [p.id for p in g.powers.active]==[id] and not g.player.effects
    g._command(UnequipItem('ring_1'));assert [p.id for p in g.powers.active]==[id]
    app.close()


@pytest.mark.parametrize('id',IDS)
def test_enhancement_reroll_and_failure_preserve_power_identity(id):
    from scriptfall.game.commands import EnhanceItem, RerollAffix
    g=fixture(LEGENDARY_POWERS[id].class_id,id);g.world.kind='town';g._command(UnequipItem('ring_1'))
    item=g.items.inventory.items()[0];g.player.x,g.player.y=NPCS['town:blacksmith'].position
    g.economy.wallet.gain(100000);g.crafting.balances={k:100 for k in g.crafting.balances}
    g._command(EnhanceItem(item.id,g.economy.sequence));enhanced=g.items.inventory.get(item.id)
    assert enhanced.enhancement_level==1 and enhanced.legendary_power_id==id
    g._command(RerollAffix(item.id,0,0,g.crafting.sequence));rerolled=g.items.inventory.get(item.id)
    assert rerolled.reroll_count==1 and rerolled.legendary_power_id==id
    before=(rerolled,g.economy.wallet.gold,dict(g.crafting.balances))
    g.economy.persist=lambda:False
    g._command(RerollAffix(item.id,0,0,g.crafting.sequence))
    assert (g.items.inventory.get(item.id),g.economy.wallet.gold,dict(g.crafting.balances))==before


def test_guard_adds_no_damage_rng_or_resolve_and_berserk_drawback_unchanged():
    a=fixture('knight');b=fixture('knight','guarded_rebuke')
    for g in (a,b):cast(g,'shield_guard',direction=(1,0))
    assert a.enemy_damage(a.enemies[0],DamageType.PHYSICAL)==b.enemy_damage(b.enemies[0],DamageType.PHYSICAL)
    assert a.rng.getstate()==b.rng.getstate() and a.player.stats.resource==b.player.stats.resource
    a=fixture('barbarian');b=fixture('barbarian','berserk_economy')
    for g in (a,b):cast(g,'berserk')
    assert a.enemy_damage(a.enemies[0],DamageType.PHYSICAL)==b.enemy_damage(b.enemies[0],DamageType.PHYSICAL)
    assert a.skills.cooldowns['berserk']==b.skills.cooldowns['berserk']>=7


def test_regroup_rejections_gates_and_build_cleanup_on_actual_minions():
    g=fixture('summoner','regrouping_stride');g._command(RegroupMinions())
    assert not g.player.effects and g.events.count('legendary_triggered')==0
    minions(g);g._command(FocusMinions(999));assert g.events.count('legendary_triggered')==0
    g._command(RegroupMinions());g.minions.update(g,0)
    assert all(m.actor.stats.derived.movement_speed==135 for m in g.minions.owned)
    advance_effects(g.player,5.999);g._command(RegroupMinions());assert g.events.count('legendary_triggered')==1
    advance_effects(g.player,.001);g._command(RegroupMinions());assert g.events.count('legendary_triggered')==2
    g.world.kind='town';g._command(ResetAttributes())
    assert all(m.actor.stats.derived.movement_speed==90 for m in g.minions.owned)
    assert not g.player.effects


def test_concord_zero_secondary_wrong_target_and_no_minion_retention():
    import weakref,gc
    from scriptfall.game.combat.damage import DamageEvent
    g=fixture('summoner','bound_concord');guard,spirit=minions(g)
    for amount,power in [(0,None),(1,'secondary')]:
        guard.attack_sequence+=1
        g.powers.minion_hit(g,guard,g.enemies[0],DamageEvent(guard.actor.id,1,DamageType.PHYSICAL,amount,False,power))
        assert not any(e.id=='concord_guard' for e in g.enemies[0].effects)
    hit(g,guard);ref=weakref.ref(guard);actor_ref=weakref.ref(guard.actor)
    guard.actor.hp=0;g.minions.reconcile(g);del guard;gc.collect()
    assert ref() is None and actor_ref() is None
    hit(g,spirit);assert not effect(g,'bound_concord')


@pytest.mark.parametrize('id', ['guarded_rebuke','sanctified_advance','patient_followthrough'])
@pytest.mark.parametrize('elapsed,active',[(1.999,True),(2,False),(2.001,False)])
def test_prime_exact_boundary_and_multitarget_consumption(id,elapsed,active):
    g=fixture(LEGENDARY_POWERS[id].class_id,id)
    arm(g,id);advance_effects(g.player,elapsed)
    skill=g.skills.skill_ids[0];base=g.skills.definition(skill)
    g.skills._definitions[(skill,1)]=replace(base,hits=3,area_of_effect=20)
    prepared=prepare_skill(g.skills.definition(skill),g.player,g.skills,g.powers)
    assert prepared.damage_multiplier==pytest.approx(base.damage_multiplier*(1+LEGENDARY_POWERS[id].value if active else 1))
    g.enemies.append(replace(g.enemies[0],id=2,effects=[]))
    events=cast_skill(CastSkill(skill,target_id=1),g.player,g.enemies,g.skills,g.rng,powers=g.powers)
    assert len(events)==6 and not effect(g,id)
    assert prepare_skill(g.skills.definition(skill),g.player,g.skills,g.powers).damage_multiplier==base.damage_multiplier


@pytest.mark.parametrize('id',['bound_concord','measured_reserves'])
@pytest.mark.parametrize('change',['preset','attribute','paragon'])
def test_final_build_previews_exclude_cleared_f11_modifiers(id,change):
    from scriptfall.game.presets import preview_preset
    from scriptfall.game.attributes import preview_snapshot
    from scriptfall.game.paragon import preview_snapshot as paragon_preview
    g=fixture(LEGENDARY_POWERS[id].class_id,id);g.world.kind='town'
    g._command(SaveBuildPreset('F11 preview'));arm(g,id);snapshot=g.snapshot()
    if change=='preset':
        command=ApplyBuildPreset(g.presets.records[0].id);after=preview_preset(snapshot,command.preset_id).after
    elif change=='attribute':
        command=AllocateAttribute('strength',1);after=preview_snapshot(snapshot,'strength').after
    else:
        g.paragon.level=1;command=AllocateParagon('max_health',1);after=paragon_preview(g.snapshot(),'max_health').after
    assert effect(g,id) and g.player.stats.derived.resource_regeneration>after.resource_regeneration
    g._command(command);assert g.player.stats.derived==after and effect(g,id) is None


def test_mark_consumption_and_same_duration_reprime_report_once_each():
    g=fixture('assassin','patient_followthrough');arm(g,'patient_followthrough')
    cast(g,'patient_mark',target_id=1);g.skills.mechanics.mark.preparation_remaining=0
    cast(g,'assassin_cut',target_id=1)
    assert g.training.view.legendary_activations==2  # one prior prime used, one new grant
    assert g.events.count('legendary_triggered')==1
    before=(g.training.view,g.events.views(),g.rng.getstate())
    for _ in range(3):g.snapshot()
    assert before==(g.training.view,g.events.views(),g.rng.getstate())
    assert effect(g,'patient_followthrough').remaining==2


def test_actual_minion_buffs_markers_and_gates_survive_failed_build_only():
    g=fixture('summoner','bound_concord');item=gear('regrouping_stride',20)
    g.items.inventory.add(item);g._command(EquipItem(item.id,'ring_2'));guard,spirit=minions(g)
    hit(g,guard);g._command(RegroupMinions());g.minions.update(g,0)
    assert guard.actor.stats.derived.movement_speed==135
    state=(tuple(guard.actor.effects),tuple(spirit.actor.effects),tuple(g.player.effects),tuple(g.enemies[0].effects))
    g.world.kind='town';g.skills.persist=lambda:False;g._command(UnequipSkill(1))
    assert state==(tuple(guard.actor.effects),tuple(spirit.actor.effects),tuple(g.player.effects),tuple(g.enemies[0].effects))
    assert guard in g.minions.owned and guard.actor.stats.derived.movement_speed==135
    g.skills.persist=lambda:True;g._command(UnequipSkill(1))
    assert guard not in g.minions.owned and spirit in g.minions.owned
    assert not g.player.effects and not g.enemies[0].effects and spirit.actor.stats.derived.movement_speed==90


@pytest.mark.parametrize('id',IDS)
def test_off_class_forge_keeps_existing_type_eligibility_without_activation(id):
    from scriptfall.game.commands import ApplyLegendaryPower
    g=fixture('knight' if LEGENDARY_POWERS[id].class_id!='knight' else 'summoner')
    g.world.kind='town';g._command(UnequipItem('ring_1'));item=g.items.inventory.items()[0]
    g.player.x,g.player.y=NPCS['town:blacksmith'].position
    g.crafting.unlocked.add(id);g.crafting.balances['legendary_essence']=2
    before=(item,dict(g.crafting.balances),set(g.crafting.unlocked),g.crafting.sequence)
    g._command(ApplyLegendaryPower(item.id,id))
    modified=g.items.inventory.get(item.id)
    assert modified==replace(item,legendary_power_id=id,power_changed=True)
    assert g.crafting.balances['legendary_essence']==before[1]['legendary_essence']-1
    assert g.crafting.unlocked==before[2] and g.crafting.sequence==before[3]
    assert g.events.count('legendary_power_applied')==1
    g._command(EquipItem(item.id,'ring_1'))
    assert not g.powers.active and item_view(modified).legendary_power.class_id==LEGENDARY_POWERS[id].class_id
