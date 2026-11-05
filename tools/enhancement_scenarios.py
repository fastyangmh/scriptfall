"""Real seeded dungeon rewards → services → enhancement/potion → reload."""
import json
from math import dist
from pathlib import Path
import tempfile
from uuid import UUID
import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import BuyItem, EnhanceItem, EquipItem, EnterDungeon
from scriptfall.game.enhancement import enhancement_cost
from scriptfall.game.town import NPCS
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.scripting.runtime import ScriptRuntime
from tools.economy_scenarios import approach


def scenario(class_id='warrior', seed=123):
    with tempfile.TemporaryDirectory(prefix='scriptfall-enhancement-flow-') as directory:
        path = Path(directory)/'save.db'
        app = Application.open(path, new=True, class_id=class_id, seed=seed,
            character_id=str(UUID(int=seed + 1, version=4)), log=lambda _: None)
        game = app.simulation
        game.script_controls_combat = True
        scriptfall.bind(game)
        runtime = ScriptRuntime(Path('scripts/examples/08_full_bot.py'), game.logs.append)
        earned = {'gold': 0, 'scrap': 0, 'arcane_dust': 0}; last = 0
        for tick in range(40000):
            if tick % 6 == 0:
                rewards = (*scriptfall.world.gold_drops(), *scriptfall.world.material_drops())
                nearby = next((d for d in rewards if dist(scriptfall.player.position, d.position) <= scriptfall.player.pickup_range
                               and scriptfall.world.is_visible(*d.position)), None)
                if nearby: scriptfall.player.pickup(nearby)
                else: runtime.update()
                assert not runtime.last_error, runtime.last_error
            app.tick()
            for e in scriptfall.events.after(last):
                last = e.id
                if e.type == 'gold_gained' and e.data['source'] == 'loot': earned['gold'] += e.data['amount']
                if e.type == 'materials_gained' and e.data.get('source') == 'loot':
                    for m, q in e.data['materials'].items(): earned[m] += q
            if game.world.completed_runs == 1: break
        assert game.world.completed_runs == 1 and earned['gold'] > 0 and earned['scrap'] >= 2
        approach(app, NPCS['town:blacksmith'])
        candidates = (*scriptfall.player.inventory(), *(i for i in scriptfall.player.equipment().values() if i))
        item = next(i for i in candidates if i.slot == 'weapon')
        from dataclasses import replace
        original = item
        costs = [dict(level=n+1, gold=enhancement_cost(replace(original, enhancement_level=n)).gold,
                      materials=dict(enhancement_cost(replace(original, enhancement_level=n)).materials)) for n in range(5)]
        game.commands.submit(EnhanceItem(original.id, game.economy.sequence)); app.tick()
        enhanced = next(i for i in (*game.items.inventory.items(), *(i for _, i in game.items.equipment.items())) if i.id == original.id)
        assert enhanced.enhancement_level == 1
        if any(i.id == enhanced.id for i in game.items.inventory.items()):
            game.commands.submit(EquipItem(enhanced.id)); app.tick()
        approach(app, NPCS['town:merchant'])
        game.commands.submit(BuyItem('health_potion', game.economy.sequence)); app.tick()
        assert scriptfall.player.potion_count() == 1
        approach(app, type('Entrance', (), {'position': (200,136)})())
        game.commands.submit(EnterDungeon(seed=seed+1)); app.tick()
        assert game.world.kind == 'dungeon'
        # Ordinary monster damage, no fixture HP mutation.
        scriptfall.player.explore()
        for damage_ticks in range(3000):
            if damage_ticks % 6 == 0: scriptfall.player.explore()
            app.tick()
            if game.player.hp < game.player.max_hp: break
        assert 0 < game.player.hp < game.player.max_hp
        game.clear_navigation()
        scriptfall.player.use_consumable(); app.tick()
        events = [e for e in game.events.views() if e.type == 'consumable_used']
        assert events and events[-1].data['healed'] > 0 and scriptfall.player.potion_count() == 0
        saved = app.capture(); app.close()
        app = Application.open(path, log=lambda _: None)
        assert logical_snapshot(app.capture()) == logical_snapshot(saved)
        result = dict(class_id=class_id, seed=seed, dungeon_ticks=tick+1, rewards=earned,
            representative_item=dict(base_id=original.base_id, rarity=str(original.rarity), level=original.item_level),
            enhancement_costs=costs, potion_price=15, damage_ticks=damage_ticks+1,
            healed=events[-1].data['healed'], saved_gold=app.state.gold, save_reload=True,
            enhanced_weapon_equipped=True, potion_used_in_dungeon=True)
        app.close(); return result


def main():
    results = [scenario(c) for c in ('warrior','ranger','mage')]
    assert results[0] == scenario('warrior')
    evidence = dict(scenarios=results, exact_warrior_replay=True)
    path = Path('build/validation/enhancement-scenarios.json'); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evidence, indent=2)+'\n'); print(json.dumps(evidence, indent=2))

if __name__ == '__main__': main()
