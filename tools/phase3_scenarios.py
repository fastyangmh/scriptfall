"""Declared deterministic Set validation loot → equip → enhance → save/reload."""
from dataclasses import replace
import json
from math import dist
from pathlib import Path
import tempfile
from uuid import UUID
import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import EquipItem, UnequipItem, EnhanceItem, PickupItem
from scriptfall.game.items.loot import LOOT_PROFILES
from scriptfall.game.items.sets import EQUIPMENT_SETS
from scriptfall.game.town import NPCS
from scriptfall.persistence.mappers import restore, logical_snapshot
from scriptfall.scripting.runtime import ScriptRuntime
from tools.balance_report import benchmark_state
from tools.economy_scenarios import approach


def scenario(set_id):
    definition = EQUIPMENT_SETS[set_id]
    # Explicit test configuration changes only Set category probability, never
    # missing-piece choice, roll budgets or Legendary reservation.
    profiles = {key: (replace(table, set_weight=100), rolls) for key, (table, rolls) in LOOT_PROFILES.items()}
    with tempfile.TemporaryDirectory(prefix='scriptfall-phase3-headless-') as directory:
        root = Path(directory); path = root/'save.db'
        app = Application.open(path, new=True, class_id=definition.class_id, seed=123,
            character_id=str(UUID(int=124, version=4)), log=lambda _: None)
        state = replace(app.capture(), equipment=benchmark_state(definition.class_id).equipment,
            level=20, skill_points=None, skill_ranks=(), skill_slots=())
        app.simulation = restore(state, loot_profiles=profiles)
        game = app.simulation
        # Existing Application supplies the identical durable economy callback.
        game.economy.persist = app.save
        scriptfall.bind(game)
        source = Path('scripts/examples/08_full_bot.py').read_text().replace('RUN_LIMIT = 3', 'RUN_LIMIT = 5').replace(
            'world.enter_dungeon(tier=max(world.available_dungeon_tiers()))', 'world.enter_dungeon(tier=1)')
        script = root/'controller.py'; script.write_text(source)
        runtime = ScriptRuntime(script, game.logs.append)
        for tick in range(100000):
            if tick % 6 == 0:
                drops = (*scriptfall.world.gold_drops(), *scriptfall.world.material_drops())
                nearby = next((i for i in drops if dist(scriptfall.player.position, i.position) <= 24
                               and scriptfall.world.is_visible(*i.position)), None)
                if nearby: scriptfall.player.pickup(nearby)
                else: runtime.update()
                assert not runtime.last_error, runtime.last_error
            app.tick()
            pieces = {i.set_piece_id: i for i in (*game.items.inventory.items(), *(i for _, i in game.items.equipment.items()))
                      if i.set_id == set_id}
            if game.world.kind == 'town' and game.world.completed_runs and len(pieces) >= 3:
                break
        assert game.world.kind == 'town' and len(pieces) >= 3, (set_id, list(game.logs), list(pieces))
        selected = [pieces[p.id] for p in definition.pieces if p.id in pieces][:3]
        for item in selected:
            if any(i.id == item.id for i in game.items.inventory.items()):
                game.commands.submit(EquipItem(item.id)); app.tick()
        assert [b.pieces for b in scriptfall.player.active_set_bonuses()] == [2, 3]
        approach(app, NPCS['town:blacksmith'])
        # Level-1 dungeon rewards suffice; benchmark gear does not fund this.
        before = game.economy.wallet.gold
        game.commands.submit(EnhanceItem(selected[0].id, game.economy.sequence)); app.tick()
        enhanced = next(i for _, i in game.items.equipment.items() if i.id == selected[0].id)
        assert enhanced.enhancement_level == 1
        spent = before - game.economy.wallet.gold
        assert spent > 0
        assert app.save()
        snapshot = logical_snapshot(app.capture()); app.close()
        app = Application.open(path, log=lambda _: None); game = app.simulation; scriptfall.bind(game)
        assert logical_snapshot(app.capture()) == snapshot
        assert [b.pieces for b in scriptfall.player.active_set_bonuses()] == [2, 3]
        game.commands.submit(UnequipItem(definition.pieces[0].slot)); app.tick()
        assert [b.pieces for b in scriptfall.player.active_set_bonuses()] == [2]
        result = dict(set_id=set_id, class_id=definition.class_id, ticks=tick+1, completed_runs=game.world.completed_runs,
            acquired_piece_ids=sorted(pieces), enhancement=enhanced.enhancement_level,
            enhancement_gold=spent, saved_gold=app.state.gold, save_reload=True,
            thresholds_before=[2, 3], thresholds_after_removal=[2],
            validation_set_weight=100, natural_piece_choice=True)
        app.close(); return result


def main():
    results = [scenario(id) for id in EQUIPMENT_SETS]
    assert results[0] == scenario('stormforged')
    path = Path('build/validation/phase3-scenarios.json'); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(scenarios=results, exact_warrior_replay=True), indent=2)+'\n')
    print(path.read_text())


if __name__ == '__main__': main()
