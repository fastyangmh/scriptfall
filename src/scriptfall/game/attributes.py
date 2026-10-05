"""Finite allocation budget and pure previews using the normal stat resolver."""
from dataclasses import dataclass, fields
from types import MappingProxyType
from scriptfall.game.stats import Stats, StatModifier, calculate_stats
from scriptfall.game.immutable import value_hash, value_state
from scriptfall.game.progression import Progression

ATTRIBUTE_IDS = ('strength', 'dexterity', 'intelligence')
ZERO_ALLOCATIONS = tuple((id, 0) for id in ATTRIBUTE_IDS)
# Flat bonuses per allocated point, additional to +1 attribute and the existing
# primary-attribute conversion. All existing attribute sources keep their rules.
PROFILES = MappingProxyType({
    'assassin': ((('max_health', 2.), ('armor', .25)), (('critical_damage', .005),), (('max_resource', 1.), ('resource_regeneration', .1))),
    'barbarian': ((('max_health', 2.), ('armor', .25)), (('critical_chance', .002),), (('max_resource', 1.), ('resource_regeneration', .1))),
    'knight': ((('max_health', 2.), ('armor', .25)), (('critical_chance', .002),), (('max_resource', 1.), ('resource_regeneration', .1))),
    'summoner': ((('max_health', 2.), ('armor', .25)), (('critical_chance', .002),), (('max_resource', 1.), ('resource_regeneration', .1))),
    'warrior': ((('max_health', 2.), ('armor', .25)), (('critical_chance', .002),), (('max_resource', 1.),)),
    'ranger': ((('max_health', 2.),), (('critical_chance', .002),), (('resource_regeneration', .1),)),
    'mage': ((('max_health', 2.),), (('armor', .25),), (('max_resource', 1.), ('resource_regeneration', .1))),
    'rogue': ((('max_health', 2.),), (('critical_damage', .005),), (('resource_regeneration', .1),)),
    'martial_artist': ((('max_health', 2.), ('armor', .25)), (('attack_speed', .002),), (('max_resource', 1.),)),
})


def validate_allocations(level, allocations):
    Progression(level)
    if (not isinstance(allocations, tuple) or len(allocations) != len(ATTRIBUTE_IDS)
            or tuple(id for id, _ in allocations) != ATTRIBUTE_IDS
            or any(type(n) is not int or n < 0 for _, n in allocations)
            or sum(n for _, n in allocations) > max(level - 1, 0)):
        raise ValueError('Invalid or over-budget attribute allocations')


def available_points(level, allocations):
    validate_allocations(level, allocations)
    return max(level - 1, 0) - sum(n for _, n in allocations)


def allocation_modifiers(class_id, allocations):
    return tuple(m for (id, n), effects in zip(allocations, PROFILES[class_id]) if n
                 for m in (StatModifier(id, flat=n), *(StatModifier(stat, flat=value*n) for stat, value in effects)))


@dataclass(frozen=True)
class AttributeView:
    __hash__ = value_hash
    __getstate__ = value_state
    id: str
    allocated: int
    common: tuple[StatModifier, ...]
    additional: tuple[StatModifier, ...]


def attribute_views(class_id, allocations):
    return tuple(AttributeView(id, n, (StatModifier(id, flat=1),),
                 tuple(StatModifier(stat, flat=value) for stat, value in effects))
                 for (id, n), effects in zip(allocations, PROFILES[class_id]))


def proposed_allocations(level, allocations, attribute, quantity):
    remaining = available_points(level, allocations)
    if type(attribute) is not str or attribute not in ATTRIBUTE_IDS:
        raise ValueError('Unknown attribute ID')
    if type(quantity) is not int or quantity <= 0:
        raise ValueError('Attribute quantity must be a positive integer')
    if quantity > remaining:
        raise ValueError('Insufficient attribute points')
    return tuple((id, n + quantity if id == attribute else n) for id, n in allocations)


