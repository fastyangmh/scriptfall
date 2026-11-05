"""Storage models only; runtime entities remain ordinary domain objects."""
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
    level: Mapped[int] = mapped_column(default=1, server_default='1')
    experience: Mapped[int] = mapped_column(default=0, server_default='0')
    attribute_allocations_json: Mapped[str] = mapped_column(default='{}', server_default='{}')
    paragon_json: Mapped[str] = mapped_column(default='{"level":0,"xp":0,"allocations":{"max_health":0,"armor":0,"max_resource":0,"resource_regeneration":0}}')
    skill_build_json: Mapped[str | None]
    gem_board_json: Mapped[str]
    gold: Mapped[int] = mapped_column(default=0, server_default='0')
    economy_sequence: Mapped[int] = mapped_column(default=0, server_default='0')
    consumables_json: Mapped[str] = mapped_column(default='{}', server_default='{}')
    crafting_sequence: Mapped[int] = mapped_column(default=0, server_default='0')
    __table_args__ = (CheckConstraint('entered_runs >= 0'), CheckConstraint('completed_runs >= 0 AND completed_runs <= entered_runs'))


class Item(Base):
    __tablename__ = 'item_instances'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    character_id: Mapped[str] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'))
    base_id: Mapped[str]
    rarity: Mapped[str]
    item_level: Mapped[int]
    legendary_power_id: Mapped[str | None]
    reroll_slot: Mapped[int | None]
    reroll_count: Mapped[int] = mapped_column(default=0, server_default='0')
    power_changed: Mapped[bool] = mapped_column(default=False, server_default='0')
    enhancement_level: Mapped[int] = mapped_column(default=0, server_default='0')
    set_id: Mapped[str | None]
    set_piece_id: Mapped[str | None]
    protected: Mapped[bool] = mapped_column(default=False, server_default="0")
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


class StashSlot(Base):
    __tablename__ = 'stash_slots'
    character_id: Mapped[str] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[str]
    __table_args__ = (ForeignKeyConstraint(['character_id', 'item_id'], ['item_instances.character_id', 'item_instances.id'], ondelete='CASCADE'),
                      UniqueConstraint('item_id'), CheckConstraint('position BETWEEN 0 AND 59'))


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
    tier: Mapped[int] = mapped_column(default=1, server_default='1')
    level_at_start: Mapped[int] = mapped_column(default=1, server_default='1')
    level_at_completion: Mapped[int | None]
    failed: Mapped[bool] = mapped_column(default=False, server_default='0')
    challenge: Mapped[int] = mapped_column(default=0, server_default='0')
    theme: Mapped[str] = mapped_column(default='ashen_catacombs', server_default='ashen_catacombs')
    __table_args__ = (UniqueConstraint('character_id', 'run_number'), CheckConstraint('run_number >= 1'))


class MaterialBalance(Base):
    __tablename__ = 'material_balances'
    character_id: Mapped[str] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'), primary_key=True)
    material_id: Mapped[str] = mapped_column(primary_key=True)
    quantity: Mapped[int]
    __table_args__ = (CheckConstraint('quantity >= 0'),
        CheckConstraint("material_id IN ('scrap','arcane_dust','legendary_essence')"))


class LegendaryUnlock(Base):
    __tablename__ = 'legendary_unlocks'
    character_id: Mapped[str] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'), primary_key=True)
    legendary_power_id: Mapped[str] = mapped_column(primary_key=True)


class Setting(Base):
    __tablename__ = 'settings'
    key: Mapped[str] = mapped_column(primary_key=True)
    value_json: Mapped[str]


class BuildPresetRow(Base):
    __tablename__ = 'build_presets'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    character_id: Mapped[str] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'))
    position: Mapped[int]
    name: Mapped[str]
    class_id: Mapped[str]
    payload_json: Mapped[str]
    __table_args__ = (UniqueConstraint('character_id', 'position'), CheckConstraint('position BETWEEN 0 AND 2'))
