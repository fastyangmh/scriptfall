"""Bounded C2 isolated Boss duels; public-runtime decisions, scalar telemetry.

Initialization is not natural progression or a complete Trial clear. Telemetry
may inspect authoritative state, but it is never supplied to the controller.
"""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import scriptfall
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime
from tools.density_scenarios import initialize
from tools.balance_report import benchmark_state
from scriptfall.persistence.mappers import restore

CLASSES = ('warrior', 'ranger', 'mage', 'rogue', 'martial_artist')
THEMES = ('ashen_catacombs', 'infernal_crypt')

def track_enemy_damage(game, observe):
    """Forward the authoritative signature; observer sees player damage only."""
    damage_call = game.enemy_damage
    def measured(enemy, damage_type, multiplier=1, target=None, *, direct=True):
        event = damage_call(enemy, damage_type, multiplier, target, direct=direct)
        if event.target_id == game.player.id:
            observe(enemy, multiplier, event)
        return event
    return measured


CONTROLLER = '''
from math import dist
from scriptfall import player, world
RESPOND = __RESPOND__
DELAY = __DELAY__
_warning = None
_seen = 0
_calls = 0


def update():
    global _warning, _seen, _calls
    _calls += 1
    enemies = world.enemies()
    boss = next((e for e in enemies if e.is_boss), None)
    if boss is None:
        player.stop()
        return
    if RESPOND:
        hazards = world.hazards()
        danger = next((h for h in hazards if dist(player.position, h.position) <= h.radius + 4), None)
        key = danger.position if danger else None
        if key != _warning:
            _warning, _seen = key, _calls
        if danger and (_calls - _seen) * .1 >= DELAY:
            # Only discovered, walkable cells and public paths; no hidden aim.
            x, y = player.position
            candidates = []
            for dx, dy in ((-48,0),(48,0),(0,-48),(0,48),(-48,-48),(-48,48),(48,-48),(48,48)):
                p = x+dx, y+dy
                if not world.is_walkable(*p):
                    continue
                path = world.path_to(*p)
                if path and all(dist(path[-1], h.position) > h.radius + 8 for h in hazards):
                    candidates.append((sum(dist(a,b) for a,b in zip((player.position,)+path,path)), path[-1]))
            if candidates:
                player.move_to(*min(candidates)[1])
                return
        if hazards and danger is None:
            # Hold the safe position until resolution instead of pursuing back
            # into the committed circle while its warning is still active.
            player.stop()
            return
        # Defend against observable nearby threats; no future summon timer.
        for skill in ('bulwark', 'counter'):
            if skill in player.skill_slots() and any(dist(player.position,e.position) <= e.reach + 8 for e in enemies):
                if player.skill_ready(skill):
                    player.cast(skill)
                    return
        # Focus a nearby add when it is already attacking; otherwise source.
        adds = [e for e in enemies if not e.is_boss and dist(player.position,e.position) <= 28]
        if adds:
            player.attack(min(adds,key=lambda e:(e.hp,e.id)))
            return
    player.attack(boss)
'''


