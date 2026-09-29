"""Integer currency and validated atomic merchant transitions."""
from dataclasses import dataclass
from random import Random
from scriptfall.game.inventory import ItemError
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.views import item_view
from scriptfall.game.town import require_service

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

# Plain equipment, unlimited stock. Explicit IDs remain stable across sessions.
OFFERS = (MerchantOffer('iron_helmet', 'iron_helmet', 30),
          MerchantOffer('copper_ring', 'copper_ring', 30),
          MerchantOffer('oak_staff', 'oak_staff', 30))

def sell_price(item):
    return {Rarity.COMMON: 2, Rarity.MAGIC: 4, Rarity.RARE: 8, Rarity.LEGENDARY: 16}[item.rarity] * item.item_level

class Economy:
    def __init__(self):
        self.wallet = Wallet()
        self.sequence = 0
        self.persist = lambda: True

    def execute(self, game, command):
        from scriptfall.game.commands import BuyItem
        inventory = game.items.inventory
        try:
            require_service(game, 'merchant')
            if command.sequence != self.sequence:
                raise ItemError('stale transaction; inspect merchant again')
            old_gold = self.wallet.gold
            old_slots = inventory.slots()
            if isinstance(command, BuyItem):
                offer = next((o for o in OFFERS if o.id == command.offer_id), None)
                if offer is None:
                    raise ItemError('unknown merchant offer')
                if inventory.full:
                    raise ItemError('inventory is full')
                if self.wallet.gold < offer.price:
                    raise ItemError('insufficient Gold')
                item = generate_item(offer.base_id, Rarity.COMMON, 1,
                    Random(game.loot_namespace ^ 0xEC090 ^ self.sequence))
                if any(i.id == item.id for i in inventory.items()) or any(i.id == item.id for _, i in game.items.equipment.items()):
                    raise ItemError('duplicate merchant item')
                inventory.add(item)
                self.wallet.spend(offer.price)
                amount, event, currency_event = offer.price, 'item_bought', 'gold_spent'
            else:
                # Equipped items are absent from inventory; never transfer them.
                item = inventory.get(command.item_id)
                amount = sell_price(item)
                self.wallet.validate_gain(amount)
                inventory.remove(item.id)
                self.wallet.gain(amount)
                event, currency_event = 'item_sold', 'gold_gained'
            self.sequence += 1
            try:
                if not self.persist():
                    raise ItemError('economy save failed')
            except Exception:
                inventory.restore_slots(old_slots)
                self.wallet._gold = old_gold
                self.sequence -= 1
                raise
            game.emit(currency_event, 0, item.id, amount=amount, source='merchant')
            game.emit(event, 0, item.id, item=item_view(item), price=amount)
        except ItemError as error:
            game.logs.append('[Economy] rejected: ' + str(error))
            game.emit('economy_rejected', 0, message=str(error))
