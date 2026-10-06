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
    rejection_reason: str = ''

    @property
    def ready(self):
        return not self.rejection_reason and self.quantity > 0 and self.remaining_cooldown <= 1e-9


def use_rejection(definition, quantity, cooldown, player):
    """Ordered authoritative eligibility; no command execution or side effects."""
    if definition is None:
        return 'unknown consumable'
    if player.hp <= 0:
        return 'player is dead'
    if not quantity:
        return 'consumable not owned'
    if cooldown > 1e-9:
        return 'consumable on cooldown'
    if player.hp >= player.max_hp:
        return 'health is full'
    return ''

class Consumables:
    def __init__(self):
        self.quantities = dict.fromkeys(CONSUMABLES, 0)
        self.cooldowns = dict.fromkeys(CONSUMABLES, 0.)

    def views(self, player=None):
        return tuple(ConsumableView(d, self.quantities[d.id], self.cooldowns[d.id],
                     use_rejection(d, self.quantities[d.id], self.cooldowns[d.id], player) if player else '')
                     for d in CONSUMABLES.values())

    def advance(self, dt):
        for id in self.cooldowns:
            self.cooldowns[id] = max(0., self.cooldowns[id] - dt)

    def execute(self, game, command):
        try:
            definition = CONSUMABLES.get(command.consumable_id)
            id = command.consumable_id
            reason = use_rejection(definition, self.quantities.get(id, 0), self.cooldowns.get(id, 0), game.player)
            if reason:
                raise ItemError(reason)
            old = (game.player.hp, self.quantities[id], self.cooldowns[id])
            game.player.hp = min(game.player.max_hp, game.player.hp + game.player.max_hp * (.24 if 'thin_vials' in game.world.mutator_ids else definition.heal_fraction))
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
