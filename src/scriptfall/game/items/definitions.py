"""Twenty-six immutable, class-neutral bases; stats do not scale with item level."""
from types import MappingProxyType
from scriptfall.game.items.models import BaseItem
from scriptfall.game.items.slots import EquipmentSlot as Slot, ItemType as Type
from scriptfall.game.stats import StatModifier as Modifier


BASE_ITEMS = MappingProxyType({item.id: item for item in (
    BaseItem('iron_sword', 'Iron Sword', Type.SWORD, Slot.WEAPON, 1, (Modifier('attack_power', flat=8),)),
    BaseItem('battle_axe', 'Battle Axe', Type.AXE, Slot.WEAPON, 1, (Modifier('attack_power', flat=10),)),
    BaseItem('wooden_shield', 'Wooden Shield', Type.SHIELD, Slot.OFFHAND, 1, (Modifier('armor', flat=8),)),
    BaseItem('iron_helmet', 'Iron Helmet', Type.HELMET, Slot.HELMET, 1, (Modifier('armor', flat=5),)),
    BaseItem('plate_chest', 'Plate Chest', Type.CHEST, Slot.CHEST, 1, (Modifier('armor', flat=12),)),
    BaseItem('short_bow', 'Short Bow', Type.BOW, Slot.WEAPON, 1, (Modifier('attack_power', flat=7),)),
    BaseItem('long_bow', 'Long Bow', Type.BOW, Slot.WEAPON, 1, (Modifier('attack_power', flat=9),)),
    BaseItem('leather_hood', 'Leather Hood', Type.HELMET, Slot.HELMET, 1, (Modifier('dexterity', flat=3),)),
    BaseItem('leather_armor', 'Leather Armor', Type.CHEST, Slot.CHEST, 1, (Modifier('armor', flat=6), Modifier('dexterity', flat=2))),
    BaseItem('oak_staff', 'Oak Staff', Type.STAFF, Slot.WEAPON, 1, (Modifier('attack_power', flat=7), Modifier('intelligence', flat=2))),
    BaseItem('apprentice_wand', 'Apprentice Wand', Type.WAND, Slot.WEAPON, 1, (Modifier('attack_power', flat=6), Modifier('max_resource', flat=10))),
    BaseItem('arcane_focus', 'Arcane Focus', Type.FOCUS, Slot.OFFHAND, 1, (Modifier('intelligence', flat=4),)),
    BaseItem('cloth_hood', 'Cloth Hood', Type.HELMET, Slot.HELMET, 1, (Modifier('max_resource', flat=10),)),
    BaseItem('mage_robe', 'Mage Robe', Type.CHEST, Slot.CHEST, 1, (Modifier('intelligence', flat=3), Modifier('max_resource', flat=10))),
    BaseItem('leather_gloves', 'Leather Gloves', Type.GLOVES, Slot.GLOVES, 1, (Modifier('attack_speed', percent=0.03),)),
    BaseItem('iron_gauntlets', 'Iron Gauntlets', Type.GLOVES, Slot.GLOVES, 1, (Modifier('armor', flat=4),)),
    BaseItem('travel_boots', 'Travel Boots', Type.BOOTS, Slot.BOOTS, 1, (Modifier('movement_speed', flat=5),)),
    BaseItem('iron_boots', 'Iron Boots', Type.BOOTS, Slot.BOOTS, 1, (Modifier('armor', flat=4),)),
    BaseItem('copper_ring', 'Copper Ring', Type.RING, Slot.RING_1, 1, (Modifier('max_health', flat=5),)),
    BaseItem('silver_amulet', 'Silver Amulet', Type.AMULET, Slot.AMULET, 1, (Modifier('max_resource', flat=5),)),
    # F20 exchanges part of an established profile for another existing stat.
    BaseItem('balanced_sword', 'Balanced Sword', Type.SWORD, Slot.WEAPON, 1, (Modifier('attack_power', flat=6), Modifier('attack_speed', percent=0.03))),
    BaseItem('warding_focus', 'Warding Focus', Type.FOCUS, Slot.OFFHAND, 1, (Modifier('intelligence', flat=2), Modifier('armor', flat=4))),
    BaseItem('padded_chest', 'Padded Chest', Type.CHEST, Slot.CHEST, 1, (Modifier('armor', flat=6), Modifier('max_health', flat=10))),
    BaseItem('duelist_gloves', 'Duelist Gloves', Type.GLOVES, Slot.GLOVES, 1, (Modifier('attack_speed', percent=0.015), Modifier('attack_power', flat=1))),
    BaseItem('guard_ring', 'Guard Ring', Type.RING, Slot.RING_1, 1, (Modifier('max_health', flat=2), Modifier('armor', flat=2))),
    BaseItem('flow_amulet', 'Flow Amulet', Type.AMULET, Slot.AMULET, 1, (Modifier('max_resource', flat=2), Modifier('resource_regeneration', flat=0.2))),
)})
