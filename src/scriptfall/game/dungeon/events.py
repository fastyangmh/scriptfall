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
    'elite_hunt': DungeonEventDefinition('elite_hunt', 'Elite Hunt',
        'Optional: fight an armored frontline and ranged pressure; clear both for 10 Gold/tier and 2 elite loot rolls.', 'Start hunt'),
    'trial_chamber': DungeonEventDefinition('trial_chamber', 'Trial Chamber',
        'Optional: stay in this room and clear 2 waves of 2 enemies for 10 Gold/tier and 3 elite loot rolls; leaving fails.', 'Start chamber'),
})

DANGEROUS_EVENTS = ('elite_hunt', 'trial_chamber')
LEGACY_EVENTS = ('blood_altar', 'cursed_cache', 'gold_wager')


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
            additions.append(ObjectPlacement('event', cell, rng.choice(LEGACY_EVENTS)))
            occupied.add(cell)
    layout = replace(layout, objects=layout.objects + tuple(additions))
    # One independent 40% roll, at most one dangerous room; no geometry edits.
    rng = Random(layout.seed ^ 0xF502 ^ (layout.tier << 16) ^ (layout.challenge << 24))
    if rng.random() >= .4:
        return layout
    rng.shuffle(rooms)
    event_rooms = {r.id for r in rooms for o in layout.objects
                   if o.kind == 'event' and r.contains(o.cell)}
    for room in rooms:
        if room.id in event_rooms:
            continue
        cells = [(x, y) for y in range(room.y + 1, room.y + room.height - 1)
                 for x in range(room.x + 1, room.x + room.width - 1)
                 if (x, y) not in occupied and layout.terrain.can_stand(*layout.terrain.center((x, y)), frozenset())]
        if len(cells) >= 4:
            obj = ObjectPlacement('event', rng.choice(cells), rng.choice(DANGEROUS_EVENTS))
            return replace(layout, objects=layout.objects + (obj,))
    return layout


def event_rng(game, obj, purpose='content'):
    # Avoid Python's process-dependent hash and keep combat/loot RNG untouched.
    layout = game.world.layout
    key = f'{layout.seed}:{layout.tier}:{layout.challenge}:{obj.cell}:{obj.effect}:F5.1'
    if obj.effect in DANGEROUS_EVENTS:
        key = f'{layout.seed}:{layout.tier}:{layout.challenge}:{obj.cell}:{obj.effect}:F5.2:{purpose}'
        if purpose.startswith('reward'):
            key += f':{game.world.run}:{game.loot_namespace}'
    return Random(int.from_bytes(sha256(key.encode()).digest(), 'big'))


def reward(game, obj, profile, rolls):
    from scriptfall.game.difficulty import DUNGEON_TIERS, progression_loot
    layout = game.world.layout
    table, _ = game.loot_profiles[profile]
    level = DUNGEON_TIERS[layout.tier].monster_levels[1] + 2 * layout.challenge
    game.items.drop_from_table(progression_loot(table, level), rolls,
                               game.world.terrain.center(obj.cell), obj.name,
                               rng=event_rng(game, obj, 'reward') if obj.effect in DANGEROUS_EVENTS else None)
    if obj.effect in DANGEROUS_EVENTS:
        from scriptfall.game.items.currency import Gold
        from uuid import UUID
        rng = event_rng(game, obj, 'reward_gold')
        game.items.place(Gold(str(UUID(int=rng.getrandbits(128), version=4)), 10 * layout.tier),
                         game.world.terrain.center(obj.cell))


def choose_event(game, obj, choice):
    from scriptfall.game.combat.effects import StatusEffect
    from scriptfall.game.stats import StatModifier
    if game.world.kind != 'dungeon' or game.world.layout is None or obj.kind != 'event':
        raise ValueError('not a dungeon event')
    if obj.state not in ('unused', 'available'):
        raise ValueError('event already decided')
    if choice not in ('accept', 'leave'):
        raise ValueError('event choice must be accept or leave')
    if choice == 'leave':
        obj.state = 'expired' if obj.effect in DANGEROUS_EVENTS else 'used'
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
    elif obj.effect in DANGEROUS_EVENTS:
        guardians = prepare_guardians(game, obj, wave=1)
        game.enemies.extend(guardians)
        obj.guardian_ids = tuple(e.id for e in guardians)
        obj.wave = 1
        outcome = 'ambush'
        details['wave'] = 1
    elif obj.effect == 'cursed_cache':
        guardians = prepare_guardians(game, obj)
        game.enemies.extend(guardians)
        obj.guardian_ids = tuple(e.id for e in guardians)
        outcome = 'ambush'
    else:
        raise ValueError('unknown dungeon event')
    obj.state = 'active' if outcome == 'ambush' else 'used'
    if outcome == 'ambush':
        visible_ids = {enemy.id for enemy in game._visible_enemies()}
        details.update(guardian_count=len(obj.guardian_ids),
                       guardian_ids=tuple(id for id in obj.guardian_ids if id in visible_ids))
    game.emit('dungeon_event_started', 0, obj.id, event_id=obj.effect, outcome=outcome, **details)
    game.logs.append(f'[Event] {obj.name}: {outcome}')
    if obj.state == 'used':
        game.emit('dungeon_event_completed', 0, obj.id, event_id=obj.effect, outcome=outcome)