@dataclass(frozen=True)
class AttributePreview:
    __hash__ = value_hash
    __getstate__ = value_state
    attribute: str
    allocated: int
    cost: int
    remaining: int
    common: tuple[StatModifier, ...]
    additional: tuple[StatModifier, ...]
    before: Stats
    after: Stats
    changes: tuple[tuple[str, float, float], ...]
    limited: tuple[str, ...]


def preview_allocation(level, allocations, class_id, base, primary, modifiers, attribute, quantity=1):
    proposed = proposed_allocations(level, allocations, attribute, quantity)
    before = calculate_stats(base, primary, modifiers + allocation_modifiers(class_id, allocations))
    after = calculate_stats(base, primary, modifiers + allocation_modifiers(class_id, proposed))
    view = attribute_views(class_id, allocations)[ATTRIBUTE_IDS.index(attribute)]
    affected = {m.stat for m in view.common + view.additional}
    if attribute == primary:
        affected.add('attack_power')
    changes = tuple((f.name, getattr(before, f.name), getattr(after, f.name)) for f in fields(Stats)
                    if f.name in affected)
    limited = tuple(name for name, old, new in changes if old == new or
                    (name == 'critical_chance' and new == 1) or
                    (name == 'cooldown_reduction' and new == .75))
    return AttributePreview(attribute, view.allocated, quantity, available_points(level, proposed),
                            tuple(StatModifier(m.stat, flat=m.flat*quantity) for m in view.common),
                            tuple(StatModifier(m.stat, flat=m.flat*quantity) for m in view.additional),
                            before, after, changes, limited)


def preview_snapshot(state, attribute, quantity=1):
    from dataclasses import replace
    from scriptfall.game.combat.legendary import without_dedicated_modifiers
    view = preview_allocation(state.progression.level, state.attribute_allocations, state.class_id,
                              state.base_stats, state.primary_stat, state.attribute_preview_modifiers,
                              attribute, quantity)
    removed = without_dedicated_modifiers(state.player.effects)
    if not removed:
        return view
    proposed = proposed_allocations(state.progression.level, state.attribute_allocations, attribute, quantity)
    after = calculate_stats(state.base_stats, state.primary_stat, state.attribute_preview_modifiers +
                            removed + allocation_modifiers(state.class_id, proposed))
    changes = tuple((f.name, getattr(view.before, f.name), getattr(after, f.name)) for f in fields(Stats)
                    if getattr(view.before, f.name) != getattr(after, f.name))
    return replace(view, after=after, changes=changes)


class Attributes:
    def __init__(self):
        self.allocations = ZERO_ALLOCATIONS
        self.persist = lambda: True

    def execute(self, game, command):
        from scriptfall.game.commands import AllocateAttribute
        old = self.allocations
        vitals = game.player.stats.health, game.player.stats.resource
        try:
            if game.world.kind != 'town' or game.player.hp <= 0:
                raise ValueError('Attribute changes require a living character in town')
            proposed = (proposed_allocations(game.progression.level, old, command.attribute, command.quantity)
                        if isinstance(command, AllocateAttribute) else ZERO_ALLOCATIONS)
            try:
                self.allocations = proposed
                game.player.stats.set_allocation_modifiers(allocation_modifiers(game.class_definition.id, proposed))
                if not self.persist():
                    raise ValueError('Attribute save failed')
            except Exception as error:
                self.allocations = old
                game.player.stats.set_allocation_modifiers(allocation_modifiers(game.class_definition.id, old))
                game.player.stats.health, game.player.stats.resource = vitals
                raise ValueError('Attribute save failed') from error
            if game.class_definition.id == 'assassin':
                game.skills.mechanics.cancel_mark('successful attribute change')
            game.clear_legendary_transients()
            game.emit('attributes_changed', 0, action=type(command).__name__)
            game.logs.append('[Attributes] ' + type(command).__name__)
        except ValueError as error:
            game.emit('attributes_rejected', 0, message=str(error))
            game.logs.append('[Attributes] rejected: ' + str(error))
