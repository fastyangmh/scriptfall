"""Central item types and equipment slot compatibility."""
from enum import StrEnum
from types import MappingProxyType


class EquipmentSlot(StrEnum):
    HELMET = 'helmet'
    CHEST = 'chest'
    GLOVES = 'gloves'
    BOOTS = 'boots'
    WEAPON = 'weapon'
    OFFHAND = 'offhand'
    AMULET = 'amulet'
    RING_1 = 'ring_1'
    RING_2 = 'ring_2'


class ItemType(StrEnum):
    SWORD = 'sword'
    AXE = 'axe'
    BOW = 'bow'
    STAFF = 'staff'
    WAND = 'wand'
    HELMET = 'helmet'
    CHEST = 'chest'
    GLOVES = 'gloves'
    BOOTS = 'boots'
    SHIELD = 'shield'
    FOCUS = 'focus'
    AMULET = 'amulet'
    RING = 'ring'


WEAPONS = frozenset((ItemType.SWORD, ItemType.AXE, ItemType.BOW, ItemType.STAFF, ItemType.WAND))
ARMOR = frozenset((ItemType.HELMET, ItemType.CHEST, ItemType.GLOVES, ItemType.BOOTS))
ACCESSORIES = frozenset((ItemType.AMULET, ItemType.RING))
OFFHANDS = frozenset((ItemType.SHIELD, ItemType.FOCUS))
RING_SLOTS = (EquipmentSlot.RING_1, EquipmentSlot.RING_2)
SLOT_TYPES = MappingProxyType({
    EquipmentSlot.WEAPON: WEAPONS,
    EquipmentSlot.HELMET: frozenset((ItemType.HELMET,)),
    EquipmentSlot.CHEST: frozenset((ItemType.CHEST,)),
    EquipmentSlot.GLOVES: frozenset((ItemType.GLOVES,)),
    EquipmentSlot.BOOTS: frozenset((ItemType.BOOTS,)),
    EquipmentSlot.OFFHAND: OFFHANDS,
    EquipmentSlot.AMULET: frozenset((ItemType.AMULET,)),
    EquipmentSlot.RING_1: frozenset((ItemType.RING,)),
    EquipmentSlot.RING_2: frozenset((ItemType.RING,)),
})