def prepare_guardians(game, obj, wave=0):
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
    count = 2 if obj.effect in DANGEROUS_EVENTS else 3
    if len(cells) < count:
        raise ValueError('not enough room for guardians')
    rng = event_rng(game, obj)
    level = DUNGEON_TIERS[layout.tier].monster_levels[1] + 2 * layout.challenge
    pool = DUNGEON_THEMES[layout.theme].monster_pool
    if obj.effect in DANGEROUS_EVENTS:
        infernal = DUNGEON_THEMES[layout.theme].boss_id == 'ash_tyrant'
        if obj.effect == 'elite_hunt':
            members = (('bone_knight', 'armored'), ('pyromancer', 'fire_enchanted')) if infernal else (
                ('crypt_mauler', 'armored'), ('skeleton_archer', 'fast'))
        elif wave == 1:
            members = (('bone_knight', ''), ('pyromancer', '')) if infernal else (
                ('zombie', ''), ('skeleton_archer', ''))
        else:
            members = (('hellhound', 'fast'), ('wraith', '')) if infernal else (
                ('fallen', 'fast'), ('cultist', ''))
    else:
        members = tuple((rng.choice(pool), '') for _ in range(count))
    from scriptfall.game.dungeon.mutators import apply_enemy, prepare_layout
    placements = tuple(MonsterPlacement(monster, cell,
        room.id, elite=elite, level=level, tier=layout.tier, challenge=layout.challenge)
        for (monster, elite), cell in zip(members, cells[:count]))
    from dataclasses import replace
    prepared = prepare_layout(replace(layout, monsters=placements), game.world.mutator_ids)
    return [apply_enemy(spawn_monster(game.next_enemy_id(), m, terrain), game.world.mutator_ids) for m in prepared.monsters]


def fail_event(game, obj, reason):
    """No completion reward; ordinary drops already earned remain on the ground."""
    obj.state = 'failed'
    ids = set(obj.guardian_ids)
    game.enemies[:] = [e for e in game.enemies if e.id not in ids or e.hp <= 0]
    game.prune_enemy_bookkeeping()
    game.emit('dungeon_event_failed', 0, obj.id, event_id=obj.effect, reason=reason)
    game.logs.append(f'[Event] {obj.name} failed: {reason}; no completion reward')


def expire_encounters(game, reason):
    for obj in game.world.objects.values():
        if obj.effect in DANGEROUS_EVENTS and obj.state == 'active':
            fail_event(game, obj, reason)


def update_events(game):
    if game.world.kind != 'dungeon':
        return
    if game.player.hp <= 0:
        expire_encounters(game, 'player died')
        return
    enemies = {e.id: e for e in game.enemies}
    for obj in game.world.objects.values():
        if obj.kind != 'event' or obj.state != 'active':
            continue
        if obj.effect == 'trial_chamber':
            room = next(r for r in game.world.layout.rooms if r.contains(obj.cell))
            if not room.contains(game.world.terrain.cell(game.player.x, game.player.y)):
                fail_event(game, obj, 'left chamber room')
                continue
        # Missing enemies are never evidence of a kill.
        if obj.effect in DANGEROUS_EVENTS and any(id not in enemies for id in obj.guardian_ids):
            fail_event(game, obj, 'encounter enemies unavailable')
            continue
        if any(enemies[id].hp > 0 for id in obj.guardian_ids if id in enemies):
            continue
        if obj.effect == 'trial_chamber' and obj.wave == 1:
            try:
                guardians = prepare_guardians(game, obj, wave=2)
            except ValueError:
                fail_event(game, obj, 'second wave space unavailable')
                continue
            game.enemies.extend(guardians)
            obj.guardian_ids = tuple(e.id for e in guardians)
            obj.wave = 2
            game.emit('dungeon_event_wave', 0, obj.id, event_id=obj.effect, wave=2)
            game.logs.append('[Event] Trial Chamber: wave 2 of 2')
            continue
        obj.state = 'completed' if obj.effect in DANGEROUS_EVENTS else 'used'
        reward(game, obj, 'elite', 2 if obj.effect == 'elite_hunt' else 3)
        game.emit('dungeon_event_completed', 0, obj.id, event_id=obj.effect, outcome='guardians_defeated')
        game.logs.append(f'[Event] {obj.name} cleared; completion reward released')