def duel(class_id, theme, *, tier=10, seed=123, policy='attack', delay=.3,
         build=None, trial=0, max_ticks=18000):
    if build:
        game = initialize(build, trial)
    elif trial:
        state = benchmark_state(class_id)
        history = tuple(replace(state.runs[0], id=f'00000000-0000-4000-8000-{n+200:012d}',
                               number=n+1, challenge=n) for n in range(1,trial))
        game = restore(replace(state,level=40,equipment=(),runs=state.runs+history,
                               entered_runs=trial,completed_runs=trial))
    else:
        game = Simulation(class_id, seed, start='town', progression=Progression(40))
    scriptfall.bind(game)
    if trial:
        scriptfall.world.enter_challenge(trial, theme=theme, seed=seed)
    else:
        scriptfall.world.enter_dungeon(tier=tier, theme=theme, seed=seed)
    game.tick()
    boss = next(e for e in game.enemies if e.is_boss)
    # Historical construction: remove initial others, keep AI/subsequent adds.
    initial_population = len(game.enemies)
    game.enemies[:] = [boss]
    game.prune_enemy_bookkeeping()
    terrain = game.world.terrain
    candidates = [(boss.x+dx, boss.y+dy) for dx,dy in ((-12,0),(12,0),(0,-12),(0,12))]
    game.player.x, game.player.y = next(p for p in candidates if terrain.can_stand(*p, game.world.closed_doors))
    game.player.hp = game.player.max_hp
    game.player.stats.resource = game.player.stats.derived.max_resource
    game.world.discover((game.player.x, game.player.y))
    game.observe()
    fixture = dict(class_id=class_id, initialized_level=game.progression.level, build=build,
        slots=list(game.skills.slots), ranks=dict(game.skills.ranks), stats=asdict(game.player.stats.derived),
        equipment=[dict(slot=str(slot), **asdict(item)) for slot,item in game.items.equipment.items()],
        theme=theme, tier=7 if trial else tier, trial=trial, seed=seed,
        boss_level=boss.level, boss_hp=boss.hp, boss_attack_power=boss.damage,
        initial_population=initial_population, removed_initial_others=initial_population-1,
        start_distance=game.player.distance(boss), policy=policy,
        reaction_delay_seconds=delay if policy=='respond' else None,
        potion_policy='none', scenario='isolated Boss duel')
    damage = received = spent = 0
    sources = dict(boss_ordinary=0., boss_blast=0., summons=0.)
    counts = dict(blasts_attempted=0, blasts_resolved=0, blasts_canceled=0,
                  blasts_spatially_missed=0, blast_hits=0, summon_waves=0,
                  summons_spawned=0, potion_uses=0)
    last_id = game.events.views()[-1].id
    start = game.ticks
    terminal_hp = game.player.hp
    peak_hazards = 0
    # A scalar marker, not retained enemies/runs, distinguishes resolution from
    # source death. Wrapping the authoritative damage call is telemetry only.
    def measured_damage(enemy, multiplier, event):
        category = 'boss_blast' if enemy.is_boss and multiplier == 2 else 'boss_ordinary' if enemy.is_boss else 'summons'
        sources[category] += event.amount
        if category == 'boss_blast':
            counts['blast_hits'] += 1
        return event
    game.enemy_damage = track_enemy_damage(game, measured_damage)
    with TemporaryDirectory(prefix='scriptfall-c2-duel-') as directory:
        path = Path(directory)/'controller.py'
        path.write_text(CONTROLLER.replace('__RESPOND__',str(policy=='respond')).replace('__DELAY__',str(delay)))
        runtime = ScriptRuntime(path, game.logs.append)
        for tick in range(max_ticks):
            brain = game.ai.brains.get(boss.id)
            pending = brain.blast_position if brain else None
            blast_due = bool(pending is not None and brain.blast_remaining <= 1/60 + 1e-9)
            old_hits = counts['blast_hits']
            before = game.player.stats.resource
            if tick % 6 == 0:
                runtime.update()
            game.tick()
            spent += max(0,before-game.player.stats.resource)
            peak_hazards = max(peak_hazards,len(game.ai.hazards(game)))
            # References are used during this owned duel only, never archived.
            if blast_due and (brain.blast_position is None or counts['blast_hits'] > old_hits):
                counts['blasts_resolved'] += 1
                if old_hits == counts['blast_hits']:
                    counts['blasts_spatially_missed'] += 1
            elif pending is not None and boss.hp <= 0:
                counts['blasts_canceled'] += 1
            for event in game.events.views():
                if event.id <= last_id:
                    continue
                last_id = event.id
                if event.type == 'enemy_damaged': damage += event.data['amount']
                if event.type == 'player_damaged': received += event.data['amount']
                if event.type == 'player_died': terminal_hp = 0
                if event.type == 'consumable_used': counts['potion_uses'] += 1
                if event.type == 'boss_ability':
                    if event.data['ability'] == 'ground_blast': counts['blasts_attempted'] += 1
                    if event.data['ability'] == 'summon': counts['summon_waves'] += 1
            if brain:
                counts['summons_spawned'] = max(counts['summons_spawned'],brain.summons)
            if game.world.failed_run_number or boss.hp <= 0 or runtime.last_error:
                break
    dead = game.events.count('player_died')
    return dict(**fixture, completed=boss.hp<=0 and not dead, deaths=dead,
        outcome='runtime_failure' if runtime.last_error else 'death' if dead else 'boss_defeated' if boss.hp<=0 else 'tick_limit',
        simulation_seconds=(game.ticks-start)/60, damage_dealt=damage, damage_received=received,
        remaining_health=terminal_hp if dead else game.player.hp,
        remaining_resource=game.player.stats.resource, observed_net_resource_decreases=spent,
        damage_sources=sources, special=counts, peak_visible_hazards=peak_hazards,
        script_error=runtime.last_error, runtime_deadline_seconds=.1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--complete',action='store_true',help='Twelve complete encounters using maintained density fixtures/policies')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output already exists; retain initial receipts and choose a new path')
    if args.complete:
        complete_matrix(args.output)
        return
    tasks = [dict(class_id=c,theme=t,trial=trial) for trial in (0,15) for t in THEMES for c in CLASSES]
    # Two legal representative builds, both themes, identical fixture and seed.
    tasks += [dict(class_id=c,theme=t,build=b,trial=15,policy=p,delay=d)
        for c,b in (('warrior','warrior_defensive'),('martial_artist','martial_counter'))
        for t in THEMES for p,d in (('attack',.3),('respond',.3),('respond',.6))]
    # Bare starter robustness isolates spatial response without gear domination.
    tasks += [dict(class_id='warrior',theme=t,policy='respond',delay=d)
              for t in THEMES for d in (.3,.6)]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    results=[]
    for task in tasks:
        row=duel(**task);results.append(row)
        args.output.write_text(json.dumps(results,indent=2,default=str)+'\n')
        print(row['class_id'],row['theme'],row['build'],row['policy'],row['reaction_delay_seconds'],row['outcome'],round(row['damage_received'],2),row['special'],flush=True)
    assert not any(r['script_error'] or r['outcome']=='tick_limit' for r in results), 'Inspect retained outcomes'


