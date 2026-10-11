"""Town tutorials preserve protected gear while following their declared policy."""
from dataclasses import replace
from pathlib import Path
from random import Random

import scriptfall

from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.simulation import Simulation
from scriptfall.game.town import NPCS
from scriptfall.scripting.runtime import ScriptRuntime


def test_salvage_lesson_skips_protected_item_and_reaches_disposable_gear():
    game = Simulation(start='town')
    game.player.x, game.player.y = NPCS['town:blacksmith'].position
    protected = replace(generate_item('iron_sword', Rarity.COMMON, 1, Random(1)), protected=True)
    disposable = generate_item('iron_sword', Rarity.COMMON, 1, Random(2))
    for item in (protected, disposable):
        game.items.inventory.add(item)
    scriptfall.bind(game)
    path = Path(__file__).resolve().parents[1] / 'scripts/examples/14_salvage.py'
    runtime = ScriptRuntime(path, game.logs.append)
    for tick in range(6):
        runtime.update(tick)
        assert not runtime.last_error, runtime.last_error
        game.tick()
    assert game.items.inventory.items() == (protected,)
    assert game.crafting.balances == {'scrap': 1, 'arcane_dust': 0, 'legendary_essence': 0}
    assert not any(event.type == 'crafting_rejected' for event in game.events.views())
    assert [event.target_id for event in game.events.views()
            if event.type == 'item_salvaged'] == [disposable.id]
