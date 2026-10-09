"""Integer currency and shared atomic Merchant/Blacksmith transactions."""
from dataclasses import dataclass
from types import MappingProxyType
from random import Random
from scriptfall.game.inventory import ItemError
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.views import item_view
from scriptfall.game.town import require_service
from scriptfall.game.consumables import CONSUMABLES

MAX_GOLD = 2**63 - 1

class Wallet:
    def __init__(self, gold=0):
        self._gold = 0
        self.gain(gold)
    @property
    def gold(self):
        return self._gold
    def validate_gain(self, amount):
        if type(amount) is not int or amount < 0 or self.gold + amount > MAX_GOLD:
            raise ItemError('invalid Gold amount or balance overflow')
    def gain(self, amount):
        self.validate_gain(amount)
        self._gold += amount
    def spend(self, amount):
        if type(amount) is not int or amount < 0:
            raise ItemError('invalid Gold cost')
        if self.gold < amount:
            raise ItemError('insufficient Gold')
        self._gold -= amount

@dataclass(frozen=True)
class MerchantOffer:
    id: str
    base_id: str
    price: int
    category: str = "equipment"

# Small fixed equipment/consumable offers; IDs remain stable across sessions.
OFFERS = (MerchantOffer('iron_helmet', 'iron_helmet', 30),
          MerchantOffer('copper_ring', 'copper_ring', 30),
          MerchantOffer('oak_staff', 'oak_staff', 30),
          MerchantOffer('health_potion', 'health_potion', CONSUMABLES['health_potion'].price, 'consumables'))


def merchant_equipment(offer, namespace=0, sequence=0):
    """Fixed Common level-1 stock; local RNG supplies identity, never random stats.

    Both inspection and purchase use this definition. Preview's disposable ID
    is not an ownership claim and never enters the simulation.
    """
    if offer.category != 'equipment':
        raise ItemError('offer is not equipment')
    return generate_item(offer.base_id, Rarity.COMMON, 1, Random(namespace ^ 0xEC090 ^ sequence))

def sell_price(item):
    return {Rarity.COMMON: 2, Rarity.MAGIC: 4, Rarity.RARE: 8, Rarity.LEGENDARY: 16}[item.rarity] * item.item_level

class Economy:
    def __init__(self):
        self.wallet = Wallet()
        self.sequence = 0
        self.persist = lambda: True

    def execute(self, game, command):
        from scriptfall.game.commands import BuyItem, SellItem, EnhanceItem
        from scriptfall.game.enhancement import enhancement_cost, enhanced_item
        inventory, equipment = game.items.inventory, game.items.equipment
        try:
            if not isinstance(command, (BuyItem, SellItem, EnhanceItem)):
                raise ItemError('unknown economy command')
            require_service(game, 'enhance' if isinstance(command, EnhanceItem) else 'merchant')
            if command.sequence != self.sequence:
                raise ItemError('stale transaction; inspect service again')
            # Validate every requirement before beginning mutation.
            item = None
            cost = None
            slot = None
            if isinstance(command, EnhanceItem):
                owned = [(s, i) for s, i in equipment.items() if i.id == command.item_id]
                slot, item = owned[0] if owned else (None, inventory.get(command.item_id))
                cost = enhancement_cost(item)
                amount = cost.gold
                if any(game.crafting.balances[m] < q for m, q in cost.materials):
                    raise ItemError('insufficient materials')
                modified = enhanced_item(item)
                event, currency_event, source = 'item_enhanced', 'gold_spent', 'blacksmith'
            elif isinstance(command, BuyItem):
                offer = next((o for o in OFFERS if o.id == command.offer_id), None)
                if offer is None:
                    raise ItemError('unknown merchant offer')
                amount = offer.price
                if offer.category == 'consumables':
                    definition = CONSUMABLES[offer.base_id]
                    if game.consumables.quantities[definition.id] >= definition.max_stack:
                        raise ItemError('consumable stack is full')
                else:
                    if inventory.full:
                        raise ItemError('inventory is full')
                    item = merchant_equipment(offer, game.loot_namespace, self.sequence)
                    if any(i.id == item.id for i in inventory.items()) or any(i.id == item.id for _, i in equipment.items()):
                        raise ItemError('duplicate merchant item')
                event, currency_event, source = 'item_bought', 'gold_spent', 'merchant'
            else:
                item = inventory.get(command.item_id)
                if item.protected:
                    raise ItemError("Protected from sale/salvage")
                amount = sell_price(item)
                self.wallet.validate_gain(amount)
                event, currency_event, source = 'item_sold', 'gold_gained', 'merchant'
            if currency_event == 'gold_spent' and self.wallet.gold < amount:
                raise ItemError('insufficient Gold')
            old = (self.wallet.gold, inventory.slots(), dict(equipment._slots), equipment.revision,
                   dict(game.crafting.balances), dict(game.consumables.quantities), self.sequence)
            try:
                if isinstance(command, EnhanceItem):
                    if slot is None:
                        inventory.replace(modified)
                    else:
                        equipment._slots[slot] = modified
                        equipment.revision += 1
                        game.player.stats.set_equipment_modifiers(equipment.modifiers())
                    for material, quantity in cost.materials:
                        game.crafting.balances[material] -= quantity
                    item = modified
                elif isinstance(command, BuyItem):
                    if offer.category == 'consumables':
                        game.consumables.quantities[offer.base_id] += 1
                    else:
                        inventory.add(item)
                else:
                    inventory.remove(item.id)
                if currency_event == 'gold_spent':
                    self.wallet.spend(amount)
                else:
                    self.wallet.gain(amount)
                self.sequence += 1
                if not self.persist():
                    raise ItemError('economy save failed')
            except Exception as error:
                self.wallet._gold = old[0]
                inventory.restore_slots(old[1])
                equipment._slots, equipment.revision = old[2], old[3]
                game.crafting.balances.clear()
                game.crafting.balances.update(old[4])
                game.consumables.quantities, self.sequence = old[5:]
                game.player.stats.set_equipment_modifiers(equipment.modifiers())
                raise ItemError('economy save failed') from error
            target = item.id if item else offer.base_id
            game.emit(currency_event, 0, target, amount=amount, source=source)
            game.emit(event, 0, target, item=item_view(item) if item else None, price=amount,
                      materials=MappingProxyType(dict(cost.materials)) if cost else MappingProxyType({}),
                      consumable_id=offer.base_id if item is None else None)
        except ItemError as error:
            game.logs.append('[Economy] rejected: ' + str(error))
            game.emit('economy_rejected', 0, message=str(error))
