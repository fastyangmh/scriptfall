"""Natural level-1-to-40 campaigns through public APIs and ordinary commands.

Run: .venv/bin/python -m tools.natural_progression --output <new directory>
No original user data is opened. Output directories must not already exist.
"""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
import json
import shutil
import sqlite3
from hashlib import sha256
import sys
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import scriptfall
from scriptfall import player, world
from scriptfall.application import Application
from scriptfall.game.commands import BuyItem, EnhanceItem
from scriptfall.game.classes import CLASSES
from scriptfall.scripting.runtime import ScriptRuntime

CHECKPOINTS = (1,5,10,20,24,28,30,32,36,40)
# Predetermined before observing results; same seed for paired policy comparisons.
SEEDS = {c: 27001+i for i,c in enumerate(CLASSES)}
ADDITIONAL_SEEDS = (27101,27201,27301)

# Maintained class-mechanic recipes; legal town respec at level 10.
FOCUSED = {
 'warrior': ('cleave','bulwark','pressing_advance','heavy_strike'),
 'ranger': ('binding_arrow','reposition','aimed_shot','spacing_shot'),
 'mage': ('arcane_pulse','flame_wave','thermal_exchange','ice_lance'),
 'rogue': ('poison_blade','quick_strike','finisher','venom_throw'),
 'martial_artist': ('jab','roundhouse','counter','turning_sweep'),
 'summoner': ('summon_guard','summon_spirit','directed_ward','spirit_bolt'),
 'knight': ('sanctuary','shield_guard','judgment','resolve_wave'),
 'barbarian': ('fury_strike','berserk','heavy_swing','fury_surge'),
 'assassin': ('patient_mark','prepared_dart','precision_strike','measured_step'),
}


def approach(obj):
    if world.can_interact(obj):
        player.interact(obj)
    else:
        path=world.path_to(*obj.position)
        if path: player.move_to(*path[-1])
        else: player.explore()


def upgrade():
    weights={'max_health':.15,'armor':2,'attack_power':3,'attack_speed':40,
             'strength':1,'dexterity':1,'intelligence':1,'critical_chance':80,
             'critical_damage':20,'resource_regeneration':2,'max_resource':.1}
    best=None
    for item in player.inventory():
        for slot in (('ring_1','ring_2') if item.item_type=='ring' else (None,)):
            changes=player.compare(item,slot)
            score=sum(weights.get(k,0)*v for k,v in changes.items())
            if score>0.01 and (best is None or score>best[0]): best=(score,item,slot)
    if best:
        player.equip(best[1],best[2]);return True
    return False


