"""Trusted measurement hooks without keyboard/GC acceptance-controller overhead.

The only scene initialization relocates the declared fixture to an existing
four-enemy room before its first combat update. This is a rendering/runtime
probe, never a Trial completion claim.
"""
import atexit
import json
import os
from pathlib import Path
import sys
from time import perf_counter, thread_time
import pygame
import scriptfall
from scriptfall.ui import app as host
from scriptfall.ui.character_workspace import CharacterWorkspace
from scriptfall.ui.game_screen import GameScreen
from scriptfall.scripting.runtime import ScriptRuntime

_frame_times=[]
_render_times=[]
_callback_times=[]
_runtime_errors=[]
_tick_times=[]
_render_cpu=[]
_callback_cpu=[]
_tick_cpu=[]
_present_times=[]
_last_flip=None
_driver=None
_script_deadline_seconds=None
_game=None
_placed=False
_visible=[]
_health=[]
_counts=[]
_original_draws=tuple((owner,owner.draw) for owner in (host,GameScreen,CharacterWorkspace))
_original_flip=pygame.display.flip
_original_update=ScriptRuntime.update
from scriptfall.game.simulation import Simulation
_original_tick=Simulation.tick


def prepare_scene(game):
    global _game,_placed
    _game=game
    if game.world.layout and not _placed:
        from collections import Counter
        counts=Counter(m.room_id for m in game.world.layout.monsters)
        rooms=[r for r in game.world.layout.rooms if r.id not in (game.world.layout.start_room,game.world.layout.boss_room)][1:]
        eligible=[r for r in rooms if not any(m.monster_id in ('crypt_mauler','ember_cantor') for m in game.world.layout.monsters if m.room_id==r.id)]
        room=next(r for r in eligible if counts[r.id]==max(counts[r.id] for r in eligible))
        game.player.x,game.player.y=game.world.terrain.center((room.x+1,room.y+2))
        game.world.discover((game.player.x,game.player.y));game.observe()
        _placed=True


def measured_draw(original, legacy):
    def draw(*args,**kwargs):
        # Modern presentation receives a detached Snapshot. The trusted fixture
        # still places the bound Simulation at the same pre-render boundary.
        game=args[1] if legacy else scriptfall._bound_simulation()
        prepare_scene(game)
        before=perf_counter();cpu=thread_time();result=original(*args,**kwargs)
        if _placed:
            _render_times.append(perf_counter()-before)
            _render_cpu.append(thread_time()-cpu)
            _visible.append(len(game.snapshot().enemies))
            _health.append(game.player.hp)
            _counts.append((len(game.enemies),len(game.snapshot().hazards),len(game.events.views()),len(game.logs)))
        return result
    return draw


def flip():
    global _last_flip,_driver
    before=perf_counter()
    result=_original_flip()
    _driver=pygame.display.get_driver()
    now=perf_counter()
    if _placed:_present_times.append(now-before)
    if _placed and _last_flip is not None:_frame_times.append(now-_last_flip)
    _last_flip=now
    return result


def update(runtime,*args,**kwargs):
    global _script_deadline_seconds
    _script_deadline_seconds=runtime.seconds
    executions=getattr(runtime,'executions',0)
    before=perf_counter();cpu=thread_time();result=_original_update(runtime,*args,**kwargs)
    # A stopped/paused update is not an executed player callback sample.
    if _placed and getattr(runtime,'executions',0)>executions:
        _callback_times.append(perf_counter()-before)
        _callback_cpu.append(thread_time()-cpu)
    if runtime.last_error and runtime.last_error not in _runtime_errors:
        _runtime_errors.append(runtime.last_error)
    return result


def tick(game,*args,**kwargs):
    before=perf_counter();cpu=thread_time();result=_original_tick(game,*args,**kwargs)
    if _placed:
        _tick_times.append(perf_counter()-before)
        _tick_cpu.append(thread_time()-cpu)
    return result


for _draw_owner,_draw_original in _original_draws:
    _draw_owner.draw=measured_draw(_draw_original,_draw_owner is host)
pygame.display.flip=flip
ScriptRuntime.update=update
Simulation.tick=tick


def restore_hooks():
    for owner,original in _original_draws:
        owner.draw=original
    pygame.display.flip=_original_flip
    ScriptRuntime.update=_original_update
    Simulation.tick=_original_tick


atexit.register(restore_hooks)


def receipt():
    def stats(values):
        values=sorted(values)
        return dict(samples=len(values),mean_ms=sum(values)/len(values)*1000,
            p95_ms=values[int(.95*(len(values)-1))]*1000,
            p99_ms=values[int(.99*(len(values)-1))]*1000,max_ms=values[-1]*1000) if values else None
    facts=dict(frozen=bool(getattr(sys,'frozen',False)),driver=_driver,
        placed=_placed,frame=stats(_frame_times),render=stats(_render_times),
        callback=stats(_callback_times),simulation=stats(_tick_times),
        cpu=dict(clock='thread_time',render=stats(_render_cpu),
                 runtime_update=stats(_callback_cpu),simulation=stats(_tick_cpu)),
        presentation_wait=stats(_present_times),
        raw_seconds=dict(frame=_frame_times,render_wall=_render_times,render_cpu=_render_cpu,
                         runtime_update_wall=_callback_times,runtime_update_cpu=_callback_cpu,
                         simulation_wall=_tick_times,simulation_cpu=_tick_cpu,presentation=_present_times),
        timing_scope='Frame intervals include pacing; runtime_update includes host preparation/commit. Wall minus thread CPU is non-CPU time, not proof of scheduler delay.',
        peak_visible=max(_visible,default=0),dense_frames=sum(n>=3 for n in _visible),
        layout_population=len(_game.world.layout.monsters) if _game and _game.world.layout else None,
        script_errors=_runtime_errors,
        minimum_hp=min(_health,default=0),maximum_hp=max(_health,default=0),
        peaks={k:max((row[i] for row in _counts),default=0) for i,k in enumerate(('enemies','hazards','events','logs'))},
        script_deadline_seconds=_script_deadline_seconds,no_clear_claim=True)
    Path(os.environ['SCRIPTFALL_DENSITY_RESULT']).write_text(json.dumps(facts,indent=2)+'\n')
atexit.register(receipt)

# Run the same public strategy at the ordinary callback budget.
exec(compile(Path(os.environ['SCRIPTFALL_DENSITY_STRATEGY']).read_text(),__file__,'exec'),globals())

_public_strategy_update=update

def update():
    from scriptfall import player,world
    if _placed and len(_frame_times)<240 and not world.in_town():
        # Legal public defensive play holds the four-threat sample long enough
        # to measure it. Ordinary AI/damage and the 0.1-second runtime remain.
        for enemy in world.enemies():
            world.distance(player.position,enemy.position)
        world.hazards()
        if player.skill_ready('bulwark'):
            player.cast('bulwark')
        player.stop()
        return
    _public_strategy_update()