def complete_matrix(output):
    """Reuse the maintained complete-encounter runner; add host-only telemetry."""
    from tools import density_scenarios as density
    original = density.initialize
    telemetry = {}

    def measured_initialize(*args, **kwargs):
        game = original(*args, **kwargs)
        telemetry.clear()
        telemetry.update(damage_sources=dict(boss_ordinary=0.,boss_blast=0.,summons=0.,initial_others=0.),
            blasts_attempted=0,blasts_resolved=0,blasts_canceled=0,blast_hits=0,
            blasts_spatially_missed=0,summon_waves=0,summons_spawned=0,
            health_at_boss_defeat=None,resource_at_boss_defeat=None,
            health_before_town=None,resource_before_town=None)
        initial_ids = set()
        initialized = False
        tick_call, emit_call = game.tick, game.emit

        def damage(enemy, multiplier, event):
            kind = 'boss_blast' if enemy.is_boss and multiplier==2 else 'boss_ordinary' if enemy.is_boss else 'initial_others' if enemy.id in initial_ids else 'summons'
            telemetry['damage_sources'][kind] += event.amount
            if kind=='boss_blast': telemetry['blast_hits'] += 1
            return event

        def emit(kind,*args,**kwargs):
            if kind=='boss_killed':
                telemetry['health_at_boss_defeat']=game.player.hp
                telemetry['resource_at_boss_defeat']=game.player.stats.resource
            if kind in ('dungeon_completed','player_died'):
                telemetry['health_before_town']=game.player.hp
                telemetry['resource_before_town']=game.player.stats.resource
            if kind=='boss_ability':
                if kwargs['ability']=='ground_blast': telemetry['blasts_attempted'] += 1
                if kwargs['ability']=='summon': telemetry['summon_waves'] += 1
            return emit_call(kind,*args,**kwargs)

        def tick(*args,**kwargs):
            nonlocal initialized
            # Only IDs/position/time are held across this tick. No old roster.
            pending = [(e.id,b.blast_remaining) for e in game.enemies
                if e.id in game.ai.brains for b in (game.ai.brains[e.id],)
                if b.blast_position is not None]
            old_hits = telemetry['blast_hits']
            tick_call(*args,**kwargs)
            if game.world.layout and not initialized:
                initial_ids.update(e.id for e in game.enemies)
                initialized = True
            living = {e.id for e in game.enemies if e.hp>0}
            for enemy_id,remaining in pending:
                brain = game.ai.brains.get(enemy_id)
                if remaining<=1/60+1e-9 and (telemetry['blast_hits']>old_hits or enemy_id in living and brain and brain.blast_position is None):
                    telemetry['blasts_resolved'] += 1
                    if telemetry['blast_hits']==old_hits: telemetry['blasts_spatially_missed'] += 1
                elif enemy_id not in living:
                    telemetry['blasts_canceled'] += 1
            telemetry['summons_spawned'] = max(telemetry['summons_spawned'],sum(b.summons for b in game.ai.brains.values()))
            initial_ids.intersection_update(e.id for e in game.enemies)
        game.enemy_damage,game.tick,game.emit = track_enemy_damage(game, damage),tick,emit
        return game

    tasks = [('warrior_defensive',t,123,3,0,None,20) for t in THEMES]
    tasks += [('martial_counter',t,123,3,0,None,20) for t in THEMES]
    tasks += [('warrior_defensive',t,s,10,0) for t in THEMES for s in (7,123)]
    tasks += [('martial_counter',t,s,7,15) for t in THEMES for s in (7,123)]
    results=[]
    output.parent.mkdir(parents=True,exist_ok=True)
    density.initialize=measured_initialize
    try:
        for task in tasks:
            row=density.scenario(*task)
            row['boss_telemetry']=json.loads(json.dumps(telemetry))
            row['outcome']='runtime_failure' if row['script_error'] else 'death' if row['deaths'] else 'completed' if row['completed'] else 'tick_limit'
            # Any status damage outside enemy_damage remains explicit residual.
            row['unattributed_received']=row['damage_received']-sum(telemetry['damage_sources'].values())
            results.append(row)
            output.write_text(json.dumps(results,indent=2)+'\n')
            print(task,row['outcome'],round(row['damage_received'],2),row['boss_telemetry'],flush=True)
    finally:
        density.initialize=original
    assert all(r['completed'] and not r['script_error'] for r in results), 'Inspect retained complete-encounter outcomes'


if __name__ == '__main__':
    main()
