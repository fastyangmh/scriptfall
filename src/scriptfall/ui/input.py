"""Translate manual intentions into the same commands as the Python API."""
from dataclasses import dataclass
from scriptfall.game.commands import Attack, CastSkill, DropItem, EquipItem, Move, PickupItem, UnequipItem, Interact, EnterDungeon
from scriptfall.game.models import Snapshot
from scriptfall.game.geometry import ring_aim_points
from math import hypot
from scriptfall.game.skills import Targeting
from scriptfall.game.items.models import ItemView
from scriptfall.game.items.slots import EquipmentSlot

from scriptfall.ui.bindings import KEYMAP


def gameplay_action(action: str):
    if action == 'use_health_potion':
        from scriptfall.game.commands import UseConsumable
        return UseConsumable('health_potion')
    if action == 'return_to_town':
        from scriptfall.game.commands import ReturnToTown
        return ReturnToTown()
    raise ValueError('unknown gameplay action')


def movement(left: bool, right: bool, up: bool, down: bool) -> Move:
    return Move(int(right) - int(left), int(down) - int(up))


def target_candidates(state: Snapshot):
    """Visible living enemies, ordered deterministically without game mutation."""
    from scriptfall.game.dungeon.maps import TileMap
    from scriptfall.game.dungeon.world import PERCEPTION_RANGE
    if state.player.hp <= 0:
        return ()
    view = state.map_view
    terrain = TileMap(view.width, view.height, view.tile_size, view.tiles) if view else None
    origin = state.player.position

    def visible(enemy):
        return enemy.hp > 0 and (terrain is None or (
            hypot(enemy.position[0] - origin[0], enemy.position[1] - origin[1]) <= PERCEPTION_RANGE
            and terrain.line_clear(terrain.cell(*origin), terrain.cell(*enemy.position), view.closed_doors)))

    return tuple(sorted((enemy for enemy in state.enemies if visible(enemy)),
                        key=lambda enemy: (hypot(enemy.position[0] - origin[0],
                                                  enemy.position[1] - origin[1]), enemy.id)))


def _ring_shortcut(state, skill, target):
    from scriptfall.game.dungeon.maps import Tile, TileMap
    from scriptfall.game.dungeon.world import visible_ground_placement
    origin = state.player.position
    view = state.map_view
    terrain = None
    if view:
        known_tiles = tuple(tuple(tile or Tile.WALL for tile in row) for row in view.tiles)
        terrain = TileMap(view.width, view.height, view.tile_size, known_tiles)
    for point in ring_aim_points(origin, target.position, skill.range, skill.area_of_effect,
                                 skill.inner_radius_ratio, view.tile_size if view else None):
        x, y = point
        if view:
            if not visible_ground_placement(terrain, origin, point, view.discovered, view.closed_doors):
                continue
        elif not (8 <= x <= state.width - 8 and 8 <= y <= state.height - 8):
            continue
        return CastSkill(skill.id, position=point)
    return None


@dataclass
class ManualCombat:
    """Host-owned keyboard target/facing state; never changes domain data.

    An explicit pointer supplies aim only for that action. Keyboard direction
    skills use held movement, selected target, then last facing; ground skills
    aim at a selected target or along movement/last facing. Ground rings place
    the selected target inside their band. Evade uses movement/last facing. Target locks survive pointer movement, not lost sight.
    """
    selected_id: int | None = None
    facing: tuple[float, float] = (1.0, 0.0)
    move_direction: tuple[float, float] = (0.0, 0.0)
    aim_distance: float = 64.0

    def update_movement(self, command: Move) -> None:
        length = hypot(command.dx, command.dy)
        self.move_direction = (command.dx / length, command.dy / length) if length else (0.0, 0.0)
        if length:
            self.facing = self.move_direction

    def reconcile(self, state: Snapshot):
        target = next((enemy for enemy in target_candidates(state) if enemy.id == self.selected_id), None)
        if target is None:
            self.selected_id = None
        return target

    def select(self, state: Snapshot, target_id: int | None):
        self.selected_id = target_id
        return self.reconcile(state)

    def cycle(self, state: Snapshot, reverse: bool = False):
        candidates = target_candidates(state)
        if not candidates:
            self.selected_id = None
            return None
        ids = tuple(enemy.id for enemy in candidates)
        if self.selected_id in ids:
            index = (ids.index(self.selected_id) + (-1 if reverse else 1)) % len(ids)
        else:
            index = -1 if reverse else 0
        target = candidates[index]
        self.selected_id = target.id
        return target

    def target(self, state: Snapshot):
        target = self.reconcile(state)
        if target is None:
            target = next(iter(target_candidates(state)), None)
            self.selected_id = target.id if target else None
        return target

    def attack(self, state: Snapshot) -> Attack | None:
        target = self.target(state)
        return Attack(target.id, pursue=False) if target else None

    def adjust_aim(self, steps: int) -> float:
        self.aim_distance = max(16.0, min(112.0, self.aim_distance + 16 * steps))
        return self.aim_distance

    def aim_point(self, state: Snapshot, reach: float | None = None) -> tuple[float, float]:
        direction = self.move_direction if any(self.move_direction) else self.facing
        distance = self.aim_distance if reach is None else min(reach, self.aim_distance)
        return (state.player.position[0] + direction[0] * distance,
                state.player.position[1] + direction[1] * distance)

    def skill(self, state: Snapshot, slot: int, *, pointer=None) -> CastSkill | None:
        selected = next((skill for skill in state.skills if skill.slot == slot), None)
        if selected is None or selected.category == 'passive':
            return None
        definition = selected.definition
        if pointer is not None:
            command = skill_slot(state, slot, aim=pointer, pointer=pointer)
            if command and command.target_id is not None:
                self.select(state, command.target_id)
            return command
        target = self.reconcile(state)
        if definition.targeting in (Targeting.SELF, Targeting.AROUND_PLAYER):
            return CastSkill(definition.id)
        if definition.targeting == Targeting.POSITION:
            if target and definition.inner_radius_ratio:
                return _ring_shortcut(state, selected.effective_definition or definition, target)
            return CastSkill(definition.id, position=target.position if target else self.aim_point(state, definition.range))
        if definition.targeting == Targeting.DIRECTION:
            if any(self.move_direction):
                return CastSkill(definition.id, direction=self.move_direction)
            if target:
                return CastSkill(definition.id, target_id=target.id)
            return CastSkill(definition.id, direction=self.facing)
        target = self.target(state)
        return CastSkill(definition.id, target_id=target.id if target else None)

    def evade(self):
        from scriptfall.game.commands import Evade
        return Evade(*(self.move_direction if any(self.move_direction) else self.facing))

    def order(self, state: Snapshot, action: str):
        from scriptfall.game.commands import FocusMinions, RegroupMinions
        if action == 'regroup_minions':
            return RegroupMinions()
        target = self.target(state)
        return FocusMinions(target.id if target else -2147483648)


