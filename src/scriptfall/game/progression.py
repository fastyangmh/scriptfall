"""Deterministic, tunable XP and class growth; no rendering or persistence imports."""
from dataclasses import dataclass
from types import MappingProxyType
from scriptfall.game.stats import StatModifier
from scriptfall.game.classes import CLASSES

LEVEL_CAP = 40
SKILL_POINTS_PER_LEVEL = 2
XP_TABLE = tuple(100 + 40 * (level - 1) for level in range(1, LEVEL_CAP))
CLASS_GROWTH = MappingProxyType({
    'warrior': (('max_health', 12), ('strength', 3), ('armor', 1)),
    'ranger': (('max_health', 8), ('dexterity', 3), ('attack_power', 1)),
    **{id: c.growth for id, c in CLASSES.items() if c.growth},
    'mage': (('max_health', 7), ('intelligence', 3), ('max_resource', 4), ('attack_power', 1)),
})


@dataclass(frozen=True)
class ProgressionView:
    level: int
    xp: int
    xp_required: int

    @property
    def xp_to_next_level(self) -> int:
        return max(0, self.xp_required - self.xp)

    @property
    def progress_to_next_level(self) -> float:
        return self.xp / self.xp_required if self.xp_required else 1.0


@dataclass
class Progression:
    level: int = 1
    xp: int = 0

    def __post_init__(self) -> None:
        if type(self.level) is not int or type(self.xp) is not int or not 1 <= self.level <= LEVEL_CAP or self.xp < 0:
            raise ValueError('Invalid level/experience')
        if (self.level < LEVEL_CAP and self.xp >= self.required) or (self.level == LEVEL_CAP and self.xp != 0):
            raise ValueError('Invalid level/experience')

    @property
    def required(self) -> int:
        return XP_TABLE[self.level - 1] if self.level < LEVEL_CAP else 0

    def view(self) -> ProgressionView:
        return ProgressionView(self.level, self.xp, self.required)

    def grant(self, amount: int) -> tuple[int, ...]:
        if type(amount) is not int or amount < 0:
            raise ValueError('XP reward must be a nonnegative integer')
        if self.level == LEVEL_CAP:
            return ()
        self.xp += amount
        levels = []
        while self.level < LEVEL_CAP and self.xp >= self.required:
            self.xp -= self.required
            self.level += 1
            levels.append(self.level)
        if self.level == LEVEL_CAP:
            self.xp = 0
        return tuple(levels)

    def growth(self, class_id: str) -> tuple[StatModifier, ...]:
        return tuple(StatModifier(stat, flat=value * (self.level - 1)) for stat, value in CLASS_GROWTH[class_id])
