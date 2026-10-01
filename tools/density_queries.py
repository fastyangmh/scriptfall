"""Factual fog-limited public queries against declared dense observation fixtures."""
import argparse
from collections import Counter
import json
from pathlib import Path
from time import perf_counter
import scriptfall
from scriptfall.game.commands import EnterDungeon
from tools.density_scenarios import initialize, summary, THEMES


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); results=[]
    for theme in THEMES:
        for seed in (7,123):
            game=initialize('warrior_whirlwind',15);scriptfall.bind(game)
            game.commands.submit(EnterDungeon(seed,7,theme,15));game.tick()
            counts=Counter(p.room_id for p in game.world.layout.monsters)
            room=next(r for r in game.world.layout.rooms if counts[r.id]==4)
            game.player.x,game.player.y=game.world.terrain.center((room.x+1,room.y+2))
            game.world.discover((game.player.x,game.player.y));game.observe()
            # Fixture is held at one observation tick; queries never reveal hidden
            # enemies or alter simulation. No policy/target recommendation is added.
            timings={}
            enemies=scriptfall.world.enemies()
            for name,query in (
                ('enemies',scriptfall.world.enemies),('hazards',scriptfall.world.hazards),
                ('events',scriptfall.events.recent),
                ('path_to_visible_enemy',lambda:scriptfall.world.path_to(*enemies[0].position))):
                costs=[]
                for _ in range(100):
                    before=perf_counter();query();costs.append(perf_counter()-before)
                timings[name]=summary(costs)
            results.append(dict(theme=theme,seed=seed,trial=15,visible_enemies=len(enemies),
                starting_population=len(game.enemies),queries=timings))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(results,indent=2)+'\n')
    print(f'{len(results)} observation fixtures; 100 repetitions of four public queries')


if __name__=='__main__':main()
