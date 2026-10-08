"""Dedicated deterministic persisted campaign soak; not part of quick pytest."""
import argparse
import gc
import json
from pathlib import Path
import platform
import resource
import sqlite3
import sys
import tempfile
from time import perf_counter
import scriptfall
from scriptfall.application import Application
from scriptfall.paths import UserPaths
from scriptfall.diagnostics import configure_logging
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.presentation import Presentation
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.balance_report import benchmark_state
from tools.economy_scenarios import approach


def craft_in_town(application):
    """Exercise successful ordinary crafting, recording real committed outcomes."""
    game = application.simulation
    assert game.world.kind == 'town'
    scriptfall.bind(game)
    smith = next(n for n in scriptfall.world.town_npcs() if n.role == 'blacksmith')
    approach(application, smith)
    player = scriptfall.player
    rerolled = salvaged = 0
    candidates = [i for i in player.inventory() if i.rarity in ('Rare', 'Legendary') and not i.protected]
    if candidates:
        item = candidates[0]
        options = player.reroll_options(item, 0)
        if options and all(player.materials()[material] >= cost for material, cost in player.reroll_cost(item).items()):
            before = game.events.count('affix_rerolled')
            player.reroll(item, 0, 0, sequence=game.crafting.sequence)
            application.tick()
            assert game.events.count('affix_rerolled') == before + 1, tuple(game.logs)
            rerolled += 1
    protected = 0
    for item in player.inventory():
        if item.protected:
            protected += 1
            continue
        before = game.events.count('item_salvaged')
        player.salvage(item)
        application.tick()
        assert item.id not in {owned.id for owned in player.inventory()}, tuple(game.logs)
        assert game.events.count('item_salvaged') == before + 1, tuple(game.logs)
        salvaged += 1
    return dict(rerolled=rerolled, salvaged=salvaged, protected_skipped=protected,
                blacksmith_approached=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs',type=int,default=50)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.runs < 1: parser.error('--runs must be positive')
    start=perf_counter(); records=[]
    with tempfile.TemporaryDirectory(prefix='scriptfall-soak-') as directory:
        paths=UserPaths(Path(directory)); logger=configure_logging(paths)
        database=Database(paths.database,logger.info)
        SaveRepository(database).save(benchmark_state('mage')); database.close()
        application=Application.open(paths.database,log=logger.info)
        controller=paths.prepare_script(application.state.character_id)
        source=Path('scripts/examples/08_full_bot.py').read_text().replace('RUN_LIMIT = 3','RUN_LIMIT = 1')
        scene=Presentation(application.preferences,audio=False)
        try:
            for index in range(args.runs):
                theme=('ashen_catacombs','infernal_crypt')[index%2]
                controller.write_text(source.replace('world.enter_dungeon(tier=max(world.available_dungeon_tiers()))',
                    f"world.enter_dungeon(tier=7, theme='{theme}')"))
                scriptfall.bind(application.simulation)
                runtime=ScriptRuntime(controller,application.simulation.logs.append)
                before=application.simulation.world.completed_runs
                for tick in range(40000):
                    game=application.simulation
                    if tick%6 == 0: runtime.update(game.ticks)
                    application.tick()
                    if tick%15 == 0: scene.update(game.snapshot(),False)
                    if game.world.completed_runs > before or game.world.failed_run_number: break
                assert game.world.completed_runs > before, f'Run {index+1} failed: {runtime.last_error}'
                runtime.stop()
                crafting = craft_in_town(application)
                assert application.save()
                saved=application.capture()
                assert len({i.id for _,i in saved.inventory+saved.equipment}) == len(saved.inventory+saved.equipment)
                assert all(q>=0 for _,q in saved.materials)
                with sqlite3.connect(paths.database) as db:
                    assert db.execute('PRAGMA quick_check').fetchall()==[('ok',)]
                    assert not db.execute('PRAGMA foreign_key_check').fetchall()
                    counts={t:db.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in ('item_instances','dungeon_runs','material_balances')}
                gc.collect()
                rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                if platform.system()!='Darwin': rss*=1024
                record=dict(run=index+1,theme=theme,ticks=tick+1,rss_peak_bytes=rss, town_crafting=crafting,
                    events=len(game.events.views()),logs=len(game.logs),effects=len(scene.effects),corpses=len(scene.corpses),
                    actors=len(scene.actors),database_bytes=paths.database.stat().st_size,rows=counts,
                    log_bytes=sum(p.stat().st_size for p in paths.logs.glob('*.log*')))
                assert record['events']<=512 and record['effects']<=128 and record['corpses']<=32
                records.append(record)
                if (index+1)%5==0:
                    application.close(); application=Application.open(paths.database,log=logger.info)
                    assert application.state.inventory == saved.inventory and application.state.equipment == saved.equipment
                    assert application.state.materials == saved.materials and application.state.runs == saved.runs
                    scene=Presentation(application.preferences,audio=False)
                print(json.dumps(record),flush=True)
        finally:
            application.close()
    args.output.write_text(json.dumps(dict(version=scriptfall.__version__,runs=records,
        simulated_seconds=sum(r['ticks'] for r in records)/60,wall_seconds=perf_counter()-start,
        memory_measurement='OS peak RSS; warmup/cache growth included; no current-RSS claim'),indent=2)+'\n')


if __name__=='__main__': main()
