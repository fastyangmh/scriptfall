"""F17 fixed-seed topology/reachability diagnostics; no player data or runtime changes."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter
from unittest.mock import patch

from scriptfall.game.dungeon.generation import DungeonConfig, DungeonGenerator
from scriptfall.game.dungeon.themes import DUNGEON_THEMES
from scriptfall.game.dungeon.world import WorldState
import scriptfall.game.dungeon.pathfinding as paths

# Declared before measuring outcomes; shared by focused fixtures.
SEEDS = (7, 42, 123, 1701, 2026)
THEMES = ('ashen_catacombs', 'winding_ossuary', 'ember_halls')
OBJECTIVES = ('boss_hunt', 'purge', 'seal_breaker')


def topology(layout):
    terrain = layout.terrain
    walkable = {(x, y) for y in range(terrain.height) for x in range(terrain.width)
                if terrain.walkable((x, y))}
    room_cells = {(x, y) for r in layout.rooms for y in range(r.y, r.y+r.height)
                  for x in range(r.x, r.x+r.width)}
    corridor = walkable - room_cells
    profile = DUNGEON_THEMES[layout.theme].layout
    links = len(layout.rooms)-1 + (profile.extra_connections if profile else 0)
    edges = sum(len(terrain.walkable_neighbors(c)) for c in walkable)//2
    # Collapse each open rectangle to one node, leaving corridor cells intact.
    # Unlike raw floor-grid cycles this measures room/corridor alternatives.
    labels = {c: ('cell', *c) for c in walkable}
    for room in layout.rooms:
        for y in range(room.y, room.y+room.height):
            for x in range(room.x, room.x+room.width):
                labels[(x,y)] = ('room', room.id)
    graph = {label: set() for label in labels.values()}
    for cell, label in labels.items():
        for neighbor in terrain.walkable_neighbors(cell):
            other = labels[neighbor]
            if label != other:
                graph[label].add(other)
    contracted_edges = sum(len(neighbors) for neighbors in graph.values())//2
    return dict(rooms=len(layout.rooms), mean_room_area=sum(r.width*r.height for r in layout.rooms)/len(layout.rooms),
        corridor_links=links, planned_alternate_links=profile.extra_connections if profile else 0,
        corridor_tiles=len(corridor), corridor_branch_cells=sum(len(terrain.walkable_neighbors(c))>=3 for c in corridor),
        corridor_dead_ends=sum(len(terrain.walkable_neighbors(c))==1 for c in corridor),
        contracted_dead_ends=sum(len(n)==1 for n in graph.values()),
        contracted_branches=sum(len(n)>=3 for n in graph.values()),
        contracted_cycle_rank=contracted_edges-len(graph)+1,
        cell_cycle_rank=edges-len(walkable)+1, walkable_tiles=len(walkable),
        start_to_boss_cost=len(paths.find_path(terrain, layout.start, layout.rooms[layout.boss_room].center))-1,
        start_to_exit_cost=len(paths.find_path(terrain, layout.start, layout.exit))-1)


def measure(theme, seed, objective, tier=3):
    searches = []
    original = paths.find_path
    def search(*args, **kwargs):
        pops = 0
        explored = set()
        pop = paths.heappop
        def counted(queue):
            nonlocal pops
            pops += 1
            value = pop(queue)
            explored.add(value[2])
            return value
        started = perf_counter()
        with patch.object(paths, 'heappop', counted):
            result = original(*args, **kwargs)
        searches.append(dict(cost=len(result)-1 if result else None, heap_pops=pops, explored_cells=len(explored),
                             ms=(perf_counter()-started)*1000))
        return result
    class CountedRandom(Random):
        def __init__(self, seed):
            super().__init__(seed)
            self.draws = 0
        def randint(self, a, b):
            self.draws += 1
            return super().randint(a,b)
    streams = []
    def rng(seed):
        value = CountedRandom(seed); streams.append(value); return value
    world = WorldState('town')
    started = perf_counter()
    with patch('scriptfall.game.dungeon.generation.find_path', search), patch('scriptfall.game.dungeon.generation.Random', rng):
        world.enter(seed, DungeonConfig(objective=objective), tier, theme=theme)
    generation_ms = (perf_counter()-started)*1000
    layout = world.layout
    generation_searches = list(searches); searches.clear()
    targets = [o.cell for o in world.objects.values()] + [m.cell for m in layout.monsters]
    for cell in targets:
        assert search(layout.terrain, layout.start, cell), (theme, seed, cell)
    occupied = {m.cell for m in layout.monsters}
    seals = [o for o in world.objects.values() if o.kind=='seal']
    assert len(seals)==(3 if objective=='seal_breaker' else 0)
    for obj in world.objects.values():
        assert layout.terrain.can_stand(*layout.terrain.center(obj.cell), frozenset())
        if obj.kind in ('event','seal'):
            assert obj.cell not in occupied and obj.cell not in (layout.start,layout.exit)
            assert any(r.id not in (layout.start_room,layout.boss_room) and r.contains(obj.cell) for r in layout.rooms)
    costs = topology(layout)
    samples=[]
    for _ in range(5):
        repeat=WorldState('town')
        started=perf_counter()
        repeat.enter(seed,DungeonConfig(objective=objective),tier,theme=theme)
        samples.append((perf_counter()-started)*1000)
        assert repeat.layout==layout
    return dict(theme=theme,seed=seed,tier=tier,objective=objective,successful=True,
        regeneration_retries=0,room_attempts=(streams[0].draws-1)//4,
        instrumented_generation_ms=generation_ms, median_generation_ms=median(samples), topology=costs,
        generation_astar=dict(searches=len(generation_searches),failed=sum(s['cost'] is None for s in generation_searches),
            explored_cells=sum(s['explored_cells'] for s in generation_searches),
            heap_pops=sum(s['heap_pops'] for s in generation_searches),ms=sum(s['ms'] for s in generation_searches)),
        validation_astar=dict(searches=len(searches),failed=sum(s['cost'] is None for s in searches),
            explored_cells=sum(s['explored_cells'] for s in searches),
            heap_pops=sum(s['heap_pops'] for s in searches),ms=sum(s['ms'] for s in searches),
            costs=[s['cost'] for s in searches]),
        events=[o.effect for o in world.objects.values() if o.kind=='event'],seals=len(seals),
        digest=sha256(repr(asdict(layout)).encode()).hexdigest())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists(): raise ValueError('Refusing to overwrite evidence')
    rows=[]
    for theme in THEMES:
        for seed in SEEDS:
            for objective in OBJECTIVES:
                row=measure(theme,seed,objective)
                replay=measure(theme,seed,objective)
                for key in ('digest','topology','room_attempts','events','seals'):
                    assert row[key]==replay[key], (key,theme,seed,objective)
                rows.append(row)
    summaries={t:{key:median(r['topology'][key] for r in rows if r['theme']==t) for key in rows[0]['topology']} for t in THEMES}
    evidence=dict(seeds=SEEDS,exact_replay=True,cases=rows,median_topology=summaries,
        limitations='Cell cycle rank includes open-room grids; planned alternate links are room connection counts, not guaranteed independent corridor routes. Doors are openable; reachability measures terrain with open doors. Room rejection is bounded, with no whole-map regeneration policy.')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(evidence,indent=2)+'\n')
    print(json.dumps(summaries,indent=2))
    print(f'{len(rows)} deterministic objective/theme/seed cases and replays')


if __name__=='__main__': main()
