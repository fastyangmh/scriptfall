"""Translate manual intentions into the same commands as the Python API."""
from scriptfall.game.commands import Attack, CastSkill, DropItem, EquipItem, Move, MoveTo, PickupItem, UnequipItem, Interact, EnterDungeon
from scriptfall.game.models import Snapshot
from math import hypot
from scriptfall.game.skills import Targeting
from scriptfall.game.items.models import ItemView
from scriptfall.game.items.slots import EquipmentSlot

from scriptfall.ui.bindings import KEYMAP


def gameplay_action(action: str):
    if action == 'use_health_potion':
        from scriptfall.game.commands import UseConsumable
        return UseConsumable('health_potion')
    raise ValueError('unknown gameplay action')


def minion_order(state, action, pointer=None):
    from scriptfall.game.commands import FocusMinions, RegroupMinions
    if action == 'regroup_minions':
        return RegroupMinions()
    target = pointer_target(state, pointer) if pointer is not None else None
    return FocusMinions(target.id if target else -2147483648)


def evade_direction(position, pointer):
    """Pointer is an explicit world-space direction, never an auto-target."""
    from scriptfall.game.commands import Evade
    return Evade(pointer[0] - position[0], pointer[1] - position[1]) if pointer is not None else Evade(0, 0)


def movement(left: bool, right: bool, up: bool, down: bool) -> Move:
    return Move(int(right) - int(left), int(down) - int(up))


def click(state: Snapshot, x: float, y: float, tier: int | None = None, theme: str = 'ashen_catacombs', challenge: int = 0) -> Attack | PickupItem | Interact | MoveTo | EnterDungeon:
    enemy = pointer_target(state, (x, y))
    if enemy:
        return Attack(enemy.id)
    candidates = [item for item in eligible_loot(state, within_range=False)
                  if hypot(item.position[0] - x, item.position[1] - y) <= 8]
    loot = min(candidates, key=lambda item: (hypot(item.position[0] - x, item.position[1] - y),
               isinstance(item, ItemView), item.id), default=None)
    if loot:
        if hypot(loot.position[0] - state.player.position[0], loot.position[1] - state.player.position[1]) <= state.pickup_range:
            return PickupItem(loot.id)
        return MoveTo(*loot.position)
    obj = min(state.objects, key=lambda o: hypot(o.position[0] - x, o.position[1] - y), default=None)
    if obj and hypot(obj.position[0] - x, obj.position[1] - y) <= 9:
        if obj.kind == 'npc' and hypot(obj.position[0] - state.player.position[0], obj.position[1] - state.player.position[1]) > state.interaction_range:
            return MoveTo(*obj.position)
        if obj.kind == 'entrance' and tier is not None:
            return EnterDungeon(tier=7 if challenge else tier, theme=theme, challenge=challenge)
        return Interact(obj.id)
    return MoveTo(x, y)


def skill_slot(state: Snapshot, slot: int,
               aim: tuple[float, float] | None = None, *,
               pointer: tuple[float, float] | None = None) -> CastSkill | None:
    """Four active slots cast; empty/passive slots have no command."""
    selected = next((s for s in state.skills if s.slot == slot), None)
    if selected is None or selected.category == 'passive':
        return None
    skill = selected.definition
    if skill.targeting in (Targeting.AROUND_PLAYER, Targeting.SELF):
        return CastSkill(skill.id, target_self=aim is not None and Targeting.SELF in skill.alternate_targeting)
    if aim is not None:
        if skill.targeting == Targeting.DIRECTION:
            return CastSkill(skill.id, direction=(aim[0] - state.player.position[0],
                                                 aim[1] - state.player.position[1]))
        if skill.targeting == Targeting.POSITION or Targeting.POSITION in skill.alternate_targeting:
            return CastSkill(skill.id, position=aim)
    enemy = manual_target(state, pointer if pointer is not None else aim)
    return CastSkill(skill.id, target_id=enemy.id if enemy else None)


def pointer_target(state: Snapshot, aim: tuple[float, float]):
    return min((e for e in state.enemies if e.hp > 0 and
                hypot(e.position[0] - aim[0], e.position[1] - aim[1]) <= 12),
               key=lambda e: (hypot(e.position[0] - aim[0], e.position[1] - aim[1]), e.id), default=None)


