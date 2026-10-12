"""World/inventory/equipment item transitions on the simulation thread."""
from __future__ import annotations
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
from scriptfall.game.items.currency import Gold, GoldView
from scriptfall.game.items.materials import MaterialDrop, MaterialView

PICKUP_RANGE = 24


class ItemSystem:
    def __init__(self, rng: Random, log: Callable[[str], None],
                 loot_table: LootTable = BASIC_LOOT, inventory_capacity: int = 30, *,
                 class_id: str | None = None) -> None:
        self.rng, self.log, self.loot_table = rng, log, loot_table
        self.class_id = class_id
        self.inventory = Inventory(inventory_capacity)
        self.equipment = Equipment(class_id)
        self.stash = Inventory(60)
        self.persist_stash = lambda: True
        self.ground: dict[str, GroundItem] = {}
        from collections import OrderedDict
        self.pickup_schedule = OrderedDict()
        self._next_ground_id = 1
        self._looted_monsters: set[int] = set()
        self.gold_seed = 0
        self.wallet = None
        self.materials = None
        self.emit: Callable[..., None] = lambda *args, **kwargs: None

    def ground_views(self) -> tuple[ItemView | GoldView | MaterialView, ...]:
        ground = tuple(self.ground.values())
        if ground != getattr(self, '_ground_items', None):
            self._ground_views = tuple(GoldView(g.item.id, g.item.amount, g.position, g.id) if isinstance(g.item, Gold)
                                      else item_view(g.item, g.position, g.id) for g in ground)
            self._ground_items = ground
        return self._ground_views

    def inventory_views(self) -> tuple[ItemView, ...]:
        items = self.inventory.items()
        if items is not getattr(self, '_inventory_items', None):
            self._inventory_views = tuple(item_view(item) for item in items)
            self._inventory_items = items
        return self._inventory_views

    def stash_views(self) -> tuple[ItemView, ...]:
        items = self.stash.items()
        if items is not getattr(self, '_stash_items', None):
            self._stash_views = tuple(item_view(item) for item in items)
            self._stash_items = items
        return self._stash_views

    def storage_slot_views(self, location):
        """Detached actual storage positions, cached with the ownership slots."""
        slots = getattr(self, location).slots()
        key = '_' + location + '_view_slots'
        if slots is not getattr(self, key, None):
            setattr(self, key, slots)
            setattr(self, key + '_cache', tuple((position, item_view(item)) for position, item in slots))
        return getattr(self, key + '_cache')

    def transfer(self, game, command):
        from scriptfall.game.commands import DepositItem
        from scriptfall.game.town import require_service
        from scriptfall.game.items.definitions import BASE_ITEMS
        try:
            require_service(game, 'stash')
            if command.character_id != game.character_id:
                raise ItemError('stash belongs to another character')
            deposit = isinstance(command, DepositItem)
            source, target = (self.inventory, self.stash) if deposit else (self.stash, self.inventory)
            if deposit and any(owned.id == command.item_id for _, owned in self.equipment.items()):
                raise ItemError('equipped items cannot be deposited')
            if command.item_id not in {owned.id for owned in source.items()}:
                raise ItemError('item is not in carried inventory' if deposit else 'item is not in stash')
            item = source.get(command.item_id)
            if not isinstance(item, ItemInstance) or item.base_id not in BASE_ITEMS:
                raise ItemError('only equipment can be stored')
            if any(owned.id == item.id for _, owned in self.equipment.items()) or any(owned.id == item.id for owned in target.items()):
                raise ItemError('item has conflicting ownership')
            if target.full:
                raise ItemError('stash is full' if deposit else 'inventory is full')
            before = source.slots(), target.slots()
            try:
                source.remove(item.id)
                target.add(item)
                if not self.persist_stash():
                    raise ItemError('stash save failed')
            except Exception as error:
                source.restore_slots(before[0])
                target.restore_slots(before[1])
                raise ItemError('stash save failed') from error
            game.emit('item_deposited' if deposit else 'item_withdrawn', 0, item.id, item=item_view(item))
            game.logs.append('[Stash] ' + ('Deposited ' if deposit else 'Withdrew ') + item_view(item).name)
        except ItemError as error:
            game.logs.append('[Stash] rejected: ' + str(error))
            game.emit('stash_rejected', 0, command.item_id, message=str(error))

    def place(self, item: ItemInstance | Gold | MaterialDrop, position: tuple[float, float]) -> None:
        if item.id in self.ground:
            raise ItemError('item is already on the ground')
        self.ground[item.id] = GroundItem(self._next_ground_id, item, position)
        self.pickup_schedule[item.id] = None
        self._next_ground_id += 1

    def monster_died(self, monster: Entity, table: LootTable | None = None, rolls: int = 1,
                     *, source: str | None = None) -> None:
        if monster.id in self._looted_monsters:
            return
        if monster.monster_id == 'training_dummy':
            return
        self._looted_monsters.add(monster.id)
        self.drop_from_table(table or self.loot_table, rolls, (monster.x, monster.y),
                            monster.name if source is None else source)
        if monster.monster_id != 'training_dummy':
            from hashlib import sha256
            from scriptfall.game.items.currency import Gold
            from uuid import UUID
            # Independent deterministic stream preserves equipment RNG and IDs.
            seed = sha256(f'{self.gold_seed}:{monster.id}:gold'.encode()).digest()
            rng = Random(int.from_bytes(seed, 'big'))
            amount = rng.randint(1, 3) * monster.level * (3 if monster.is_boss else 2 if monster.elite else 1)
            self.place(Gold(str(UUID(int=rng.getrandbits(128), version=4)), amount), (monster.x, monster.y))
            self.drop_materials(monster)

    def drop_materials(self, monster):
        from hashlib import sha256
        from uuid import UUID
        from scriptfall.game.items.materials import MaterialDrop
        seed = sha256(f'{self.gold_seed}:{monster.id}:materials'.encode()).digest()
        rng = Random(int.from_bytes(seed, 'big'))
        scrap = 3 if monster.is_boss else 2 if monster.elite else int(rng.randrange(4) == 0)
        dust = 1 if monster.is_boss or monster.elite else 0
        for material, quantity in (('scrap', scrap), ('arcane_dust', dust)):
            if quantity:
                self.place(MaterialDrop(str(UUID(int=rng.getrandbits(128), version=4)), material, quantity), (monster.x, monster.y))

    def drop_from_table(self, table: LootTable, rolls: int, position: tuple[float, float], source: str, *, rng: Random | None = None) -> None:
        for _ in range(rolls):
            item = roll_loot(table, self.rng if rng is None else rng, class_id=self.class_id)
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
                from scriptfall.game.items.currency import Gold
                if isinstance(ground.item, Gold):
                    self.wallet.gain(ground.item.amount)
                    del self.ground[command.item_id]
                    self.pickup_schedule.pop(command.item_id, None)
                    self.emit('gold_gained', player.id, ground.item.id, amount=ground.item.amount, source='loot')
                    return
                from scriptfall.game.items.materials import MaterialDrop, MAX_MATERIAL
                if isinstance(ground.item, MaterialDrop):
                    material, quantity = ground.item.material_id, ground.item.quantity
                    if self.materials[material] + quantity > MAX_MATERIAL:
                        raise ItemError('material balance overflow')
                    self.materials[material] += quantity
                    del self.ground[command.item_id]
                    self.pickup_schedule.pop(command.item_id, None)
                    self.emit('materials_gained', player.id, ground.item.id, materials={material: quantity}, source='loot')
                    return
                self.inventory.add(ground.item)
                del self.ground[command.item_id]
                self.pickup_schedule.pop(command.item_id, None)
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
            if isinstance(command, PickupItem):
                self.emit('pickup_rejected', player.id, command.item_id, message=str(error))