class Policy:
    def __init__(self, cls, arm, enhance=False, journey=False):
        self.cls,self.arm,self.enhance=cls,arm,enhance
        self.journey = journey
        self.phase='merchant';self.town_run=-1;self.saved=False;self.refocused=False
        self.postcap=0;self.cap_run=None;self.last_enemy=None
        self.visits=Counter();self.missing_presets=[]
        self.resource_samples=Counter();self.resource_min=None;self.resource_max=None
        self.completed_tiers=set();self.entered_tier=None;self.completed_count=0

    def update(self,g):
        if not player.hp:return
        if world.in_town():
            if world.completed_runs>self.completed_count and self.entered_tier:
                self.completed_tiers.add(self.entered_tier)
            self.completed_count=world.completed_runs
            if self.town_run!=g.world.run:
                self.town_run=g.world.run;self.phase='merchant'
            if player.attribute_points:
                # Class primary mixed with survivability, same rule across classes.
                primary=CLASSES[self.cls].primary_stat
                allocated=sum(v.allocated for v in player.attributes())
                attribute='strength' if allocated%3==2 else primary
                player.allocate_attribute(attribute);return
            if self.arm=='mechanic' and player.level>=10:
                if not self.refocused:
                    player.respec_skills();self.refocused=True;return
                for slot,id in enumerate(FOCUSED[self.cls]):
                    skill=next(s for s in player.available_skills() if s.id==id)
                    if not skill.learned:
                        if player.skill_points and skill.unlock_level<=player.level:player.learn_skill(id);return
                    elif player.skill_slots()[slot]!=id:
                        player.equip_skill(id,slot);return
            for s in sorted(player.skills(),key=lambda s:(s.category!='active',s.rank,s.id)):
                focused = self.arm=='general' or s.id in (FOCUSED[self.cls] if self.refocused else player.skill_slots())
                if focused and s.learned and s.unlock_level<=player.level and not s.upgrade_reason and s.next_rank_cost is not None:
                    player.upgrade_skill(s.id);return
            for t in player.talents():
                if t.state=='available':player.allocate_talent(t.id);return
            if upgrade():return
            if player.level>=10 and not self.saved:
                player.save_build_preset('Natural level 10',capture_equipment=True);self.saved=True;return
            if self.phase=='merchant':
                npc=next(n for n in world.town_npcs() if n.role=='merchant')
                if dist(player.position,npc.position)>24:
                    player.move_to(*npc.position);return
                self.visits['merchant_callbacks']+=1
                if player.potion_count()<5 and player.gold>=15:
                    g.commands.submit(BuyItem('health_potion',g.economy.sequence));return
                # Naturally useful empty slots only; level-one fixed Merchant stock.
                eq=player.equipment()
                for offer in world.merchant_offers():
                    slot={'iron_helmet':'helmet','copper_ring':'ring_1'}.get(offer.id)
                    if slot and not eq.get(slot) and player.gold>=offer.price:
                        g.commands.submit(BuyItem(offer.id,g.economy.sequence));return
                junk=[i.id for i in player.inventory() if not i.set_id and not i.legendary_power and not i.protected]
                # Sell half, retain the other half for salvage; explicit public bulk actions.
                if len(junk)>1:
                    quote=player.preview_sell(tuple(junk[:len(junk)//2]))
                    for row in quote.rows:self.visits['sold_base:'+row.item.base_id]+=1
                    player.sell_batch(quote);return
                self.phase='forge'
            if self.phase=='forge':
                npc=next(n for n in world.town_npcs() if n.role=='blacksmith')
                if dist(player.position,npc.position)>24:
                    player.move_to(*npc.position);return
                self.visits['forge_callbacks']+=1
                junk=tuple(i.id for i in player.inventory() if not i.set_id and not i.legendary_power and not i.protected)
                if junk:
                    quote=player.preview_salvage(junk)
                    for row in quote.rows:self.visits['salvaged_base:'+row.item.base_id]+=1
                    player.salvage_batch(quote);return
                if self.enhance:
                    for item in player.equipment().values():
                        if item and item.enhancement_level<3:
                            cost=player.enhancement_cost(item)
                            if player.gold>=cost.gold+75 and all(player.materials()[k]>=v for k,v in cost.materials):
                                g.commands.submit(EnhanceItem(item.id,g.economy.sequence));return
                self.phase='stash'
            if self.phase=='stash':
                if player.inventory() and len(player.stash())<player.stash_capacity:
                    npc=next(n for n in world.town_npcs() if n.role=='stash')
                    if dist(player.position,npc.position)>24:player.move_to(*npc.position);return
                    item=player.inventory()[0]
                    if not item.protected:player.set_protected(item.id,True);return
                    player.deposit(item.id);return
                self.phase='enter'
            if player.level==40:
                if self.cap_run is None:self.cap_run=world.completed_runs
                self.postcap=world.completed_runs-self.cap_run
            entrance=world.entrance()
            if not world.can_interact(entrance):approach(entrance);return
            # Every tier is visited: one-step advance only after a completion.
            tier=min(max(world.available_dungeon_tiers()),len(self.completed_tiers)+1)
            if player.level==40 and self.postcap>=2 and world.available_challenges():
                remaining = tuple(trial for chapter in world.journey.chapters for trial in chapter.remaining_trials)
                world.enter_challenge(remaining[0] if self.journey and remaining else 1)
            else:
                self.entered_tier=tier
                world.enter_dungeon(tier=tier)
            return
        resource=player.resource
        self.resource_min=resource if self.resource_min is None else min(resource,self.resource_min)
        self.resource_max=resource if self.resource_max is None else max(resource,self.resource_max)
        self.resource_samples['callbacks']+=1
        self.resource_samples['empty']+=int(resource<1e-9)
        if player.hp_percent<45:
            for potion in player.consumables():
                if potion.ready:player.use_consumable();return
        if upgrade():return
        enemy=world.nearest_enemy()
        if enemy and not world.path_to(*enemy.position):
            for door in world.doors():
                if door.state=='closed' and world.path_to(*door.position):approach(door);return
            player.explore();return
        if enemy:
            self.last_enemy=enemy.position
            if self.arm=='mechanic':
                if self.cls=='summoner':
                    if len(player.minions())<2 and player.skill_ready('summon_guard'):
                        player.cast('summon_guard');return
                    if player.minions():player.focus_minions(enemy)
                for s in reversed(player.equipped_skills()):
                    d=s.effective_definition or s.definition
                    if not player.skill_ready(s.id):continue
                    if s.id.startswith('summon_'):
                        count=sum(m.source_skill==s.id for m in player.minions())
                        if len(player.minions())>=3 or count>=(2 if s.id=='summon_guard' else 1):continue
                    if s.id in ('finisher','venom_throw') and player.combo_points<3:continue
                    if s.id in ('flurry','spirit_burst') and player.flow<3:continue
                    if s.id=='patient_mark' and player.mark is not None:continue
                    if s.id=='prepared_dart' and (player.mark is None or player.mark.target_id != enemy.id):continue
                    if s.id=='counter' and not player.flow:continue
                    if s.id in ('measured_step','reposition'):continue
                    if d.targeting in ('around_player','self') and dist(player.position,enemy.position)>max(d.area_of_effect,40):continue
                    if s.id in ('charge','pressing_advance') and not all(world.is_walkable(player.position[0]+(enemy.position[0]-player.position[0])*j/8,player.position[1]+(enemy.position[1]-player.position[1])*j/8) for j in range(1,9)):continue
                    if dist(player.position,enemy.position)>d.range and d.targeting in ('single','direction','position','ground'):continue
                    if d.targeting in ('single','direction'):player.cast(s.id,target=enemy)
                    elif d.targeting in ('position','ground'):player.cast(s.id,position=enemy.position)
                    else:player.cast(s.id)
                    return
            player.attack(enemy);return
        if self.last_enemy is not None:
            if dist(player.position,self.last_enemy)>12 and world.path_to(*self.last_enemy):
                player.move_to(*self.last_enemy);return
            self.last_enemy=None
        drops=(*world.items(),*world.gold_drops(),*world.material_drops())
        reachable=[i for i in drops if world.path_to(*i.position) and (i.item_type in ('gold','material') or len(player.inventory())<player.inventory_capacity)]
        if reachable:
            item=min(reachable,key=lambda i:dist(player.position,i.position))
            if dist(player.position,item.position)<=player.pickup_range and world.is_visible(*item.position):player.pickup(item)
            else:player.move_to(*item.position)
            return
        objective=world.objective()
        for obj in (world.seals() if objective and objective.type=='seal_breaker' else ()):
            if obj.state=='unused':approach(obj);return
        for obj in (*world.chests(),*world.shrines()):
            if obj.state=='unused':approach(obj);return
        doors=[d for d in world.doors() if d.state=='closed' and world.path_to(*d.position)]
        if doors:
            approach(min(doors,key=lambda d:len(world.path_to(*d.position))));return
        if world.exit_available():approach(world.exit());return
        player.explore()


def snapshot(g,metrics,tick):
    eq=[dict(slot=str(s),id=i.id,base=i.base_id,level=i.item_level,rarity=i.rarity.value,
             enhancement=i.enhancement_level,power=i.legendary_power_id,set=i.set_id,piece=i.set_piece_id) for s,i in g.items.equipment.items()]
    return dict(level=g.progression.level,xp=g.progression.xp,ticks=tick,seconds=tick/60,
        runs=g.world.completed_runs,entered=g.world.run,tier=g.world.layout.tier if g.world.layout else None,
        metrics=dict(metrics),gold=g.economy.wallet.gold,materials=dict(g.crafting.balances),
        potions=player.potion_count(),equipment=eq,skill_points=dict(earned=2*g.progression.level,
        spent=g.skills.investment_cost(g.skills.ranks),unspent=g.skills.skill_points),ranks=dict(g.skills.ranks),slots=list(g.skills.slots),gem_board=g.skills.board.to_dict(),
        attributes=list(g.attributes.allocations),attribute_unspent=player.attribute_points,
        talents=list(g.talents.allocations),talent_unspent=player.talent_points,
        stats=asdict(player.stats),resource=player.resource,paragon=asdict(g.paragon.view()),
        eligible_trials=list(world.available_challenges()),normal_completed=sorted(g.world.normal_completed),
        completed_trials=sorted(g.world.challenges_completed), journey_complete=world.journey.completed)


def campaign(task):
    cls,arm,seed,enhance,max_ticks,*options=task
    journey = bool(options and options[0])
    retained = Path(options[1]) if len(options) > 1 else None
    started=perf_counter();metrics=Counter();checkpoints=[];town_checkpoints=[];runs=[];drops=[];rejections=[];actions=defaultdict(Counter)
    with TemporaryDirectory(prefix='scriptfall-natural-progression-') as directory:
        app=Application.open(Path(directory)/'fresh.db',new=True,class_id=cls,seed=seed,
                             character_id=f'00000000-0000-0000-0000-{seed:012d}',log=lambda _:None)
        g = app.simulation
        g.script_controls_combat = True
        scriptfall.bind(g)
        if arm == 'gems':
            from tools.gem_campaigns import GemPolicy
            policy = GemPolicy(cls, arm, enhance, journey)
        else:
            policy = Policy(cls, arm, enhance, journey)
        assert player.level==1 and not world.completed_runs and not player.auto_loot_enabled
        from tools import natural_progression as host
        host.ACTIVE_GAME=g;host.ACTIVE_POLICY=policy
        source=Path(directory)/'policy.py'
        source.write_text('from tools.natural_progression import ACTIVE_POLICY, ACTIVE_GAME\ndef update():\n    ACTIVE_POLICY.update(ACTIVE_GAME)\n')
        runtime=ScriptRuntime(source,g.logs.append)
        initial=snapshot(g,metrics,0);initial['checkpoint']=1;checkpoints.append(initial);seen={1};last=0;run_start=None;error=None;last_progress=0;stop_reason=None
        try:
            for tick in range(max_ticks):
                if tick%6==0:
                    runtime.update()
                    if runtime.last_error:error=runtime.last_error;break

                # Actual lifecycle observes run boundaries and autosaves legal ownership changes.
                app.tick()
                if tick and tick%30000==0:
                    print('progress',cls,arm,tick,player.level,g.world.run,world.completed_runs,list(g.logs)[-3:],flush=True)
                for e in g.events.views():
                    if e.id<=last:continue
                    last=e.id
                    if e.type in ('xp_gained','dungeon_completed','item_picked_up','gold_gained','materials_gained'):last_progress=tick
                    if 'rejected' in e.type:rejections.append(dict(tick=tick,type=e.type,data=dict(e.data),logs=list(g.logs)[-5:]))
                    if e.type in ('skill_cast','combo_point_gained','combo_finisher','flow_changed','counter_triggered','mark_applied','mark_consumed','minion_summoned','minion_order','trap_triggered','poison_applied','burn_applied'):
                        metrics[e.type]+=1
                    if e.type == 'skill_cast':
                        metrics['cast:' + e.data['skill_id']] += 1
                        metrics['cast_hits:' + e.data['skill_id']] += len(e.data['hits'])
                    if e.type=='enemy_damaged':metrics['damage_dealt']+=e.data['amount']
                    if e.type=='player_damaged':metrics['damage_received']+=e.data['amount']
                    if e.type in ('player_died','consumable_used','item_equipped','item_bought','item_sold','item_salvaged','item_enhanced') or 'rejected' in e.type:metrics[e.type]+=1
                    if e.type=='item_batch_completed':
                        receipt=e.data['receipt'];metrics['bulk_'+receipt.action]+=len(receipt.ids)
                        metrics['gold_gained:bulk_sale']+=receipt.gold
                        for k,v in receipt.materials:metrics['materials_gained:salvage:'+k]+=v
                    if e.type in ('xp_gained','paragon_xp_gained'):metrics[e.type]+=e.data['amount']
                    if e.type in ('gold_gained','gold_spent'):metrics[e.type+':'+e.data['source']]+=e.data['amount']
                    if e.type in ('materials_gained','item_enhanced'):
                        for k,v in e.data.get('materials',{}).items():metrics[e.type+':'+k]+=v
                    item=e.data.get('item')
                    if item and hasattr(item,'base_id'):
                        actions[e.type][item.base_id]+=1
                        if e.type=='item_dropped':drops.append(dict(run=g.world.run,tick=tick,level=g.progression.level,
                            base=item.base_id,id=item.id,rarity=item.rarity.value,power=item.legendary_power.id if item.legendary_power else None,set=item.set_id,piece=item.set_piece_id,item_level=item.item_level))
                    if e.type=='dungeon_entered':
                        town_checkpoints.append(snapshot(g,metrics,tick+1))
                        run_start=(tick,dict(metrics),g.progression.level,g.world.layout.seed,g.world.layout.tier,g.world.layout.challenge,list(g.world.mutator_ids))
                    if e.type in ('dungeon_completed','run_failed') and run_start:
                        t,m,l,s,ti,ch,mu=run_start
                        runs.append(dict(run=g.world.run,seed=s,tier=ti,challenge=ch,mutators=mu,outcome=e.type,
                            seconds=(tick-t)/60,start_level=l,end_level=g.progression.level,
                            metrics={k:v-m.get(k,0) for k,v in metrics.items()}));run_start=None
                for checkpoint in CHECKPOINTS:
                    if g.progression.level>=checkpoint and checkpoint not in seen:
                        capture=snapshot(g,metrics,tick+1);capture['checkpoint']=checkpoint
                        checkpoints.append(capture);seen.add(checkpoint)
                if world.in_town() and (world.journey.completed if journey else player.level==40 and policy.postcap>=4):break
                if tick-last_progress>=18000:stop_reason='300 simulation seconds without reward/completion progress';break
                if g.world.run>=150 or metrics['player_died']>=12:
                    stop_reason='entry/death budget exhausted';break
            else:
                stop_reason='tick budget exhausted'
        finally:
            runtime.stop()
        final=snapshot(g,metrics,tick+1)
        final['position']=player.position
        final['policy_context']=dict(last_enemy=policy.last_enemy,phase=policy.phase,completed_tiers=sorted(policy.completed_tiers))
        final['drops_context']=[dict(id=i.id,position=i.position,path_length=len(world.path_to(*i.position)),visible=world.is_visible(*i.position)) for i in (*world.items(),*world.gold_drops(),*world.material_drops())]
        final['objects_context']=[asdict(o) for o in (*world.chests(),*world.shrines())]
        final['visible_enemy']=asdict(world.nearest_enemy()) if world.nearest_enemy() else None
        final['doors']=[asdict(d) for d in world.doors()]
        if run_start:
            t,m,l,s,ti,ch,mu=run_start
            runs.append(dict(run=g.world.run,seed=s,tier=ti,challenge=ch,mutators=mu,outcome='bounded_stop',seconds=(tick-t)/60,start_level=l,end_level=g.progression.level,metrics={k:v-m.get(k,0) for k,v in metrics.items()}))
        previews=[]
        for preset in player.build_presets():
            view=player.preview_build_preset(preset.id)
            previews.append(dict(name=preset.name,valid=view.valid,reason=view.reason,equipment_captured=view.equipment_captured))
        from tools.failure_context import failure_context
        diagnostic = failure_context(g, runtime) if error else None
        state=app.capture()
        save_succeeded=app.save()
        close_succeeded=app.close()
        reopened=Application.open(Path(directory)/'fresh.db',log=lambda _:None)
        persisted=reopened.state
        journey_roundtrip = reopened.simulation.snapshot().journey == g.snapshot().journey
        roundtrip=save_succeeded and close_succeeded and all(getattr(state,k)==getattr(persisted,k) for k in ('level','experience','gold','materials','skill_ranks','attribute_allocations','talent_allocations','equipment','inventory','stash','paragon_level','paragon_xp','gem_board','skill_slots','build_presets'))
        reopened.close()
        gem_coverage = None
        if arm == 'gems':
            from scriptfall.game.skills import EXPANSION_ACTIVES
            skill_id = EXPANSION_ACTIVES[cls]
            gem_coverage = dict(skill_id=skill_id, casts=metrics['cast:' + skill_id],
                direct_hits=metrics['cast_hits:' + skill_id],
                linked_supports=list(state.gem_board.links(skill_id)),
                socketed=skill_id in state.gem_board.placed_skills)
        save_export = None
        if retained is not None:
            retained.mkdir(parents=True, exist_ok=False)
            target = retained / 'scriptfall.db'
            with closing(sqlite3.connect(Path(directory) / 'fresh.db')) as original:
                with closing(sqlite3.connect(target)) as copy:
                    original.backup(copy)
            shutil.copyfile(Path('scripts/examples/08_full_bot.py'), retained / 'player.py')
            save_export = dict(path=str(target), sha256=sha256(target.read_bytes()).hexdigest(),
                character_id=state.character_id, class_id=cls, seed=seed,
                level=state.level, policy=arm, roundtrip=roundtrip,
                canonical_script='scripts/examples/08_full_bot.py')
            (retained / 'origin.json').write_text(json.dumps(save_export, indent=2) + '\n')
        return dict(gem_coverage=gem_coverage, save_succeeded=save_succeeded, close_succeeded=close_succeeded, save_export=save_export,class_id=cls,policy=arm,enhancement=enhance,seed=seed,max_ticks=max_ticks,
            goal='journey' if journey else 'progression', journey_roundtrip=journey_roundtrip,
            wall_seconds=perf_counter()-started,error=error,failure_context=diagnostic,stop_reason=stop_reason,runtime_executions=runtime.executions,roundtrip=roundtrip,
            checkpoints=checkpoints,town_checkpoints=town_checkpoints,final=final,runs=runs,drops=drops,
            rejections=rejections,recent_logs=list(g.logs)[-20:],base_actions={k:dict(v) for k,v in actions.items()},visits=dict(policy.visits),resource_behavior=dict(samples=dict(policy.resource_samples),minimum=policy.resource_min,maximum=policy.resource_max),presets=previews)


def validate_receipt(result):
    """Reconcile event-ledger counters against authoritative state and point budgets."""
    from scriptfall.game.talents import NODES, GRANT_LEVELS
    for state in (*result['checkpoints'], *result['town_checkpoints'], result['final']):
        metrics = state['metrics']
        assert state['gold'] == (metrics.get('gold_gained:loot', 0)
            + metrics.get('gold_gained:bulk_sale', 0)
            - metrics.get('gold_spent:merchant', 0) - metrics.get('gold_spent:blacksmith', 0))
        for material in ('scrap', 'arcane_dust', 'legendary_essence'):
            assert state['materials'][material] == (metrics.get('materials_gained:' + material, 0)
                + metrics.get('materials_gained:salvage:' + material, 0)
                - metrics.get('item_enhanced:' + material, 0))
        points = state['skill_points']
        assert points['earned'] == points['spent'] + points['unspent'] == 2 * state['level']
        assert sum(n for _, n in state['attributes']) + state['attribute_unspent'] == state['level'] - 1
        assert sum(NODES[id].cost * n for id, n in state['talents']) + state['talent_unspent'] == sum(state['level'] >= level for level in GRANT_LEVELS)
    for action, prefix in (('sell', 'sold_base:'), ('salvage', 'salvaged_base:')):
        assert result['final']['metrics'].get('bulk_' + action, 0) == sum(value for key, value in result['visits'].items() if key.startswith(prefix))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--workers',type=int,default=3);p.add_argument('--max-ticks',type=int,default=600000)
    p.add_argument('--classes',nargs='+',choices=tuple(CLASSES),default=list(CLASSES));p.add_argument('--arms',nargs='+',choices=('general','mechanic','gems'),default=['general','mechanic'])
    p.add_argument('--require-endgame',action='store_true');p.add_argument('--seed',type=int);p.add_argument('--enhance',action='store_true')
    p.add_argument('--retain-saves',action='store_true',help='Keep earned SQLite characters and a canonical script under output/saves')
    p.add_argument('--journey',action='store_true',help='Require the complete earned journey, including Trials 1–15')
    a=p.parse_args()
    if a.workers < 1 or a.max_ticks < 1:
        p.error('--workers and --max-ticks must be positive')
    started=perf_counter()
    a.output.mkdir(parents=True,exist_ok=False)
    tasks=[(c,arm,SEEDS[c] if a.seed is None else a.seed,a.enhance,a.max_ticks,a.journey)
        + ((str(a.output / 'saves' / f'{c}-{arm}'),) if a.retain_saves else ())
        for c in a.classes for arm in a.arms]
    results=[]
    production=sha256()
    for path in sorted(Path('src/scriptfall').rglob('*.py')):
        production.update(str(path).encode());production.update(path.read_bytes())
    from tools.source_identity import source_identity, environment_identity
    initial_source = source_identity(Path.cwd())
    manifest=dict(source_identity=initial_source, environment=environment_identity(Path.cwd()), command=sys.argv,tool_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),production_sha256=production.hexdigest(),seeds=SEEDS,additional_seeds=ADDITIONAL_SEEDS)
    (a.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for result in pool.map(campaign,tasks):
            results.append(result)
            target=a.output/f"{result['class_id']}-{result['policy']}.json"
            target.write_text(json.dumps(result,indent=2,default=str)+'\n')
            validate_receipt(result)
            print(result['class_id'],result['policy'],result['final']['level'],len(result['runs']),result['error'],round(result['wall_seconds'],2),flush=True)

    final_source = source_identity(Path.cwd())
    summary=dict(source_unchanged=initial_source == final_source, source_identity=final_source, wall_seconds=perf_counter()-started,worker_seconds=sum(r['wall_seconds'] for r in results),campaigns=len(results),errors=sum(bool(r['error']) for r in results),level40=sum(r['final']['level']==40 for r in results),roundtrips=sum(r['roundtrip'] for r in results),
        journeys_complete=sum(r['final']['journey_complete'] for r in results),
        expansion_skills_cast=sum(bool(r.get('gem_coverage', {}).get('casts')) for r in results if r.get('gem_coverage')),
        journey_roundtrips=sum(r['journey_roundtrip'] for r in results))
    (a.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print({key: value for key, value in summary.items() if key != 'source_identity'},flush=True)
    if (initial_source != final_source or any(r['error'] or not r['roundtrip'] for r in results)
            or ((a.journey or a.require_endgame) and any(r.get('gem_coverage') is not None and not r['gem_coverage']['casts'] for r in results))
            or (a.journey and any(not r['final']['journey_complete'] or not r['journey_roundtrip'] or r['stop_reason'] for r in results))
            or (a.require_endgame and any(r['final']['level']!=40 or r['stop_reason'] for r in results))):
        raise SystemExit('See retained campaign failures')

if __name__=='__main__':main()