def manual_target(state: Snapshot, aim=None):
    # The target ring is feedback, not a targeting lock. A pointer hit is explicit;
    # nearest fallback is allowed only when the pointer hits no live enemy.
    indicated = pointer_target(state, aim) if aim is not None else None
    return indicated or min((e for e in state.enemies if e.hp > 0),
        key=lambda e: (hypot(e.position[0] - state.player.position[0],
                            e.position[1] - state.player.position[1]), e.id), default=None)


def eligible_loot(state: Snapshot, *, within_range=True):
    from scriptfall.game.items.currency import GoldView
    from scriptfall.game.items.materials import MaterialView, MAX_MATERIAL
    from scriptfall.game.economy import MAX_GOLD
    from scriptfall.game.dungeon.maps import TileMap
    from scriptfall.game.dungeon.world import PERCEPTION_RANGE
    if state.player.hp <= 0:
        return []
    balances = dict(state.materials)
    view = state.map_view
    terrain = TileMap(view.width, view.height, view.tile_size, view.tiles) if view else None
    result = []
    for item in state.ground_items:
        if not state.loot_filter.allows(item):
            continue
        if not item.position or hypot(item.position[0] - state.player.position[0],
                                     item.position[1] - state.player.position[1]) > (state.pickup_range if within_range else PERCEPTION_RANGE):
            continue
        if terrain and not terrain.line_clear(terrain.cell(*state.player.position),
                                               terrain.cell(*item.position), view.closed_doors):
            continue
        if isinstance(item, GoldView):
            eligible = state.gold + item.amount <= MAX_GOLD
        elif isinstance(item, MaterialView):
            eligible = balances.get(item.material_id, 0) + item.quantity <= MAX_MATERIAL
        else:
            eligible = len(state.inventory) < state.inventory_capacity
        if eligible:
            result.append(item)
    return result


def pickup_nearest(state: Snapshot) -> PickupItem | None:
    item = min(eligible_loot(state), key=lambda i: (
        hypot(i.position[0] - state.player.position[0], i.position[1] - state.player.position[1]),
        isinstance(i, ItemView), i.id), default=None)
    return PickupItem(item.id) if item else None


def equip_selected(item: ItemView, slot: EquipmentSlot | None = None) -> EquipItem:
    return EquipItem(item.id, slot)


def drop_selected(item: ItemView) -> DropItem:
    return DropItem(item.id)


def unequip_selected(slot: EquipmentSlot) -> UnequipItem:
    return UnequipItem(slot)


def interact_nearest(state: Snapshot, tier: int | None = None, theme: str = 'ashen_catacombs', challenge: int = 0) -> Interact | EnterDungeon | None:
    objects = [o for o in state.objects if o.state not in ('open', 'used')]
    obj = min(objects, key=lambda o: hypot(o.position[0] - state.player.position[0],
              o.position[1] - state.player.position[1]), default=None)
    return EnterDungeon(tier=7 if challenge else tier, theme=theme, challenge=challenge) if obj and obj.kind == 'entrance' and tier is not None else Interact(obj.id) if obj else None


def nearby_object(state):
    """Mirror factual proximity/geometry for hints; domain still authorizes use."""
    from math import dist
    from scriptfall.game.dungeon.maps import TileMap
    from scriptfall.game.dungeon.world import PERCEPTION_RANGE
    if state.player.hp <= 0:
        return None
    obj = min((o for o in state.objects if o.state not in ('open', 'used')),
              key=lambda o: dist(o.position, state.player.position), default=None)
    if obj is None or dist(obj.position, state.player.position) > state.interaction_range:
        return None
    view = state.map_view
    if view:
        terrain = TileMap(view.width, view.height, view.tile_size, view.tiles)
        cell = terrain.cell(*obj.position)
        closed = view.closed_doors - {cell} if obj.kind == 'door' else view.closed_doors
        if not terrain.line_clear(terrain.cell(*state.player.position), cell, closed):
            return None
    return obj


def interaction_prompt(state, keymap=KEYMAP):
    obj = nearby_object(state)
    if obj is None:
        return ''
    if obj.kind == 'exit' and obj.state == 'locked':
        return state.objective.next_action if state.objective else 'Boss defeat unlocks exit'
    suffix = ': reset DPS' if obj.id == 'town:dummy' else ''
    return f'[{keymap.label("interact")}] {obj.name}{suffix}'
