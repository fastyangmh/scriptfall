"""Reproducible MVP-8 native host smoke, accelerated fixed simulation ticks.

Uses isolated temporary saves and real input/rendering; no live gameplay mutation.
Six public-controller runs cover classes/themes and both boss encounters. Optional
--dummy is useful in CI; native validation rejects a dummy display by default.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path
from random import Random
import sys
import tempfile
from time import perf_counter
from uuid import UUID
import pygame
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.persistence.mappers import SaveState, now
from scriptfall.ui import app
from scriptfall.ui.display import DisplayTransform


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=Path('/private/tmp/scriptfall-mvp8-smoke'))
    parser.add_argument('--dummy', action='store_true')
    parser.add_argument('--class', dest='class_id', choices=('warrior', 'ranger', 'mage'))
    parser.add_argument('--theme', choices=('ashen_catacombs', 'infernal_crypt'))
    parser.add_argument('--fullscreen', action='store_true')
    parser.add_argument('--no-audio', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='scriptfall-mvp8-'))
    real_get, real_flip, real_open, real_clock = pygame.event.get, pygame.display.flip, app.Application.open, pygame.time.Clock
    real_presentation = app.Presentation
    applications, presentations = [], []
    results = []

    def opened(*a, **kw):
        result = real_open(*a, **kw)
        applications.append(result)
        return result

    def presented(*a, **kw):
        result = real_presentation(*a, **kw)
        presentations.append(result)
        return result

    app.Application.open = staticmethod(opened)
    app.Presentation = presented

    class AcceleratedClock:
        def __init__(self):
            self.clock = real_clock()
        def tick(self, fps):
            self.clock.tick(fps)
            return 250  # 15 ordinary fixed simulation ticks per drawn frame.

    pygame.time.Clock = AcceleratedClock

    def key(value, mod=0):
        return pygame.event.Event(pygame.KEYDOWN, key=value, mod=mod)

    try:
        for theme in ((args.theme,) if args.theme else ('ashen_catacombs', 'infernal_crypt')):
            for class_id in ((args.class_id,) if args.class_id else ('warrior', 'ranger', 'mage')):
                slug = theme + '-' + class_id
                base = {'warrior': 'iron_sword', 'ranger': 'short_bow', 'mage': 'oak_staff'}[class_id]
                power = {'warrior': 'whirlwind_echo', 'ranger': 'splitting_arrows', 'mage': 'twin_flame'}[class_id]
                weapon = generate_item(base, Rarity.LEGENDARY, 20, Random(1), class_id=class_id, power_weights=((power, 1),))
                ring = generate_item('copper_ring', Rarity.RARE, 12, Random(5), class_id=class_id)
                database_path = root / (slug + '.db')
                database = Database(database_path, log=lambda _: None)
                stamp = now()
                state = SaveState(str(UUID(int=1, version=4)), 'Visual trial', class_id, stamp, stamp,
                    123, 0, 0, ((0, ring),), ((EquipmentSlot.WEAPON, weapon),), level=10)
                SaveRepository(database).save(state); database.close()
                source = Path('scripts/examples/08_full_bot.py').read_text().replace('RUN_LIMIT = 3', 'RUN_LIMIT = 1').replace(
                    'world.enter_dungeon(tier=max(world.available_dungeon_tiers()))', f"world.enter_dungeon(tier=1, theme='{theme}')")
                # Ordinary public skill policy expands the original example's movement usage.
                source = source.replace('from math import dist', 'from math import dist\nfrom scriptfall import events')
                source = source.replace('_last_enemy_position = None\n', '_last_enemy_position = None\n_boss_watch = None\n', 1)
                source = source.replace('global _starting_runs, _last_enemy_position', 'global _starting_runs, _last_enemy_position, _boss_watch')
                source = source.replace('    _last_enemy_position = enemy.position', """    if enemy.is_boss:
        if _boss_watch is None: _boss_watch = events.tick
        if events.tick - _boss_watch < 360:
            hazards = world.hazards()
            if hazards:
                for dx, dy in ((40, 0), (-40, 0), (0, 40), (0, -40)):
                    pos = (player.position[0] + dx, player.position[1] + dy)
                    if world.is_walkable(*pos) and world.path_to(*pos):
                        player.move_to(*pos)
                        return
            player.stop()
            return
    _last_enemy_position = enemy.position""")
                source = source.replace("        if skill.id == 'war_cry':", """        if skill.id == 'charge' and dist(player.position, enemy.position) <= 80:
            player.cast(skill.id, enemy)
            return
        if skill.id in ('dash', 'teleport') and dist(player.position, enemy.position) > 80:
            destination = (player.position[0] + 12, player.position[1])
            if world.is_walkable(*destination) and world.path_to(*destination):
                player.cast(skill.id, position=destination)
                return
        if skill.id == 'war_cry':""")
                script = root / (slug + '.py'); script.write_text(source)
                frame = 0
                seen, captures = set(), set()
                last_id = 0
                paused_tick = None
                render_ms = []
                flip_time = perf_counter()
                driver_name = None

                def events():
                    schedule = {
                        2: [key(pygame.K_i)], 4: [key(pygame.K_c)],
                        6: [key(pygame.K_j)], 8: [key(pygame.K_k)], 10: [key(pygame.K_b)],
                        12: [key(pygame.K_i)], 14: [key(pygame.K_F3)],
                        16: [key(pygame.K_LEFT)], 18: [key(pygame.K_F3)],
                        20: [key(pygame.K_F4), key(pygame.K_w), pygame.event.Event(pygame.TEXTINPUT, text='# focus smoke\n')],
                        22: [key(pygame.K_s, pygame.KMOD_CTRL), key(pygame.K_F5)],
                        24: [key(pygame.K_F4), key(pygame.K_BACKQUOTE)],
                        26: [key(pygame.K_F7)], 28: [key(pygame.K_F8)], 30: [key(pygame.K_F7)],
                    }
                    if applications[-1].simulation.world.completed_runs >= 1 or frame > 1800:
                        return real_get() + [pygame.event.Event(pygame.QUIT)]
                    return real_get() + schedule.get(frame, [])

                def capture(label):
                    if label not in captures:
                        pygame.image.save(pygame.display.get_surface(), str(args.output / f'{slug}-{label}.png'))
                        captures.add(label)

                def flip():
                    nonlocal frame, last_id, paused_tick, flip_time, driver_name
                    real_flip()
                    driver = driver_name = pygame.display.get_driver()
                    assert driver != 'dummy' or args.dummy, 'Native display required (omit SDL_VIDEODRIVER=dummy)'
                    game, scene = applications[-1].simulation, presentations[-1]
                    state = game.snapshot()
                    assert len(scene.effects) <= 128 and len(scene.corpses) <= 32
                    if frame == 5: capture('comparison')
                    if frame == 11: capture('stats')
                    if frame == 17: capture('settings')
                    if frame == 23: capture('code')
                    if frame == 26: paused_tick = game.ticks
                    if frame == 29: assert game.ticks == paused_tick + 1
                    if frame == 35: capture('world')
                    if any(e.is_boss and e.alive for e in state.enemies): capture('boss')
                    if state.hazards: capture('telegraph')
                    if any(e.elite_modifiers for e in state.enemies): capture('elite')
                    if any(e.kind in ('fireball', 'whirlwind', 'arrow', 'rain', 'lightning') for e in scene.effects): capture('combat')
                    for event in state.events:
                        if event.id > last_id:
                            seen.add(event.type)
                            if event.type == 'skill_cast': seen.add(event.data['skill_id'])
                            if event.data.get('legendary_power_id'):
                                seen.add(event.data['legendary_power_id']); capture('legendary')
                            if event.type == 'boss_ability': capture('ability')
                            last_id = event.id
                    now_time = perf_counter()
                    if frame > 30: render_ms.append((now_time - flip_time) * 1000)
                    flip_time = now_time
                    frame += 1

                pygame.event.get, pygame.display.flip = events, flip
                sys.argv = ['scriptfall', '--database', str(database_path), '--script', str(script), '--frames', '1850']
                if args.fullscreen: sys.argv.append('--fullscreen')
                if args.no_audio: sys.argv.append('--no-audio')
                started = perf_counter()
                app.main()
                game, scene = applications[-1].simulation, presentations[-1]
                assert game.world.completed_runs == 1, (slug, frame, game.ticks, list(game.logs)[-20:])
                assert {'enemy_died', 'item_picked_up', 'item_equipped', 'boss_spawned', 'boss_killed', 'dungeon_completed'} <= seen
                if args.no_audio: assert scene.audio.played == 0
                assert 'boss' in captures and 'ability' in captures
                if theme == 'infernal_crypt': assert 'telegraph' in captures
                restored = real_open(database_path, log=lambda _: None)
                assert restored.preferences.master_volume == .6
                assert restored.preferences.automation
                restored.close()
                result = {'scenario': slug, 'driver': driver_name,
                    'frames': frame, 'ticks': game.ticks, 'completed': True, 'seconds': round(perf_counter() - started, 2),
                    'events_and_skills': sorted(seen), 'captures': sorted(captures), 'audio_requests_played': scene.audio.played,
                    'mean_frame_ms_including_fixed_tick_work_and_cap': round(sum(render_ms) / len(render_ms), 2)}
                results.append(result)
                print(json.dumps(result), flush=True)
    finally:
        pygame.event.get, pygame.display.flip = real_get, real_flip
        pygame.time.Clock = real_clock
        app.Application.open, app.Presentation = real_open, real_presentation
    (args.output / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print('CAPTURES', args.output)


if __name__ == '__main__':
    main()
