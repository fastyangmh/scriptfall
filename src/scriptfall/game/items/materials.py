"""Existing crafting balances acquired through ordinary ground loot and pickup."""
from dataclasses import dataclass
from scriptfall.game.items.models import Rarity

MATERIAL_NAMES = {'scrap': 'Scrap', 'arcane_dust': 'Arcane Dust'}
MAX_MATERIAL = 2**63 - 1

@dataclass(frozen=True)
class MaterialDrop:
    id: str
    material_id: str
    quantity: int

    def __post_init__(self):
        if (not isinstance(self.id, str) or not self.id or self.material_id not in MATERIAL_NAMES
            or type(self.quantity) is not int or not 1 <= self.quantity <= MAX_MATERIAL):
            raise ValueError('invalid material drop')

@dataclass(frozen=True)
class MaterialView:
    id: str
    material_id: str
    quantity: int
    position: tuple[float, float] | None
    ground_id: int | None
    kind: str = 'material'
    rarity: Rarity = Rarity.COMMON
    item_type: str = 'material'

    @property
    def name(self):
        return f'{self.quantity} {MATERIAL_NAMES[self.material_id]}'
