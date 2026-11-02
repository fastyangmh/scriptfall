"""Measure immutable seeded surfaces, not live frame pacing or human usability."""
import argparse
from collections import Counter
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter, process_time

import pygame
import scriptfall
from scriptfall.game.commands import EnterDungeon
from scriptfall.game.simulation import Simulation
from scriptfall.ui.game_screen import GameScreen
from scriptfall.ui.presentation import Presentation
from tools.density_scenarios import initialize, summary
from tools.source_identity import source_identity


def fixture(theme):
    if theme == 'town':
        return Simulation('warrior', 123, start='town')
    game = initialize('warrior_defensive', 15)
    game.commands.submit(EnterDungeon(123, 7, theme, 15)); game.tick()
    counts = Counter(m.room_id for m in game.world.layout.monsters)
    rooms = [r for r in game.world.layout.rooms if r.id not in (game.world.layout.start_room, game.world.layout.boss_room)][1:]
    eligible = [r for r in rooms if not any(m.monster_id in ('crypt_mauler', 'ember_cantor')
        for m in game.world.layout.monsters if m.room_id == r.id)]
    room = next(r for r in eligible if counts[r.id] == max(counts[r.id] for r in eligible))
    game.player.x, game.player.y = game.world.terrain.center((room.x+1, room.y+2))
    game.world.discover((game.player.x, game.player.y)); game.observe()
    return game


def measure(theme, samples):
    game = fixture(theme); state = game.snapshot(); rng = game.rng.getstate()
    scene = Presentation(audio=False); scene.update(state)
    if state.enemies: scene.select_target(state, state.enemies[0].id)
    screen = GameScreen()
    for _ in range(50): screen.draw(state, scene)
    gc.collect()
    wall, cpu = [], []
    for _ in range(samples):
        start, process = perf_counter(), process_time()
        screen.draw(state, scene)
        cpu.append(process_time()-process); wall.append(perf_counter()-start)
    assert game.snapshot() == state and game.rng.getstate() == rng and not game.commands.pending()
    facts = dict(theme=theme, tick=state.tick, player=[state.player.position, state.player.hp],
                 enemies=[(e.id, e.monster_id, e.position, e.hp) for e in state.enemies])
    return dict(theme=theme, facts=facts,
        fixture_sha256=hashlib.sha256(json.dumps(facts, sort_keys=True).encode()).hexdigest(),
        wall=summary(wall), process_cpu=summary(cpu), wall_seconds=wall, cpu_seconds=cpu,
        snapshot_and_rng_unchanged=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--samples', type=int, default=500)
    args = parser.parse_args()
    if args.samples < 20: parser.error('at least 20 measured samples required')
    if args.output.exists(): raise FileExistsError(args.output)
    pygame.display.init(); pygame.font.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    result = dict(kind='fixed snapshot surface CPU/render probe; no live frame-rate claim',
        root=str(Path.cwd()), loaded_module=scriptfall.__file__, python=sys.version,
        platform=platform.platform(), host_load=os.getloadavg(), driver=pygame.display.get_driver(),
        source_identity=source_identity(Path.cwd()),
        tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), results=[])
    try:
        for theme in ('town', 'ashen_catacombs', 'infernal_crypt'):
            row = measure(theme, args.samples); result['results'].append(row)
            print(theme, row['process_cpu'], flush=True)
    finally:
        pygame.quit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__': main()
