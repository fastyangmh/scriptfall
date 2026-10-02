"""Resolve definition IDs into immutable, detached scripting/rendering values."""
from functools import lru_cache
from scriptfall.game.items.affixes import AFFIXES, AffixKind
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.models import AffixView, ItemInstance, ItemView
from scriptfall.game.items.powers import LEGENDARY_POWERS


@lru_cache(maxsize=2048)
def item_view(item: ItemInstance, position: tuple[float, float] | None = None,
              ground_id: int | None = None) -> ItemView:
    from scriptfall.game.items.currency import Gold, GoldView
    if isinstance(item, Gold):
        return GoldView(item.id, item.amount, position, ground_id)
    from scriptfall.game.items.materials import MaterialDrop, MaterialView
    if isinstance(item, MaterialDrop):
        return MaterialView(item.id, item.material_id, item.quantity, position, ground_id)
    base = BASE_ITEMS[item.base_id]
    affixes = tuple(AffixView(a.id, a.name, a.kind, a.family, roll.tier,
                             a.stat, roll.value, a.percent)
                    for roll in item.affixes for a in (AFFIXES[roll.definition_id],))
    prefix = next((a.name for a in affixes if a.kind == AffixKind.PREFIX), '')
    suffix = next((a.name for a in affixes if a.kind == AffixKind.SUFFIX), '')
    name = ' '.join(part for part in (prefix, base.name, suffix) if part)
    from scriptfall.game.items.sets import SET_PIECES
    membership = SET_PIECES.get(item.set_piece_id)
    if membership:
        name = membership[1].name
    if item.enhancement_level:
        name += f' +{item.enhancement_level}'
    from scriptfall.game.enhancement import enhanced_base_stats
    return ItemView(item.id, base.id, name, base.name, item.rarity, item.item_level,
                    base.item_type, base.equipment_slot, affixes, enhanced_base_stats(base.id, item.enhancement_level),
                    item.modifiers, position, ground_id,
                    LEGENDARY_POWERS[item.legendary_power_id].view() if item.legendary_power_id else None,
                    item.reroll_slot, item.reroll_count, item.power_changed, item.enhancement_level,
                    item.set_id, item.set_piece_id,
                    membership[0].name if membership else None,
                    membership[1].name if membership else None, item.protected)
