"""Currency occupies the ordinary ground-loot collection, never inventory."""
from dataclasses import dataclass
from scriptfall.game.items.models import Rarity

@dataclass(frozen=True)
class Gold:
    id: str
    amount: int

    def __post_init__(self):
        from scriptfall.game.economy import MAX_GOLD
        if not isinstance(self.id, str) or not self.id or type(self.amount) is not int or not 1 <= self.amount <= MAX_GOLD:
            raise ValueError('invalid Gold drop')

@dataclass(frozen=True)
class GoldView:
    id: str
    amount: int
    position: tuple[float, float]
    ground_id: int
    kind: str = 'gold'
    rarity: Rarity = Rarity.COMMON
    item_type: str = 'gold'
    @property
    def name(self):
        return f'{self.amount} Gold'
