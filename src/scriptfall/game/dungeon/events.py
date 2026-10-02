"""Optional seeded encounters; decisions and rewards run on the simulation thread."""
from dataclasses import dataclass, replace
from hashlib import sha256
from math import ceil, dist
from random import Random
from types import MappingProxyType


@dataclass(frozen=True)
class DungeonEventDefinition:
    id: str
    name: str
    description: str
    accept_label: str


DUNGEON_EVENTS = MappingProxyType({
    'blood_altar': DungeonEventDefinition('blood_altar', 'Blood Altar',
        'Pay 25% max HP; gain +20% attack for 20s and 2 loot rolls.', 'Offer blood'),
    'cursed_cache': DungeonEventDefinition('cursed_cache', 'Cursed Cache',
        'Fight 3 guardians; defeat all for 3 elite loot rolls.', 'Break seal'),
    'gold_wager': DungeonEventDefinition('gold_wager', 'Forgotten Wager',
        'Pay 20 Gold per tier; 50% chance to receive triple the stake.', 'Wager Gold'),
})


def add_events(layout):
    """Separate RNG and append-only placement preserve the existing dungeon."""
    from scriptfall.game.dungeon.generation import ObjectPlacement
    rng = Random(layout.seed ^ 0xF501 ^ (layout.tier << 16))
    rooms = [r for r in layout.rooms if r.id not in (layout.start_room, layout.boss_room)]
    rng.shuffle(rooms)
    occupied = {o.cell for o in layout.objects} | {m.cell for m in layout.monsters}
    additions = []
    for room in rooms[:rng.randint(1, 2)]:
        cells = [(x, y) for y in range(room.y + 1, room.y + room.height - 1)
                 for x in range(room.x + 1, room.x + room.width - 1)
                 if (x, y) not in occupied and layout.terrain.can_stand(*layout.terrain.center((x, y)), frozenset())]
        if cells:
            cell = rng.choice(cells)
            additions.append(ObjectPlacement('event', cell, rng.choice(tuple(DUNGEON_EVENTS))))
            occupied.add(cell)
    return replace(layout, objects=layout.objects + tuple(additions))


def event_rng(game, obj):
    # Avoid Python's process-dependent hash and keep combat/loot RNG untouched.
    layout = game.world.layout
    key = f'{layout.seed}:{layout.tier}:{layout.challenge}:{obj.cell}:{obj.effect}:F5.1'
    return Random(int.from_bytes(sha256(key.encode()).digest(), 'big'))


def reward(game, obj, profile, rolls):
    from scriptfall.game.difficulty import DUNGEON_TIERS, progression_loot
    layout = game.world.layout
    table, _ = game.loot_profiles[profile]
    level = DUNGEON_TIERS[layout.tier].monster_levels[1] + 2 * layout.challenge
    game.items.drop_from_table(progression_loot(table, level), rolls,
                               game.world.terrain.center(obj.cell), obj.name)


def choose_event(game, obj, choice):
    from scriptfall.game.combat.effects import StatusEffect
    from scriptfall.game.stats import StatModifier
    if game.world.kind != 'dungeon' or game.world.layout is None or obj.kind != 'event':
        raise ValueError('not a dungeon event')
    if obj.state != 'unused':
        raise ValueError('event already decided')
    if choice not in ('accept', 'leave'):
        raise ValueError('event choice must be accept or leave')
    if choice == 'leave':
        obj.state = 'used'
        game.emit('dungeon_event_declined', 0, obj.id, event_id=obj.effect)
        game.logs.append(f'[Event] Left {obj.name}')
        return
    outcome = 'rewarded'
    details = {}
    if obj.effect == 'blood_altar':
        cost = ceil(game.player.max_hp * .25)
        if game.player.hp <= cost:
            raise ValueError(f'Blood Altar requires more than {cost} HP')
        game.player.hp -= cost
        game.player.effects[:] = [e for e in game.player.effects if e.id != 'blood_altar_power']
        game.player.effects.append(StatusEffect('blood_altar_power', 20, obj.id, 20, 1,
            (StatModifier('attack_power', percent=.20),)))
        game.sync_effect_stats()
        reward(game, obj, 'chest', 2)
        details['health_cost'] = cost
    elif obj.effect == 'gold_wager':
        cost = 20 * game.world.layout.tier
        won = event_rng(game, obj).random() < .5
        wallet = game.economy.wallet
        if wallet.gold < cost:
            raise ValueError(f'Wager requires {cost} Gold')
        from scriptfall.game.economy import MAX_GOLD
        if won and wallet.gold + 2 * cost > MAX_GOLD:
            raise ValueError('Gold reward would exceed balance limit')
        wallet.spend(cost)
        if won:
            wallet.gain(3 * cost)
        outcome = 'won' if won else 'lost'
        details.update(gold_cost=cost, gold_reward=3 * cost if won else 0)
    elif obj.effect == 'cursed_cache':
        guardians = prepare_guardians(game, obj)
        game.enemies.extend(guardians)
        obj.guardian_ids = tuple(e.id for e in guardians)
        outcome = 'ambush'
        details['guardian_ids'] = obj.guardian_ids
    else:
        raise ValueError('unknown dungeon event')
    obj.state = 'active' if outcome == 'ambush' else 'used'
    game.emit('dungeon_event_started', 0, obj.id, event_id=obj.effect, outcome=outcome, **details)
    game.logs.append(f'[Event] {obj.name}: {outcome}')
    if obj.state == 'used':
        game.emit('dungeon_event_completed', 0, obj.id, event_id=obj.effect, outcome=outcome)


def prepare_guardians(game, obj):
    from scriptfall.game.dungeon.generation import MonsterPlacement
    from scriptfall.game.difficulty import DUNGEON_TIERS
    from scriptfall.game.dungeon.themes import DUNGEON_THEMES
    from scriptfall.game.monsters.spawning import spawn_monster
    layout, terrain = game.world.layout, game.world.terrain
    room = next(r for r in layout.rooms if r.contains(obj.cell))
    occupied = {o.cell for o in game.world.objects.values()} | {
        terrain.cell(e.x, e.y) for e in game.enemies if e.hp > 0} | {terrain.cell(game.player.x, game.player.y)}
    cells = [(x, y) for y in range(room.y + 1, room.y + room.height - 1)
             for x in range(room.x + 1, room.x + room.width - 1)
             if (x, y) not in occupied and terrain.can_stand(*terrain.center((x, y)), game.world.closed_doors)]
    cells.sort(key=lambda c: (-dist(terrain.center(c), (game.player.x, game.player.y)), c))
    if len(cells) < 3:
        raise ValueError('not enough room for guardians')
    rng = event_rng(game, obj)
    level = DUNGEON_TIERS[layout.tier].monster_levels[1] + 2 * layout.challenge
    pool = DUNGEON_THEMES[layout.theme].monster_pool
    return [spawn_monster(game.next_enemy_id(), MonsterPlacement(rng.choice(pool), cell,
        room.id, level=level, tier=layout.tier, challenge=layout.challenge), terrain) for cell in cells[:3]]


def update_events(game):
    if game.world.kind != 'dungeon' or game.player.hp <= 0:
        return
    alive = {e.id for e in game.enemies if e.hp > 0}
    for obj in game.world.objects.values():
        if obj.kind == 'event' and obj.state == 'active' and not alive.intersection(obj.guardian_ids):
            reward(game, obj, 'elite', 3)
            obj.state = 'used'
            game.emit('dungeon_event_completed', 0, obj.id, event_id=obj.effect, outcome='guardians_defeated')
            game.logs.append('[Event] Cursed Cache cleared; reward released')
