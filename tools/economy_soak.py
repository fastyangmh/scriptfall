"""Deterministic five-run economy, script and persistence soak."""
from dataclasses import replace
import json
from math import dist
from pathlib import Path
from tools.metrics import peak_rss_bytes
import sqlite3
import tempfile
from uuid import UUID

import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import BuyItem, EnhanceItem, UseConsumable
from scriptfall.game.town import NPCS
from scriptfall.persistence.mappers import restore
from scriptfall.scripting.runtime import ScriptRuntime
from tools.balance_report import benchmark_state
from tools.economy_scenarios import approach


def main():
    source = Path('scripts/examples/08_full_bot.py').read_text().replace(
        'RUN_LIMIT = 3', 'RUN_LIMIT = 5').replace(
        'world.enter_dungeon(tier=max(world.available_dungeon_tiers()))',
        'world.enter_dungeon(tier=1)')
    records = []
    with tempfile.TemporaryDirectory(prefix='scriptfall-economy-soak-') as directory:
        root = Path(directory); path = root/'save.db'; script = root/'controller.py'
        script.write_text(source)
        app = Application.open(path, new=True, class_id='warrior', seed=123,
            character_id=str(UUID(int=124, version=4)), log=lambda _: None)
        state = replace(app.capture(), equipment=benchmark_state('warrior').equipment,
            level=20, skill_points=None, skill_ranks=(), skill_slots=(), gem_board=None)
        app.simulation = restore(state)
        app.simulation.economy.persist = app.save
        assert app.save()
        helmet_id = None
        initial_bytes = path.stat().st_size
        for run in range(1, 6):
            game = app.simulation; scriptfall.bind(game)
            runtime = ScriptRuntime(script, game.logs.append)
            for tick in range(40000):
                if tick % 6 == 0:
                    drops = (*scriptfall.world.gold_drops(), *scriptfall.world.material_drops())
                    nearby = next((drop for drop in drops
                        if dist(scriptfall.player.position, drop.position) <= 24
                        and scriptfall.world.is_visible(*drop.position)), None)
                    if nearby: scriptfall.player.pickup(nearby)
                    else: runtime.update()
                    assert not runtime.last_error, runtime.last_error
                app.tick()
                if game.world.completed_runs == run:
                    break
            assert game.world.completed_runs == run, (run, list(game.logs)[-20:])
            approach(app, NPCS['town:merchant'])
            if helmet_id is None:
                before_ids = {i.id for i in game.items.inventory.items()}
                game.commands.submit(BuyItem('iron_helmet', game.economy.sequence)); app.tick()
                helmet_id = next(i.id for i in game.items.inventory.items()
                    if i.id not in before_ids and i.base_id == 'iron_helmet' and i.item_level == 1)
            game.commands.submit(BuyItem('health_potion', game.economy.sequence)); app.tick()
            assert scriptfall.player.potion_count() == 1
            approach(app, NPCS['town:blacksmith'])
            before = next(i for i in game.items.inventory.items() if i.id == helmet_id)
            game.commands.submit(EnhanceItem(helmet_id, game.economy.sequence)); app.tick()
            after = game.items.inventory.get(helmet_id)
            assert after.enhancement_level == before.enhancement_level + 1 == run
            game.player.hp = game.player.max_hp / 2  # declared injured fixture
            game.commands.submit(UseConsumable()); app.tick()
            assert scriptfall.player.potion_count() == 0
            assert app.save()
            with sqlite3.connect(path) as db:
                assert db.execute('PRAGMA quick_check').fetchone() == ('ok',)
                assert not db.execute('PRAGMA foreign_key_check').fetchall()
                rows = {table: db.execute(f'SELECT count(*) FROM {table}').fetchone()[0]
                    for table in ('item_instances', 'dungeon_runs', 'material_balances')}
            records.append(dict(run=run, ticks=tick+1, gold=game.economy.wallet.gold,
                scrap=game.crafting.balances['scrap'], dust=game.crafting.balances['arcane_dust'],
                enhancement=after.enhancement_level, potion_quantity=scriptfall.player.potion_count(),
                events=len(game.events.views()), logs=len(game.logs), db_bytes=path.stat().st_size,
                rows=rows, rss_peak_bytes=peak_rss_bytes()))
            saved = app.capture(); app.close()
            app = Application.open(path, log=lambda _: None)
            assert app.state.gold == saved.gold and app.state.materials == saved.materials
            assert app.simulation.items.inventory.get(helmet_id).enhancement_level == run
            print(f'run {run}/5 passed', flush=True)
        app.close()
    output = Path('build/validation/economy/soak.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(dict(initial_db_bytes=initial_bytes, runs=records,
        simulated_seconds=sum(r['ticks'] for r in records)/60), indent=2)+'\n')
    print(output.read_text())


if __name__ == '__main__':
    main()
