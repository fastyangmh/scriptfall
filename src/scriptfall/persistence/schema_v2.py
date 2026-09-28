"""Frozen MVP-4 schema used by migrations 1/2; never use these models for saves."""
from sqlalchemy import CheckConstraint, ForeignKey, ForeignKeyConstraint, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class SchemaVersion(Base):
    __tablename__ = 'schema_version'
    id: Mapped[int] = mapped_column(primary_key=True)
    version: Mapped[int]
    __table_args__ = (CheckConstraint('id = 1'), CheckConstraint('version >= 0'))


class Character(Base):
    __tablename__ = 'characters'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str]
    class_id: Mapped[str]
    created_at: Mapped[str]
    last_played_at: Mapped[str]
    seed: Mapped[int]
    entered_runs: Mapped[int]
    completed_runs: Mapped[int]
    __table_args__ = (CheckConstraint('entered_runs >= 0'), CheckConstraint('completed_runs >= 0 AND completed_runs <= entered_runs'))


class Item(Base):
    __tablename__ = 'item_instances'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    character_id: Mapped[str] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'))
    base_id: Mapped[str]
    rarity: Mapped[str]
    item_level: Mapped[int]
    __table_args__ = (UniqueConstraint('character_id', 'id'), CheckConstraint('item_level >= 1'))


class Affix(Base):
    __tablename__ = 'item_affixes'
    item_id: Mapped[str] = mapped_column(ForeignKey('item_instances.id', ondelete='CASCADE'), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    definition_id: Mapped[str]
    tier: Mapped[int]
    value: Mapped[float]
    __table_args__ = (CheckConstraint('position >= 0'), CheckConstraint('tier >= 1'))


class InventorySlot(Base):
    __tablename__ = 'inventory_slots'
    character_id: Mapped[str] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[str]
    __table_args__ = (ForeignKeyConstraint(['character_id', 'item_id'], ['item_instances.character_id', 'item_instances.id'], ondelete='CASCADE'),
                      UniqueConstraint('item_id'), CheckConstraint('position >= 0'))


class EquipmentSlotRow(Base):
    __tablename__ = 'equipment_slots'
    character_id: Mapped[str] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'), primary_key=True)
    slot: Mapped[str] = mapped_column(primary_key=True)
    item_id: Mapped[str]
    __table_args__ = (ForeignKeyConstraint(['character_id', 'item_id'], ['item_instances.character_id', 'item_instances.id'], ondelete='CASCADE'),
                      UniqueConstraint('item_id'), CheckConstraint("slot IN ('helmet','chest','gloves','boots','weapon','offhand','amulet','ring_1','ring_2')"))


class Waypoint(Base):
    __tablename__ = 'waypoints'
    character_id: Mapped[str] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'), primary_key=True)
    waypoint_id: Mapped[str] = mapped_column(primary_key=True)


class DungeonRun(Base):
    __tablename__ = 'dungeon_runs'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    character_id: Mapped[str] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'))
    run_number: Mapped[int]
    seed: Mapped[int]
    class_id: Mapped[str]
    started_at: Mapped[str]
    completed_at: Mapped[str | None]
    boss_defeated: Mapped[bool]
    returned_to_town: Mapped[bool]
    __table_args__ = (UniqueConstraint('character_id', 'run_number'), CheckConstraint('run_number >= 1'))


class Setting(Base):
    __tablename__ = 'settings'
    key: Mapped[str] = mapped_column(primary_key=True)
    value_json: Mapped[str]
