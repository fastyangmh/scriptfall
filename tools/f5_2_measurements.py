"""F5.2 initialized public-runtime combat and deterministic reward facts.

Uses temporary scripts and no player saves. These are automated fixtures, not
human balance validation or natural progression. Runtime budgets are unchanged.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import scriptfall
from scriptfall.game.commands import EnterDungeon
from scriptfall.game.dungeon.events import DANGEROUS_EVENTS, reward
from scriptfall.game.items.models import ItemInstance
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime

CLASSES = ('warrior', 'ranger', 'mage', 'rogue', 'martial_artist', 'summoner')
SOURCE = '''from scriptfall import player, world

def update():
    for event in world.dungeon_events():
        if event.effect == EFFECT and event.state == "available" and world.can_interact(event):
            player.choose_event(event, "accept")
            return
    enemy = world.nearest_enemy()
    if enemy:
        if CLASS == "summoner" and not player.minions() and player.skill_ready("summon_guard"):
            player.cast("summon_guard")
            return
        player.attack(enemy)
'''


def combat(class_id, effect, directory):
    # Natural seeded marker, ordinary monsters cleared as a declared isolated fixture.
    game = Simulation(class_id, start='town', seed=123, progression=Progression(20))
    theme = 'infernal_crypt' if CLASSES.index(class_id) % 2 else 'ashen_catacombs'
    for seed in range(100):
        game.player.x, game.player.y = game.world.town()
        game._command(EnterDungeon(seed=seed, tier=3, theme=theme))
        obj = next((o for o in game.world.objects.values() if o.effect == effect), None)
        if obj:
            break
    assert obj, 'Seed window contains no requested room'
    game.enemies.clear()
    game.player.x, game.player.y = game.world.terrain.center(obj.cell)
    game.world.discover((game.player.x, game.player.y))
    scriptfall.bind(game)
    path = Path(directory) / f'{class_id}_{effect}.py'
    path.write_text(SOURCE.replace('EFFECT', repr(effect)).replace('CLASS', repr(class_id)))
    runtime = ScriptRuntime(path, game.logs.append)
    damage_taken = damage_dealt = minion_damage = 0
    seen = 0
    for tick in range(12000):
        if tick % 6 == 0:
            runtime.update(game.ticks)
        game.tick()
        for event in game.events.views():
            if event.id <= seen:
                continue
            seen = event.id
            if event.type == 'player_damaged':
                damage_taken += event.data['amount']
            elif event.type == 'enemy_damaged':
                damage_dealt += event.data['amount']
                if event.source_id and event.source_id <= -100:
                    minion_damage += event.data['amount']
        if obj.state in ('completed', 'failed') or game.world.kind == 'town' or runtime.last_error:
            break
    assert not runtime.last_error, runtime.last_error
    assert obj.state == 'completed', (class_id, effect, obj.state, list(game.logs)[-10:])
    return dict(class_id=class_id, effect=effect, seed=seed, theme=theme, tier=3,
                fixture='level 20, bare starter rank-one build, ordinary enemies cleared',
                ticks=tick + 1, state=obj.state, damage_taken=round(damage_taken, 3),
                damage_dealt=round(damage_dealt, 3), minion_damage=round(minion_damage, 3),
                completions=game.events.count('dungeon_event_completed'),
                deaths=game.events.count('player_died'), script_error=runtime.last_error)


def rewards():
    results = []
    for tier, challenge in ((1, 0), (3, 0), (7, 0), (10, 0), (7, 15)):
        for effect in DANGEROUS_EVENTS:
            game = Simulation(start='town', seed=123, progression=Progression(40))
            counts, rarities, levels = [], Counter(), []
            for seed in range(100):
                game.world.enter(seed, game.dungeon_config, tier, challenge=challenge)
                obj = next(o for o in game.world.objects.values() if o.kind == 'event')
                obj.effect, obj.name = effect, effect
                game.items.ground.clear()
                reward(game, obj, 'elite', 2 if effect == 'elite_hunt' else 3)
                items = [g.item for g in game.items.ground.values() if isinstance(g.item, ItemInstance)]
                counts.append(len(items))
                rarities.update(i.rarity.value for i in items)
                levels.extend(i.item_level for i in items)
            results.append(dict(tier=tier, challenge=challenge, effect=effect, samples=100,
                                equipment_min=min(counts), equipment_max=max(counts),
                                equipment_mean=sum(counts)/100, no_equipment=counts.count(0),
                                rarities=dict(rarities), item_levels=[min(levels), max(levels)],
                                guaranteed_gold=10*tier,
                                excludes='ordinary monster XP, Gold, materials and equipment'))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/validation/batch-f5-2/measurements.json'))
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError('Refusing to overwrite an existing measurement receipt')
    with TemporaryDirectory(prefix='scriptfall-f5-2-') as directory:
        scenarios = [combat(cls, effect, directory) for cls in CLASSES for effect in DANGEROUS_EVENTS]
    result = dict(combat=scenarios, rewards=rewards(), human_validated=False)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
    print(f'{len(scenarios)} public-runtime combat fixtures; 1,000 completion reward samples passed')


if __name__ == '__main__':
    main()
