"""Native Phase 3 fixtures extend all existing encounter/editor assertions."""
from pathlib import Path
import os
exec(Path(os.environ['SCRIPTFALL_PROGRAMMING_CONTROLLER']).with_name('native_encounter_controller.py').read_text())
_density_events = events
_density_stage = 0
_density_start = 0
_density_frame_times = []
_density_render_times = []
_density_tick_times = []
_density_last_frame = None
_density_counts = []
_density_previous_stage = -1
_density_mode = "closed"
_density_by_mode = {}


def density_town(game):
    # Declared scene boundary, not a successful completion or damage bypass.
    game.enemies.clear()
    game.clear_navigation()
    game.reset_mechanics()
    game.items.ground.clear()
    game.player.effects.clear()
    game.player.x, game.player.y = game.world.town()
    game.width, game.height = 384, 256
    game.player.hp = game.player.max_hp
    game.player.stats.resource = game.player.stats.derived.max_resource
    game.observe()


def events():
    global frame, _density_stage, _density_start, _phase_start, _density_last_frame, _density_previous_stage, _density_mode
    if _phase_stage == 4 and frame == 195 and _density_stage != 5:
        frame = 194
    result = _density_events()
    if _phase_stage != 4 or frame != 195 or _density_stage == 5:
        return result
    import scriptfall
    from collections import Counter
    from scriptfall.game.simulation import Simulation
    game = next(o for o in gc.get_objects() if isinstance(o, Simulation))
    shell = next(o for o in gc.get_objects() if isinstance(o, ProgrammingWindow))
    if _density_stage != _density_previous_stage:
        sys.stderr.write(f'Phase 3 native stage {_density_stage}, frame {frame}, tick {game.ticks}\n')
        _density_previous_stage = _density_stage
    _phase_start = game.ticks  # Keep the inherited isolated-scene stall guard local.
    now = perf_counter()
    if _density_last_frame is not None:
        elapsed=(now-_density_last_frame)*1000
        _density_frame_times.append(elapsed)
        if _density_stage in (3,4):
            key=game.world.layout.theme+':'+_density_mode
            measurements=_density_by_mode.setdefault(key,dict(frame=[],render=[],simulation=[]))
            measurements['frame'].append(elapsed)
    _density_last_frame = now
    if _density_stage == 0:
        density_town(game)
        _density_start = game.ticks
        assert scriptfall.world.available_challenges()[-1] == 15
        shell.main.focus()
        native('n',45)
        _density_stage = 1
    elif _density_stage == 1 and facts.get('phase3_native_selected_trial') == 15:
        native('e',14)
        _density_stage = 2
    elif _density_stage == 2 and game.world.layout and game.world.layout.challenge == 15:
        assert game.world.layout.theme == 'ashen_catacombs'
        counts = Counter(m.room_id for m in game.world.layout.monsters)
        assert max(counts.values()) == 4
        room_id = next(id for id,count in counts.items() if count==4)
        room = next(r for r in game.world.layout.rooms if r.id==room_id)
        game.player.x, game.player.y = game.world.terrain.center((room.x+1,room.y+2))
        game.world.discover((game.player.x,game.player.y)); game.observe()
        _density_counts.append(dict(theme=game.world.layout.theme,trial=15,
                                    starting_enemies=len(game.enemies),room_population=4))
        shell.close()
        _density_mode = "closed"
        _density_start = game.ticks
        _density_stage = 3
    elif _density_stage in (3,4):
        if game.ticks - _density_start >= 45 and _density_mode == 'closed':
            shell.open(game)
            shell.main.focus()
            _density_mode = 'idle_editor'
        enemies = scriptfall.world.enemies()
        if enemies:
            scriptfall.player.attack(enemies[0])
        _density_counts[-1]['peak_visible'] = max(_density_counts[-1].get('peak_visible',0),len(enemies))
        assert len(game.events.views()) <= 512 and len(game.logs) <= 100
        if game.ticks - _density_start > 90:
            pygame.image.save(pygame.display.get_surface(),str(shell.ui.editor.path.with_name(f'dense-{_density_stage}.png')))
            assert _density_counts[-1]['peak_visible'] >= 3
            if _density_stage == 3:
                density_town(game)
                native('t',17)
                native('e',14)
                _density_stage = 6
            else:
                # Native dense probes measure supported rendering, not a clear.
                # Production death/return and empty transient cleanup are exercised.
                game.player.hp = 0
                _density_stage = 7
    elif _density_stage == 6 and game.world.layout:
        assert game.world.layout.challenge == 15 and game.world.layout.theme=='infernal_crypt'
        counts = Counter(m.room_id for m in game.world.layout.monsters)
        room = next(r for r in game.world.layout.rooms if counts[r.id]==4)
        game.player.x, game.player.y = game.world.terrain.center((room.x+1,room.y+2))
        game.world.discover((game.player.x,game.player.y)); game.observe()
        _density_counts.append(dict(theme=game.world.layout.theme,trial=15,
                                    starting_enemies=len(game.enemies),room_population=4))
        shell.close()
        _density_mode = "closed"
        _density_start = game.ticks
        _density_stage = 4
    elif _density_stage == 7 and game.world.kind=='town':
        assert not game.ai.brains and not game.snapshot().hazards
        facts['phase3_fixture'] = 'Level 40, declared completion history 1–14; native Trial 15 and two actual four-enemy rooms; no clear claim'
        facts['phase3_dense_rooms'] = _density_counts
        def stats(values):
            ordered=sorted(values)
            return dict(samples=len(values),mean_ms=sum(values)/len(values),
                p95_ms=ordered[int(.95*(len(ordered)-1))],p99_ms=ordered[int(.99*(len(ordered)-1))],max_ms=max(values)) if values else None
        facts['phase3_frame'] = stats(_density_frame_times)
        facts['phase3_render'] = stats(_density_render_times)
        facts['phase3_simulation_update'] = stats(_density_tick_times)
        facts['phase3_per_mode'] = {k:{metric:stats(values) for metric,values in measurements.items()} for k,measurements in _density_by_mode.items()}
        facts['phase3_death_cleanup'] = True
        _density_stage = 5
    assert game.ticks - _density_start < 500 or _density_stage in (1,2), ('density scene stalled',_density_stage)
    return result


pygame.event.get = events


def density_draw(elapsed, args, kwargs):
    challenge = kwargs.get('selected_challenge', args[9] if len(args) > 9 else 0)
    if challenge == 15:
        facts['phase3_native_selected_trial']=15
    if _density_stage in (3,4):
        _density_render_times.append(elapsed)
        state = args[1].snapshot() if hasattr(args[1], 'snapshot') else args[1]
        key=state.dungeon_theme+':'+_density_mode
        _density_by_mode.setdefault(key,dict(frame=[],render=[],simulation=[]))['render'].append(elapsed)


for _draw_owner in (_host, GameScreen, CharacterWorkspace):
    _hook_main_draw(_draw_owner, density_draw)

from scriptfall.game.simulation import Simulation
_density_tick=Simulation.tick

def density_tick(game,*args,**kwargs):
    start=perf_counter()
    result=_density_tick(game,*args,**kwargs)
    if _density_stage in (3,4):
        elapsed=(perf_counter()-start)*1000
        _density_tick_times.append(elapsed)
        key=game.world.layout.theme+':'+_density_mode
        _density_by_mode.setdefault(key,dict(frame=[],render=[],simulation=[]))['simulation'].append(elapsed)
    return result
Simulation.tick=density_tick
