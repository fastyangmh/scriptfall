"""Nine-class integrated economy and Set campaign acceptance."""
from dataclasses import replace
from collections import Counter
import json
from math import dist
from pathlib import Path
from random import Random
import tempfile
from uuid import UUID
import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import EquipItem, UnequipItem, EnhanceItem, BuyItem, SellItem, UseConsumable, EnterDungeon
from scriptfall.game.economy import sell_price
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.loot import LOOT_PROFILES
from scriptfall.game.items.sets import EQUIPMENT_SETS
from scriptfall.game.town import NPCS
from scriptfall.persistence.mappers import restore, logical_snapshot
from scriptfall.scripting.runtime import ScriptRuntime
from tools.balance_report import benchmark_state
from tools.economy_scenarios import approach


def equipment_fixture(class_id):
    if class_id not in ('summoner', 'knight', 'barbarian', 'assassin'):
        return benchmark_state(class_id).equipment
    # Later classes use declared ordinary Rare gear, without borrowing a power.
    template = benchmark_state('mage' if class_id == 'summoner' else 'warrior')
    return tuple((slot, generate_item(item.base_id, Rarity.RARE, 37,
                                      Random(100 + index), class_id=class_id))
                 for index, (slot, item) in enumerate(template.equipment))


def scenario(set_id):
    definition = EQUIPMENT_SETS[set_id]
    # Explicit test configuration changes only Set category probability, never
    # missing-piece choice, roll budgets or Legendary reservation.
    profiles = {key: (replace(table, set_weight=100), rolls) for key, (table, rolls) in LOOT_PROFILES.items()}
    with tempfile.TemporaryDirectory(prefix='scriptfall-set-headless-') as directory:
        root = Path(directory); path = root/'save.db'
        app = Application.open(path, new=True, class_id=definition.class_id, seed=123,
            character_id=str(UUID(int=124, version=4)), log=lambda _: None)
        state = replace(app.capture(), equipment=equipment_fixture(definition.class_id),
            level=20, skill_points=None, skill_ranks=(), skill_slots=(), gem_board=None)
        app.simulation = restore(state, loot_profiles=profiles)
        game = app.simulation
        starting_item_ids = {item.id for _, item in (*game.items.inventory.slots(), *game.items.equipment.items()) if item}
        # Existing Application supplies the identical durable economy callback.
        game.economy.persist = app.save
        scriptfall.bind(game)
        source = Path('scripts/examples/08_full_bot.py').read_text().replace('RUN_LIMIT = 3', 'RUN_LIMIT = 5').replace(
            'world.enter_dungeon(tier=max(world.available_dungeon_tiers()))', 'world.enter_dungeon(tier=1)')
        # Public fog-limited collection policy: the expanded catalog must not
        # fill the bounded inventory with unrelated Sets or duplicate pieces.
        # This filters pickup choices, never generation or missing-piece RNG.
        source = source.replace('    item = world.nearest_item()',
            "    owned = {i.set_piece_id for i in (*player.inventory(), *player.equipment().values()) if i is not None and i.set_id == " + repr(set_id) + "}\n"
            "    wanted = [i for i in world.items() if i.set_id == " + repr(set_id) + " and i.set_piece_id not in owned]\n"
            "    item = min(wanted, key=lambda i: dist(player.position, i.position), default=None)")
        script = root/'controller.py'; script.write_text(source)
        runtime = ScriptRuntime(script, game.logs.append)
        rewards = Counter(); last_event = 0
        for tick in range(100000):
            if tick % 6 == 0:
                drops = (*scriptfall.world.gold_drops(), *scriptfall.world.material_drops())
                nearby = next((i for i in drops if dist(scriptfall.player.position, i.position) <= 24
                               and scriptfall.world.is_visible(*i.position)), None)
                if nearby: scriptfall.player.pickup(nearby)
                else: runtime.update()
                assert not runtime.last_error, runtime.last_error
            app.tick()
            for event in game.events.views():
                if event.id <= last_event:
                    continue
                last_event = event.id
                if event.type == 'gold_gained' and event.data.get('source') == 'loot':
                    rewards['gold'] += event.data['amount']
                elif event.type == 'materials_gained' and event.data.get('source') == 'loot':
                    rewards.update(event.data['materials'])
                elif event.type == 'item_dropped' and event.item and event.item.set_id == set_id:
                    rewards['set_drops'] += 1
            pieces = {i.set_piece_id: i for i in (*game.items.inventory.items(), *(i for _, i in game.items.equipment.items()))
                      if i.set_id == set_id}
            if game.world.kind == 'town' and game.world.completed_runs and len(pieces) == 4:
                break
        assert game.world.kind == 'town' and len(pieces) == 4, (set_id, list(game.logs), list(pieces))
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
        approach(app, NPCS['town:merchant'])
        carried = next((i for i in game.items.inventory.items()
                        if not i.set_id and i.id not in starting_item_ids), None)
        if carried is None:
            # Later-class loot currently has no reserved Legendary drops; the
            # boosted Set category can fill every carried slot with Set pieces.
            # Sell one earned surplus copy while retaining all four chosen IDs.
            kept = {item.id for item in pieces.values()}
            carried = next((i for i in game.items.inventory.items()
                            if i.id not in starting_item_ids and i.id not in kept), None)
        sold_price = 0
        if carried is not None:
            sold_price = sell_price(carried)
            game.commands.submit(SellItem(carried.id, game.economy.sequence)); app.tick()
            assert all(i.id != carried.id for i in game.items.inventory.items())
        game.commands.submit(BuyItem('health_potion', game.economy.sequence)); app.tick()
        assert scriptfall.player.potion_count() == 1
        assert app.save()
        snapshot = logical_snapshot(app.capture()); app.close()
        app = Application.open(path, log=lambda _: None); game = app.simulation; scriptfall.bind(game)
        # Collection above uses the full bot. The remaining initialized Set
        # persistence/death check holds equipment constant: carried benchmark
        # gear must not be selected by the bot instead of the four-piece fixture.
        script.write_text(source.replace(
            '    if equip_upgrade():\n        return  # Commands take effect on the next simulation tick.\n',
            '    # Fixed Set equipment for the persistence/death fixture.\n'))
        runtime = ScriptRuntime(script, game.logs.append)
        assert logical_snapshot(app.capture()) == snapshot
        assert [b.pieces for b in scriptfall.player.active_set_bonuses()] == [2, 3]
        game.commands.submit(UnequipItem(definition.pieces[0].slot)); app.tick()
        assert [b.pieces for b in scriptfall.player.active_set_bonuses()] == [2], (set_id, len(game.items.inventory.items()), tuple(game.logs)[-5:])
        game.commands.submit(EquipItem(selected[0].id)); app.tick()
        assert [b.pieces for b in scriptfall.player.active_set_bonuses()] == [2, 3]
        fourth = pieces[definition.pieces[3].id]
        game.commands.submit(EquipItem(fourth.id)); app.tick()
        assert [b.pieces for b in scriptfall.player.active_set_bonuses()] == [2, 3, 4]
        # This injury is a declared fixture; use still goes through the normal
        # authoritative command after the second dungeon transition.
        approach(app, type('Entrance', (), {'position': (200, 136)})())
        game.commands.submit(EnterDungeon(seed=124)); app.tick()
        assert game.world.kind == 'dungeon'
        game.player.hp = game.player.max_hp / 2
        before_hp = game.player.hp
        game.commands.submit(UseConsumable()); app.tick()
        assert game.player.hp > before_hp and scriptfall.player.potion_count() == 0
        for _ in range(10):
            runtime.update(); app.tick()
            assert not runtime.last_error, runtime.last_error
        game.player.hp = 0  # declared lethal fixture, not a natural defeat
        app.tick()
        assert game.world.kind == 'town'
        assert [b.pieces for b in scriptfall.player.active_set_bonuses()] == [2, 3, 4]
        result = dict(set_id=set_id, class_id=definition.class_id, ticks=tick+1, completed_runs=game.world.completed_runs,
            acquired_piece_ids=sorted(pieces), enhancement=enhanced.enhancement_level,
            enhancement_gold=spent, saved_gold=app.state.gold, save_reload=True,
            thresholds_before=[2, 3], thresholds_after_removal=[2],
            validation_set_weight=100, natural_piece_choice=True,
            sold_price=sold_price, potion_bought_used=True, second_dungeon=True,
            death_return_thresholds=[2, 3, 4],
            rewards=dict(rewards))
        app.close(); return result


def main():
    results = [scenario(id) for id in EQUIPMENT_SETS]
    assert results[0] == scenario('stormforged')
    path = Path('build/validation/economy/integrated-scenarios.json'); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(scenarios=results, exact_warrior_replay=True), indent=2)+'\n')
    print(path.read_text())


if __name__ == '__main__': main()
