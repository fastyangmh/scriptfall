"""Finite character progression, allocations and pure authoritative previews."""
from dataclasses import dataclass
from types import MappingProxyType
from scriptfall.game.immutable import value_hash, value_state
from scriptfall.game.stats import StatModifier, Stats, calculate_stats
from scriptfall.game.progression import LEVEL_CAP

PARAGON_CAP = 20
NODE_CAP = 10
XP_TABLE = tuple(10000 + 2000 * level for level in range(PARAGON_CAP))
NODES = MappingProxyType({'max_health': 10., 'armor': 1., 'max_resource': 2., 'resource_regeneration': .2})
ZERO = tuple((id, 0) for id in NODES)

@dataclass(frozen=True)
class ParagonView:
    __hash__ = value_hash
    __getstate__ = value_state
    level: int = 0
    xp: int = 0
    xp_required: int = XP_TABLE[0]
    allocations: tuple[tuple[str, int], ...] = ZERO

    @property
    def available_points(self):
        return self.level - sum(n for _, n in self.allocations)

    @property
    def capped(self):
        return self.level == PARAGON_CAP

@dataclass(frozen=True)
class ParagonPreview:
    __hash__ = value_hash
    __getstate__ = value_state
    level: int
    available: int
    node: str
    invested: int
    cost: int
    remaining: int
    effect: StatModifier
    node_cap: int
    before: Stats
    after: Stats
    limited: bool

class Paragon:
    def __init__(self, level=0, xp=0, allocations=ZERO):
        if (type(level) is not int or not 0 <= level <= PARAGON_CAP or type(xp) is not int or xp < 0
                or (level == PARAGON_CAP and xp != 0) or (level < PARAGON_CAP and xp >= XP_TABLE[level])):
            raise ValueError('Invalid Paragon level/XP')
        if (not isinstance(allocations, tuple) or len(allocations) != len(NODES)
                or any(not isinstance(p, tuple) or len(p) != 2 for p in allocations)
                or tuple(id for id, _ in allocations) != tuple(NODES)
                or any(type(n) is not int or not 0 <= n <= NODE_CAP for _, n in allocations)
                or sum(n for _, n in allocations) > level):
            raise ValueError('Invalid or over-budget Paragon allocations')
        self.level, self.xp, self.allocations = level, xp, allocations
        self.persist = lambda: True

    def view(self):
        return ParagonView(self.level, self.xp, XP_TABLE[self.level] if self.level < PARAGON_CAP else 0, self.allocations)

    def modifiers(self):
        return tuple(StatModifier(id, flat=NODES[id]*n) for id, n in self.allocations if n)

    def grant(self, amount):
        if type(amount) is not int or amount < 0:
            raise ValueError('XP reward must be a nonnegative integer')
        old = self.level
        self.xp += amount
        while self.level < PARAGON_CAP and self.xp >= XP_TABLE[self.level]:
            self.xp -= XP_TABLE[self.level]
            self.level += 1
        if self.level == PARAGON_CAP:
            self.xp = 0
        return self.level - old

    def proposed(self, node, quantity):
        if type(node) is not str or node not in NODES:
            raise ValueError('Unknown Paragon node')
        if type(quantity) is not int or quantity <= 0:
            raise ValueError('Paragon quantity must be a positive integer')
        if quantity > self.view().available_points:
            raise ValueError('Insufficient Paragon Points')
        if dict(self.allocations)[node] + quantity > NODE_CAP:
            raise ValueError('Paragon node cap is 10')
        return tuple((id, n + quantity if id == node else n) for id, n in self.allocations)

    def execute(self, game, command):
        from scriptfall.game.commands import AllocateParagon
        old = self.allocations
        vitals = game.player.stats.health, game.player.stats.resource
        try:
            if game.world.kind != 'town' or game.player.hp <= 0 or game.progression.level != LEVEL_CAP:
                raise ValueError('Paragon changes require a living level-40 character in town')
            proposed = self.proposed(command.node, command.quantity) if isinstance(command, AllocateParagon) else ZERO
            try:
                self.allocations = proposed
                game.player.stats.set_paragon_modifiers(self.modifiers())
                if not self.persist():
                    raise ValueError('Paragon save failed')
            except Exception as error:
                self.allocations = old
                game.player.stats.set_paragon_modifiers(self.modifiers())
                game.player.stats.health, game.player.stats.resource = vitals
                raise ValueError('Paragon save failed') from error
            if game.class_definition.id == 'assassin':
                game.skills.mechanics.cancel_mark('successful Paragon change')
            game.clear_legendary_transients()
            game.emit('paragon_changed', 0, action=type(command).__name__)
            game.logs.append('[Paragon] ' + type(command).__name__)
        except ValueError as error:
            game.emit('paragon_rejected', 0, message=str(error))
            game.logs.append('[Paragon] rejected: ' + str(error))

def preview_snapshot(state, node, quantity=1):
    p = Paragon(state.paragon.level, state.paragon.xp, state.paragon.allocations)
    proposed = p.proposed(node, quantity)
    p.allocations = proposed
    from scriptfall.game.combat.legendary import without_dedicated_modifiers
    after = calculate_stats(state.base_stats, state.primary_stat, state.paragon_preview_modifiers +
                            p.modifiers() + without_dedicated_modifiers(state.player.effects))
    return ParagonPreview(state.paragon.level, state.paragon.available_points, node,
        dict(state.paragon.allocations)[node], quantity, p.view().available_points,
        StatModifier(node, flat=NODES[node]*quantity), NODE_CAP, state.stats, after,
        getattr(state.stats, node) == getattr(after, node))


def preview_reset_snapshot(state):
    """Pure reset final stats; preserves earned progression and other systems."""
    from scriptfall.game.combat.legendary import without_dedicated_modifiers
    return calculate_stats(state.base_stats, state.primary_stat, state.paragon_preview_modifiers +
                           without_dedicated_modifiers(state.player.effects))
