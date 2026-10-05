"""Presentation and pickup policies; never mutate canonical loot."""
from dataclasses import dataclass
from scriptfall.game.items.models import ItemView, Rarity
from scriptfall.game.items.currency import GoldView
from scriptfall.game.items.materials import MaterialView

CATEGORIES = ('common', 'magic', 'rare', 'legendary', 'set', 'gold', 'materials')

@dataclass(frozen=True)
class LootPolicy:
    common: bool = True
    magic: bool = True
    rare: bool = True
    legendary: bool = True
    set: bool = True
    gold: bool = True
    materials: bool = True

    def allows(self, item):
        if isinstance(item, GoldView):
            return self.gold
        if isinstance(item, MaterialView):
            return self.materials
        if item.set_id:
            return self.set
        return getattr(self, str(item.rarity).lower())

    @classmethod
    def from_preferences(cls, preferences, prefix):
        return cls(**{name: getattr(preferences, prefix + name) for name in CATEGORIES})
