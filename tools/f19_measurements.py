"""Initialized legal F19 three-build matrix, budgets, exact replay and timings."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from tools.f16_measurements import fixture
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import CastSkill, LearnSkill, UpgradeSkill, EquipSkill, Attack, Stop
from scriptfall.game.combat.targeting import CastRejected
from scriptfall.game.skills import SKILLS, F19_SKILLS
from scriptfall.game.stats import StatModifier
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation, STEP
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.monsters.ai import Brain
from scriptfall.scripting.api import PlayerAPI

BUILDS = {
 'warrior': (('slash','cleave','heavy_strike','bulwark'),('cleave','bulwark','pressing_advance','heavy_strike'),('cleave','bulwark','pressing_advance','tempered_rhythm')),
 'ranger': (('basic_shot','binding_arrow','aimed_shot','reposition'),('binding_arrow','aimed_shot','spacing_shot','reposition'),('binding_arrow','spacing_shot','reposition','ranging_discipline')),
 'mage': (('fireball','flame_wave','ice_lance','arcane_pulse'),('flame_wave','thermal_exchange','ice_lance','arcane_pulse'),('flame_wave','thermal_exchange','arcane_pulse','spell_conservation')),
 'rogue': (('quick_strike','poison_blade','finisher','venom_burst'),('poison_blade','quick_strike','venom_throw','finisher'),('poison_blade','quick_strike','venom_throw','poison_extension')),
 'martial_artist': (('jab','palm_strike','flurry','counter'),('jab','palm_strike','turning_sweep','counter'),('jab','turning_sweep','counter','counter_cadence')),
 'summoner': (('summon_guard','summon_spirit','spirit_bolt','spirit_ward'),('summon_guard','summon_spirit','directed_ward','spirit_bolt'),('summon_guard','summon_spirit','directed_ward','paired_binding')),
 'knight': (('knight_strike','shield_guard','judgment','sanctuary'),('knight_strike','shield_guard','resolve_wave','sanctuary'),('shield_guard','resolve_wave','sanctuary','sanctuary_momentum')),
 'barbarian': (('fury_strike','heavy_swing','ground_slam','berserk'),('fury_strike','heavy_swing','ground_slam','fury_surge'),('fury_strike','heavy_swing','fury_surge','calm_cycle')),
 'assassin': (('assassin_cut','patient_mark','precision_strike','measured_step'),('patient_mark','prepared_dart','precision_strike','measured_step'),('patient_mark','prepared_dart','measured_step','mobile_preparation')),
}
ENCOUNTERS = {'direct':('skeleton',), 'hazard':('ossuary_brute','cinder_hexer'),
              'skirmisher':('bone_skirmisher',), 'keeper':('crypt_keeper','skeleton'), 'boss':('grave_warden',)}


def build(g, slots, rank):
    for i,id in enumerate(slots):
        if id not in g.skills.ranks:g.skills.execute(LearnSkill(id),in_town=True)
        for _ in range(rank-g.skills.ranks[id]):g.skills.execute(UpgradeSkill(id),in_town=True)
        g.skills.execute(EquipSkill(id,i),in_town=True)
    g.skills.validate_build();g.sync_effect_stats()


def budgets():
    rows=[]
    for cls,arms in BUILDS.items():
        for level,rank in ((20,5),(30,8),(40,10)):
            for arm,slots in zip('ABC',arms):
                g=Simulation(cls,19,start='town',progression=Progression(level));build(g,slots,rank)
                max_ranks={s:10 for s in g.skills.catalog}
                rows.append(dict(class_id=cls,level=level,arm=arm,rank=rank,earned=2*level,
                    spent=g.skills.investment_cost(g.skills.ranks),remaining=g.skills.skill_points,
                    full_catalog_rank10_cost=g.skills.investment_cost(max_ranks),slots=slots))
    return rows


def initialized(cls,arm,encounter):
    g,_=fixture(cls)
    build(g,BUILDS[cls][arm],3)
    g.enemies.clear();g.ai.brains.clear()
    # Ranger begins at 80 units in every arm so Binding/spacing decisions can
    # resolve before melee pursuit closes the gap; other classes begin at 32.
    cells=((12,7),(13,8)) if cls == 'ranger' else ((9,7),(10,8))
    for i,kind in enumerate(ENCOUNTERS[encounter]):
        affixes=('arcane_zone',) if encounter=='hazard' and i==1 else ('warden',) if encounter=='keeper' and i==0 else ()
        e=spawn_monster(101+i,MonsterPlacement(kind,cells[i],0,level=20,tier=3,elite_modifiers=affixes),g.world.terrain)
        e.stats.recalculate(e.stats.modifiers + (StatModifier('max_health', percent=9),))
        e.hp=e.stats.derived.max_health
        g.enemies.append(e);g.ai.brains[e.id]=Brain((e.x,e.y))
    g._enemy_id=100+len(g.enemies);g.world.objective.remaining={e.id for e in g.enemies}
    g.world.objective.required=len(g.enemies)
    if encounter=='boss':g.world.objective.boss_id=101
    return g


def run(cls,arm,encounter='direct',ticks=2400,inactive=False,timing=False):
    g=initialized(cls,arm,encounter)
    if timing:
        for e in g.enemies:
            e.stats.recalculate(e.stats.modifiers+(StatModifier('max_health',flat=1e9),));e.hp=e.stats.derived.max_health
    initial=dict(level=g.skills.level,equipment=[],attributes=g.attributes.allocations,
        paragon=asdict(g.paragon.view()),seed=16,enemy_health_fixture_multiplier=10,slots=list(g.skills.slots),ranks=dict(g.skills.ranks),
        spent=g.skills.investment_cost(g.skills.ranks),remaining=g.skills.skill_points)
    totals=Counter();triggers=Counter();casts=Counter();last_event=0
    old=g._record_damage
    original_factor=g.skills.mechanics.target_factor
    def target_factor(target, enemies, book, skill=None, caster=None):
        if skill is not None and skill.id=='spacing_shot' and caster.distance(target)>=skill.spacing_threshold:
            triggers['spacing_bonus']+=1
        return original_factor(target,enemies,book,skill,caster)
    g.skills.mechanics.target_factor=target_factor
    def damage(event):
        totals['received' if event.target_id==g.player.id else 'dealt' if event.target_id in {e.id for e in g.enemies} else 'minion_received']+=event.amount
        old(event)
    g._record_damage=damage
    g.skills.mechanics.measure=lambda k,v:totals.update({k:v})
    api=PlayerAPI(g.snapshot,g.commands.submit)
    elapsed=cast_elapsed=0;outcome='time_limit';duration=0
    for tick in range(ticks):
        if not inactive and tick%6==0:
            targets=g._visible_enemies()
            if targets:
                target=min(targets,key=lambda e:(g.player.distance(e),e.id))
                # Generate/prepare before spending; all decisions use factual public readiness.
                ordered=sorted((s for s in g.skills.slots if s and SKILLS[s].category=='active'),
                    key=lambda s:(0 if s in ('summon_guard','summon_spirit','bulwark','reposition','flame_wave','poison_blade','counter','sanctuary','shield_guard','measured_step','patient_mark','fury_strike','jab') else 1))
                for id in ordered:
                    if not api.skill_ready(id):continue
                    if id=='counter' and (not g.skills.mechanics.flow or g.player.stats.resource<24):continue
                    if id in ('summon_guard','summon_spirit') and any(m.source_skill==id for m in g.minions.owned):continue
                    d=g.skills.definition(id)
                    selectors={'target_id':target.id} if d.targeting in ('single','direction') else {}
                    if d.targeting=='position':selectors={'position':(g.player.x,g.player.y+(-8 if tick%120<60 else 8))}
                    if id=='prepared_dart' and g.skills.mechanics.mark is not None:selectors={'target_id':g.skills.mechanics.mark.target_id}
                    sequence=g.skills.action_sequence
                    cast_begin=perf_counter()
                    g._cast(CastSkill(id,**selectors),report_failure=False)
                    cast_elapsed+=perf_counter()-cast_begin
                    if g.skills.action_sequence>sequence:casts[id]+=1
                g.commands.submit(Attack(target.id))
        resource_before=g.player.stats.resource;spent_before=totals['resource_spent'];gain_before=totals['resource_generated']
        begin=perf_counter();g.tick();elapsed+=perf_counter()-begin;duration=(tick+1)*STEP
        totals['resource_regenerated']+=max(0,g.player.stats.resource-resource_before+totals['resource_spent']-spent_before-totals['resource_generated']+gain_before)
        for event in g.events.views():
            if event.id>last_event and event.type=='passive_triggered':triggers[event.data.get('hook','legacy')]+=1
        last_event=g.events.views()[-1].id if g.events.views() else last_event
        if g.events.count('player_died'):outcome='death';break
        if not any(e.hp>0 for e in g.enemies):outcome='completed';break
    receipt=dict(class_id=cls,arm='ABC'[arm],encounter=encounter,initial=initial,
        damage_dealt=round(totals['dealt'],6),damage_received=round(totals['received'],6),
        resource_generated=round(totals['resource_generated'],6),resource_regenerated=round(totals['resource_regenerated'],6),resource_spent=round(totals['resource_spent'],6),
        synergy_triggers=dict(triggers),casts=dict(casts),outcome=outcome,deaths=g.events.count('player_died'),
        potions=g.events.count('potion_used'),duration=round(duration,6))
    if timing:
        receipt['ms_per_step']=(elapsed+cast_elapsed)/(tick+1)*1000
        receipt['tick_ms_per_step']=elapsed/(tick+1)*1000
    g.reset_mechanics();g.minions.clear(g)
    assert not any(e.id.startswith('passive:') or e.id=='fury_surge' for e in g.player.effects)
    assert not g.minions.owned
    return receipt


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise SystemExit('Refusing to overwrite evidence')
    rows=[run(cls,arm,enc) for cls in CLASSES for arm in range(3) for enc in ENCOUNTERS]
    assert rows==[run(cls,arm,enc) for cls in CLASSES for arm in range(3) for enc in ENCOUNTERS]
    perf=[]
    for cls in CLASSES:
        for label,arm,inactive in (('inactive',0,True),('active',1,False),('synergy',2,False)):
            samples=[run(cls,arm,'boss',ticks=600,inactive=inactive,timing=True)['ms_per_step'] for _ in range(3)]
            perf.append(dict(class_id=cls,workload=label,median_ms=median(samples),samples_ms=samples))
    evidence=dict(matrix=rows,budgets=budgets(),performance=perf,exact_replay=True,
        limitation='Initialized level-20 rank-three fixtures; not natural progression or human balance acceptance.')
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(evidence,indent=2)+'\n')
    print(json.dumps(dict(cases=len(rows),outcomes=dict(Counter(r['outcome'] for r in rows)),deaths=sum(r['deaths'] for r in rows))))


if __name__=='__main__':main()
