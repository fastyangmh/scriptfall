"""Bounded stacks and authoritative, durable deterministic healing."""
from dataclasses import dataclass
from types import MappingProxyType
from scriptfall.game.inventory import ItemError

@dataclass(frozen=True)
class ConsumableDefinition:
    id: str
    name: str
    price: int
    heal_fraction: float
    cooldown_seconds: float
    max_stack: int

CONSUMABLES = MappingProxyType({'health_potion':
    ConsumableDefinition('health_potion', 'Health Potion', 15, .30, 30., 5)})

@dataclass(frozen=True)
class ConsumableView:
    definition: ConsumableDefinition
    quantity: int
    remaining_cooldown: float

class Consumables:
    def __init__(self):
        self.quantities = dict.fromkeys(CONSUMABLES, 0)
        self.cooldowns = dict.fromkeys(CONSUMABLES, 0.)

    def views(self):
        return tuple(ConsumableView(d, self.quantities[d.id], self.cooldowns[d.id]) for d in CONSUMABLES.values())

    def advance(self, dt):
        for id in self.cooldowns:
            self.cooldowns[id] = max(0., self.cooldowns[id] - dt)

    def execute(self, game, command):
        try:
            definition = CONSUMABLES.get(command.consumable_id)
            if definition is None:
                raise ItemError('unknown consumable')
            id = definition.id
            if game.player.hp <= 0:
                raise ItemError('player is dead')
            if not self.quantities[id]:
                raise ItemError('consumable not owned')
            if self.cooldowns[id] > 1e-9:
                raise ItemError('consumable on cooldown')
            if game.player.hp >= game.player.max_hp:
                raise ItemError('health is full')
            old = (game.player.hp, self.quantities[id], self.cooldowns[id])
            game.player.hp = min(game.player.max_hp, game.player.hp + game.player.max_hp * definition.heal_fraction)
            self.quantities[id] -= 1
            self.cooldowns[id] = definition.cooldown_seconds
            try:
                if not game.economy.persist():
                    raise ItemError('consumable save failed')
            except Exception as error:
                game.player.hp, self.quantities[id], self.cooldowns[id] = old
                raise ItemError('consumable save failed') from error
            game.emit('consumable_used', 0, id, healed=game.player.hp - old[0], quantity=self.quantities[id])
        except ItemError as error:
            game.logs.append('[Consumable] rejected: ' + str(error))
            game.emit('consumable_rejected', 0, message=str(error))
