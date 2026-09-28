"""World/inventory/equipment item transitions on the simulation thread."""
from math import dist
from random import Random
from typing import Callable
from scriptfall.game.commands import DropItem, EquipItem, ItemCommand, PickupItem, UnequipItem
from scriptfall.game.equipment import Equipment
from scriptfall.game.inventory import Inventory, ItemError
from scriptfall.game.items.loot import BASIC_LOOT, LootTable, roll_loot
from scriptfall.game.items.models import GroundItem, ItemInstance, ItemView
from scriptfall.game.items.views import item_view
from scriptfall.game.models import Entity

PICKUP_RANGE = 24


class ItemSystem:
    def __init__(self, rng: Random, log: Callable[[str], None],
                 loot_table: LootTable = BASIC_LOOT, inventory_capacity: int = 30, *,
                 class_id: str | None = None) -> None:
        self.rng, self.log, self.loot_table = rng, log, loot_table
        self.class_id = class_id
        self.inventory = Inventory(inventory_capacity)
        self.equipment = Equipment()
        self.ground: dict[str, GroundItem] = {}
        self._next_ground_id = 1
        self._looted_monsters: set[int] = set()
        self.emit: Callable[..., None] = lambda *args, **kwargs: None

    def ground_views(self) -> tuple[ItemView, ...]:
        return tuple(item_view(g.item, g.position, g.id) for g in self.ground.values())

    def inventory_views(self) -> tuple[ItemView, ...]:
        return tuple(item_view(item) for item in self.inventory.items())

    def place(self, item: ItemInstance, position: tuple[float, float]) -> None:
        if item.id in self.ground:
            raise ItemError('item is already on the ground')
        self.ground[item.id] = GroundItem(self._next_ground_id, item, position)
        self._next_ground_id += 1

    def monster_died(self, monster: Entity, table: LootTable | None = None, rolls: int = 1) -> None:
        if monster.id in self._looted_monsters:
            return
        self._looted_monsters.add(monster.id)
        self.drop_from_table(table or self.loot_table, rolls, (monster.x, monster.y), monster.name)

    def drop_from_table(self, table: LootTable, rolls: int, position: tuple[float, float], source: str) -> None:
        for _ in range(rolls):
            item = roll_loot(table, self.rng, class_id=self.class_id)
            if item:
                self.place(item, position)
                view = item_view(item)
                self.log(f'[Loot] {source} dropped {view.rarity} {view.name} (Item Level {view.item_level})')

    def execute(self, command: ItemCommand, player: Entity) -> None:
        try:
            if player.hp <= 0:
                raise ItemError('player is dead')
            if isinstance(command, PickupItem):
                ground = self.ground.get(command.item_id)
                if ground is None:
                    raise ItemError('item is not on the ground')
                if dist((player.x, player.y), ground.position) > PICKUP_RANGE:
                    raise ItemError('item is out of pickup range')
                self.inventory.add(ground.item)
                del self.ground[command.item_id]
                self.log(f'[Item] Picked up {item_view(ground.item).name}')
                self.emit('item_picked_up', player.id, ground.item.id, item=item_view(ground.item))
            elif isinstance(command, DropItem):
                item = self.inventory.get(command.item_id)
                self.place(item, (player.x, player.y))
                self.inventory.remove(item.id)
                self.log(f'[Item] Dropped {item_view(item).name}')
                self.emit('item_dropped_by_player', player.id, item.id, item=item_view(item, (player.x, player.y)))
            else:
                before = player.stats.derived
                if isinstance(command, EquipItem):
                    slot = self.equipment.equip(self.inventory, command.item_id, command.slot)
                    item = next(v.item for v in self.equipment.views() if v.slot == slot)
                    assert item is not None
                    self.log(f'[Item] Equipped {item.name} ({slot})')
                    self.emit('item_equipped', player.id, item.id, item=item, slot=str(slot))
                elif isinstance(command, UnequipItem):
                    item_instance = self.equipment.unequip(self.inventory, command.slot)
                    self.log(f'[Item] Unequipped {item_view(item_instance).name}')
                    self.emit('item_unequipped', player.id, item_instance.id, item=item_view(item_instance), slot=str(command.slot))
                player.stats.set_equipment_modifiers(self.equipment.modifiers())
                after = player.stats.derived
                changes = []
                for name, label in (('attack_power', 'Attack Power'), ('armor', 'Armor'),
                                    ('max_health', 'Max Health'), ('attack_speed', 'Attack Speed'),
                                    ('movement_speed', 'Movement Speed'), ('max_resource', 'Max Resource')):
                    old, new = getattr(before, name), getattr(after, name)
                    if abs(new - old) > 1e-9:
                        changes.append(f'{label} {old:g} -> {new:g}')
                if changes:
                    self.log('[Stats] ' + '; '.join(changes))
        except ItemError as error:
            self.log(f'[Item] {type(command).__name__} rejected: {error}')
