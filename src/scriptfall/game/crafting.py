"""Town-only instance operations. Preview RNG never consumes gameplay streams."""
from dataclasses import dataclass, replace
from hashlib import sha256
from random import Random
from types import MappingProxyType
from scriptfall.game.commands import SalvageItem, RerollAffix, ApplyLegendaryPower
from scriptfall.game.inventory import ItemError
from scriptfall.game.items.affixes import AFFIXES
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import eligible_affixes, roll_affix, weighted_choice, item_modifiers
from scriptfall.game.items.models import Rarity, AffixView
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.items.views import item_view

MATERIALS = ('scrap', 'arcane_dust', 'legendary_essence')
SALVAGE_YIELDS = MappingProxyType({
    Rarity.COMMON: (1, 0, 0), Rarity.MAGIC: (2, 0, 0),
    Rarity.RARE: (2, 1, 0), Rarity.LEGENDARY: (0, 2, 1),
})
POWER_COST = MappingProxyType({'legendary_essence': 1})


def salvage_yield(item):
    return MappingProxyType(dict(zip(MATERIALS, SALVAGE_YIELDS[item.rarity])))


def reroll_cost(item):
    multiplier = 1 + item.reroll_count
    return MappingProxyType({'scrap': 2 * multiplier,
        'arcane_dust': multiplier if item.rarity in (Rarity.RARE, Rarity.LEGENDARY) else 0})


@dataclass(frozen=True)
class RerollOption:
    choice: int
    affix: AffixView
    cost: tuple[tuple[str, int], ...]
    sequence: int


def reroll_options(item, affix_index, identity, sequence):
    if type(affix_index) is not int or not 0 <= affix_index < len(item.affixes):
        raise ItemError('invalid affix index')
    if item.reroll_slot is not None and item.reroll_slot != affix_index:
        raise ItemError('only the locked reroll slot may be modified')
    # Accept domain instances and detached views; both resolve the same static facts.
    ids = tuple(a.definition_id if hasattr(a, 'definition_id') else a.id for a in item.affixes)
    old = AFFIXES[ids[affix_index]]
    families = {AFFIXES[id].family for index, id in enumerate(ids) if index != affix_index}
    candidates = list(eligible_affixes(BASE_ITEMS[item.base_id].item_type, item.item_level, families, old.kind))
    candidates = [a for a in candidates if a.id != old.id]
    seed = sha256(f'{identity}:{item.id}:{sequence}:{affix_index}'.encode()).digest()
    rng = Random(int.from_bytes(seed, 'big'))
    options = []
    for index in range(min(3, len(candidates))):
        definition = weighted_choice(tuple((a, a.weight) for a in candidates), rng)
        roll = roll_affix(definition, item.item_level, rng)
        view = AffixView(definition.id, definition.name, definition.kind, definition.family,
                         roll.tier, definition.stat, roll.value, definition.percent)
        options.append(RerollOption(index, view, tuple(reroll_cost(item).items()), sequence))
        candidates = [a for a in candidates if a.family != definition.family]
        if not candidates:
            break
    return tuple(options)


class Crafting:
    def __init__(self, identity):
        self.identity = identity
        self.balances = dict.fromkeys(MATERIALS, 0)
        self.unlocked: set[str] = set()
        self.sequence = 0

    def execute(self, game, command):
        try:
            from scriptfall.game.town import require_service
            require_service(game, 'forge')
            if game.world.kind != 'town':
                raise ItemError('crafting requires town')
            if game.player.hp <= 0:
                raise ItemError('player is dead')
            if any(i.id == command.item_id for _, i in game.items.equipment.items()):
                raise ItemError('unequip the item before crafting or salvage')
            item = game.items.inventory.get(command.item_id)
            if isinstance(command, SalvageItem):
                if item.protected:
                    raise ItemError("Protected from sale/salvage")
                gains = salvage_yield(item)
                from scriptfall.game.items.materials import MAX_MATERIAL
                if any(self.balances[m] + q > MAX_MATERIAL for m, q in gains.items()):
                    raise ItemError('material balance overflow')
            else:
                if isinstance(command, RerollAffix):
                    if command.sequence != self.sequence:
                        raise ItemError('stale reroll preview; inspect choices again')
                    options = reroll_options(item, command.affix_index, self.identity, self.sequence)
                    if not 0 <= command.choice < len(options):
                        raise ItemError('invalid reroll choice')
                    selected = options[command.choice].affix
                    from scriptfall.game.items.models import RolledAffix
                    affixes = list(item.affixes)
                    affixes[command.affix_index] = RolledAffix(selected.id, selected.tier, selected.value)
                    modified = replace(item, affixes=tuple(affixes), modifiers=item_modifiers(item.base_id, affixes, item.enhancement_level),
                        reroll_slot=command.affix_index, reroll_count=item.reroll_count + 1)
                    cost, event = reroll_cost(item), 'affix_rerolled'
                elif isinstance(command, ApplyLegendaryPower):
                    if item.set_id:
                        raise ItemError('Set items cannot receive Legendary powers')
                    power = LEGENDARY_POWERS.get(command.power_id)
                    if item.rarity != Rarity.LEGENDARY:
                        raise ItemError('target must be Legendary')
                    if command.power_id not in self.unlocked:
                        raise ItemError('power is not unlocked')
                    if power is None or not power.eligible(BASE_ITEMS[item.base_id].item_type, item.item_level):
                        raise ItemError('power is ineligible for item type or level')
                    if item.legendary_power_id == power.id:
                        raise ItemError('item already has this power')
                    modified = replace(item, legendary_power_id=power.id, power_changed=True)
                    cost, event = POWER_COST, 'legendary_power_applied'
                else:
                    raise ItemError('unknown crafting command')
                if any(self.balances[m] < q for m, q in cost.items()):
                    raise ItemError('insufficient materials')
            inventory = game.items.inventory
            old = (inventory.slots(), dict(self.balances), set(self.unlocked), self.sequence)
            try:
                if isinstance(command, SalvageItem):
                    inventory.remove(item.id)
                    for material, quantity in gains.items():
                        self.balances[material] += quantity
                    if item.legendary_power_id:
                        self.unlocked.add(item.legendary_power_id)
                else:
                    inventory.replace(modified)
                    for material, quantity in cost.items():
                        self.balances[material] -= quantity
                    if isinstance(command, RerollAffix):
                        self.sequence += 1
                if not game.economy.persist():
                    raise ItemError('crafting save failed')
            except Exception as error:
                inventory.restore_slots(old[0])
                self.balances.clear(); self.balances.update(old[1])
                self.unlocked.clear(); self.unlocked.update(old[2])
                self.sequence = old[3]
                raise ItemError('crafting save failed') from error
            if isinstance(command, SalvageItem):
                if item.legendary_power_id and item.legendary_power_id not in old[2]:
                    game.emit('legendary_power_unlocked', 0, item.id, power_id=item.legendary_power_id)
                game.emit('item_salvaged', 0, item.id, item=item_view(item))
                game.emit('materials_gained', 0, item.id, materials=gains)
            else:
                game.emit(event, 0, item.id, item=item_view(modified), cost=cost)
            game.logs.append(f'[Forge] {type(command).__name__} completed')
        except ItemError as error:
            game.logs.append(f'[Forge] {type(command).__name__} rejected: {error}')
            game.emit('crafting_rejected', 0, command.item_id,
                      action=type(command).__name__, message=str(error))
