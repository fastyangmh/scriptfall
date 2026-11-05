"""Headless public combat → currency pickup → town transactions → save/reload."""
import json
from math import dist
from pathlib import Path
import tempfile
from uuid import UUID
import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import BuyItem, SellItem, Interact, SalvageItem
from scriptfall.game.economy import OFFERS, sell_price
from scriptfall.game.town import NPCS
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.scripting.runtime import ScriptRuntime


def approach(app, npc):
    scriptfall.player.move_to(*npc.position)
    for _ in range(600):
        app.tick()
        if dist(scriptfall.player.position, npc.position) < 16:
            return
    raise AssertionError('NPC approach timed out')


def scenario(seed=123, class_id='warrior'):
    with tempfile.TemporaryDirectory(prefix='scriptfall-economy-headless-') as directory:
        path = Path(directory)/'save.db'
        app = Application.open(path, new=True, class_id=class_id, seed=seed,
            character_id=str(UUID(int=seed + 1, version=4)), log=lambda _: None)
        game = app.simulation
        game.script_controls_combat = True
        scriptfall.bind(game)
        runtime = ScriptRuntime(Path('scripts/examples/08_full_bot.py'), game.logs.append)
        gold_earned = 0; last_event = 0
        for tick in range(40000):
            if tick % 6 == 0:
                currency = scriptfall.world.gold_drops()
                nearby = next((d for d in currency if dist(scriptfall.player.position, d.position) <= scriptfall.player.pickup_range
                               and scriptfall.world.is_visible(*d.position)), None)
                if nearby:
                    scriptfall.player.pickup(nearby)
                else:
                    runtime.update()
                assert not runtime.last_error, runtime.last_error
            app.tick()
            for event in scriptfall.events.after(last_event):
                last_event = event.id
                if event.type == 'gold_gained' and event.data['source'] == 'loot':
                    gold_earned += event.data['amount']
            if game.world.completed_runs == 1:
                break
        assert game.world.completed_runs == 1 and gold_earned > 0, list(game.logs)
        sale_values = [sell_price(i) for i in game.items.inventory.items()]
        assert sale_values and game.economy.wallet.gold >= 30
        approach(app, NPCS['town:merchant'])
        game.commands.submit(Interact('town:merchant')); app.tick()
        item = game.items.inventory.items()[0]
        game.commands.submit(SellItem(item.id, game.economy.sequence)); app.tick()
        price = sell_price(item)
        game.commands.submit(BuyItem(OFFERS[0].id, game.economy.sequence)); app.tick()
        assert game.economy.wallet.gold == gold_earned + price - 30
        purchase = next(i for i in game.items.inventory.items() if i.base_id == OFFERS[0].base_id and i.rarity == 'Common')
        approach(app, NPCS['town:blacksmith'])
        game.commands.submit(Interact('town:blacksmith')); app.tick()
        before_scrap = game.crafting.balances['scrap']
        game.commands.submit(SalvageItem(purchase.id)); app.tick()
        assert game.crafting.balances['scrap'] == before_scrap + 1
        saved = app.capture(); app.close()
        app = Application.open(path, log=lambda _: None)
        assert logical_snapshot(app.capture()) == logical_snapshot(saved)
        result = dict(seed=seed, class_id=class_id, dungeon_ticks=tick + 1, gold_picked_up=gold_earned,
                      sell_values=sale_values, sold_price=price, merchant_prices=[o.price for o in OFFERS],
                      persisted_gold=app.state.gold, transactions=app.state.economy_sequence,
                      blacksmith_reused=True, save_reload=True)
        app.close()
        return result


def main():
    results = [scenario(123, cls) for cls in ('warrior', 'ranger', 'mage')]
    assert results[0] == scenario(123, 'warrior')
    evidence = dict(scenarios=results, deterministic_replay=True)
    path = Path('build/validation/economy-scenarios.json'); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evidence, indent=2)+'\n')
    print(json.dumps(evidence, indent=2))

if __name__ == '__main__': main()