def click(state: Snapshot, x: float, y: float, tier: int | None = None, theme: str = 'ashen_catacombs', challenge: int = 0) -> Attack | PickupItem | Interact | EnterDungeon | None:
    """Select/act in place; authoritative range failures never become walking."""
    enemy = pointer_target(state, (x, y))
    if enemy:
        return Attack(enemy.id, pursue=False)
    candidates = [item for item in eligible_loot(state, within_range=False, require_capacity=False)
                  if hypot(item.position[0] - x, item.position[1] - y) <= 8]
    loot = min(candidates, key=lambda item: (hypot(item.position[0] - x, item.position[1] - y),
               isinstance(item, ItemView), item.id), default=None)
    if loot:
        return PickupItem(loot.id)
    obj = min(state.objects, key=lambda o: hypot(o.position[0] - x, o.position[1] - y), default=None)
    if obj and hypot(obj.position[0] - x, obj.position[1] - y) <= 9:
        if obj.kind == 'entrance' and tier is not None:
            return EnterDungeon(tier=7 if challenge else tier, theme=theme, challenge=challenge)
        return Interact(obj.id)
    return None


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
    return min((e for e in target_candidates(state) if
                hypot(e.position[0] - aim[0], e.position[1] - aim[1]) <= 12),
               key=lambda e: (hypot(e.position[0] - aim[0], e.position[1] - aim[1]), e.id), default=None)


def manual_target(state: Snapshot, aim=None):
    # The target ring is feedback, not a targeting lock. A pointer hit is explicit;
    # nearest fallback is allowed only when the pointer hits no live enemy.
    indicated = pointer_target(state, aim) if aim is not None else None
    return indicated or next(iter(target_candidates(state)), None)


def eligible_loot(state: Snapshot, *, within_range=True, require_capacity=True):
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
        if eligible or not require_capacity:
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
    obj = nearby_object(state)
    return EnterDungeon(tier=7 if challenge else tier, theme=theme, challenge=challenge) if obj and obj.kind == 'entrance' and tier is not None else Interact(obj.id) if obj else None


def nearby_object(state):
    """Choose the nearest in-range object with clear interaction geometry.

    Discovered objects can remain visible in the snapshot behind walls. Skip
    those candidates before choosing the shared HUD, keyboard and event target;
    locked exits still qualify so their objective requirement remains readable.
    The resulting command is independently validated by the simulation.
    """
    from math import dist
    from scriptfall.game.dungeon.maps import TileMap
    if state.player.hp <= 0:
        return None
    view = state.map_view
    terrain = TileMap(view.width, view.height, view.tile_size, view.tiles) if view else None
    candidates = sorted((obj for obj in state.objects if obj.state not in ('open', 'used')
                         and dist(obj.position, state.player.position) <= state.interaction_range),
                        key=lambda obj: dist(obj.position, state.player.position))
    for obj in candidates:
        if terrain is None:
            return obj
        cell = terrain.cell(*obj.position)
        closed = view.closed_doors - {cell} if obj.kind == 'door' else view.closed_doors
        if terrain.line_clear(terrain.cell(*state.player.position), cell, closed):
            return obj
    return None


def interaction_prompt(state, keymap=KEYMAP):
    obj = nearby_object(state)
    if obj is None:
        return ''
    if obj.kind == 'exit' and obj.state == 'locked':
        return state.objective.next_action if state.objective else 'Boss defeat unlocks exit'
    suffix = ': reset DPS' if obj.id == 'town:dummy' else ''
    return f'[{keymap.label("interact")}] {obj.name}{suffix}'
