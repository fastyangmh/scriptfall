"""Validated immutable save data and reconstruction without RNG or ORM entities."""
from scriptfall.game.challenges import MAX_CHALLENGE
from collections.abc import Iterable
from dataclasses import dataclass, fields
from typing import ClassVar
from datetime import datetime, timezone
from math import isfinite
from uuid import UUID
from scriptfall.game.classes import CLASSES
from scriptfall.game.gems import GemBoard
from scriptfall.game.inventory import Inventory
from scriptfall.game.items.affixes import AFFIXES
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import AFFIX_COUNTS
from scriptfall.game.items.models import ItemInstance, Rarity, RolledAffix
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.simulation import Simulation
from scriptfall.game.presets import BuildPreset, validate_records
from scriptfall.game.stats import StatModifier
from scriptfall.persistence import PersistenceError
from scriptfall.game.progression import LEVEL_CAP, Progression
from scriptfall.game.paragon import ZERO
from scriptfall.game.difficulty import DUNGEON_TIERS
from scriptfall.game.dungeon.themes import DEFAULT_THEME, DUNGEON_THEMES
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.seeds import checked_seed


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Preferences:
    automation: bool = False
    show_log: bool = False
    editor_visible: bool = False
    console_visible: bool = False
    master_volume: float = .7
    music_volume: float = .15
    effects_volume: float = .7
    ui_volume: float = .5
    screen_shake: bool = True
    damage_numbers: bool = True
    reduced_flashes: bool = False
    smooth_camera: bool = True
    ui_scale: int = 2
    fullscreen: bool = False
    programming_width: int = 960
    programming_height: int = 640
    programming_x: int | None = None
    programming_y: int | None = None
    programming_panel: str = 'Editor'
    editor_font_size: int = 14
    auto_loot: bool = False
    loot_show_common: bool = True
    loot_auto_common: bool = False
    loot_show_magic: bool = True
    loot_auto_magic: bool = False
    loot_show_rare: bool = True
    loot_auto_rare: bool = False
    loot_show_legendary: bool = True
    loot_auto_legendary: bool = False
    loot_show_set: bool = True
    loot_auto_set: bool = False
    loot_show_gold: bool = True
    loot_auto_gold: bool = True
    loot_show_materials: bool = True
    loot_auto_materials: bool = True

    control_bindings: tuple = ()
    # Read-time feedback is intentionally excluded from persisted dataclass fields.
    control_notices: ClassVar[tuple[str, ...]] = ()

    def __post_init__(self):
        # Default/headless settings must not initialize the desktop input module.
        if self.control_bindings in (None, (), [], {}):
            object.__setattr__(self, 'control_bindings', ())
            return
        from scriptfall.ui.bindings import normalize_bindings
        notices = []
        object.__setattr__(self, 'control_bindings', normalize_bindings(self.control_bindings, notices=notices))
        object.__setattr__(self, 'control_notices', tuple(notices))

    def changed_fields(self, previous: 'Preferences') -> set[str]:
        return {field.name for field in fields(Preferences)
                if getattr(self, field.name) != getattr(previous, field.name)}


def validate_preferences(preferences: Preferences) -> None:
    if not isinstance(preferences, Preferences):
        raise PersistenceError('Invalid saved preferences')
    if any(type(getattr(preferences, name)) is not bool for name in
           ('automation', 'show_log', 'editor_visible', 'console_visible', 'screen_shake',
            'damage_numbers', 'reduced_flashes', 'smooth_camera', 'fullscreen')):
        raise PersistenceError('Invalid saved preferences')
    for name in ('master_volume', 'music_volume', 'effects_volume', 'ui_volume'):
        value = getattr(preferences, name)
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise PersistenceError('Invalid saved audio volume')
    if type(preferences.ui_scale) is not int or not 1 <= preferences.ui_scale <= 3:
        raise PersistenceError('Invalid saved UI scale')
    if type(preferences.editor_font_size) is not int or not 10 <= preferences.editor_font_size <= 28:
        raise PersistenceError('Invalid editor text size')
    for name, low, high in (('programming_width', 480, 7680), ('programming_height', 320, 4320)):
        value = getattr(preferences, name)
        if type(value) is not int or not low <= value <= high:
            raise PersistenceError('Invalid programming window size')
    for name in ('programming_x', 'programming_y'):
        value = getattr(preferences, name)
        if value is not None and type(value) is not int:
            raise PersistenceError('Invalid programming window position')
    if preferences.programming_panel not in ('Editor', 'Console', 'API', 'Events'):
        raise PersistenceError('Invalid programming panel')
    from scriptfall.game.loot_policy import CATEGORIES
    if any(type(getattr(preferences, name)) is not bool for name in
           ('auto_loot', *(prefix + c for prefix in ('loot_show_', 'loot_auto_') for c in CATEGORIES))):
        raise PersistenceError('Invalid loot preferences')


def validate_preference_fields(selected: Iterable[str] | None) -> frozenset[str]:
    """Validate an explicit write set; omitted selection means all preferences."""
    available = frozenset(field.name for field in fields(Preferences))
    try:
        requested = available if selected is None else frozenset(selected)
        if not requested <= available:
            raise ValueError('Unknown preference field')
        return requested
    except (TypeError, ValueError) as error:
        raise PersistenceError('Invalid preference field selection') from error


@dataclass(frozen=True)
class RunRecord:
    id: str
    number: int
    seed: int
    class_id: str
    started_at: str
    completed_at: str | None = None
    boss_defeated: bool = False
    returned_to_town: bool = False
    tier: int = 1
    level_at_start: int = 1
    level_at_completion: int | None = None
    failed: bool = False
    theme: str = DEFAULT_THEME
    challenge: int = 0


@dataclass(frozen=True)
class SaveState:
    character_id: str
    name: str
    class_id: str
    created_at: str
    last_played_at: str
    seed: int
    entered_runs: int
    completed_runs: int
    inventory: tuple[tuple[int, ItemInstance], ...]
    equipment: tuple[tuple[EquipmentSlot, ItemInstance], ...]
    waypoints: tuple[str, ...] = ('town',)
    runs: tuple[RunRecord, ...] = ()
    preferences: Preferences = Preferences()
    level: int = 1
    experience: int = 0
    materials: tuple[tuple[str, int], ...] = (('scrap', 0), ('arcane_dust', 0), ('legendary_essence', 0))
    legendary_library: tuple[str, ...] = ()
    crafting_sequence: int = 0
    skill_points: int | None = None
    skill_ranks: tuple[tuple[str, int], ...] = ()
    skill_slots: tuple[str | None, ...] = ()
    gold: int = 0
    economy_sequence: int = 0
    consumables: tuple[tuple[str, int, float], ...] = (("health_potion", 0, 0.),)

    attribute_allocations: tuple[tuple[str, int], ...] = (("strength", 0), ("dexterity", 0), ("intelligence", 0))

    build_presets: tuple[BuildPreset, ...] = ()
    paragon_level: int = 0
    paragon_xp: int = 0
    paragon_allocations: tuple[tuple[str, int], ...] = ZERO
    stash: tuple[tuple[int, ItemInstance], ...] = ()
    talent_allocations: tuple[tuple[str, int], ...] = ()
    gem_board: GemBoard | None = None


def saved_gem_board(state: SaveState) -> GemBoard:
    """Resolve legacy in-memory fixtures once, using the same deterministic migration as SQLite."""
    if state.gem_board is not None:
        return state.gem_board
    slots = state.skill_slots or CLASSES[state.class_id].skills[:4]
    return GemBoard.from_legacy(state.class_id, slots, auto_cast=False)


def reconstruct_item(item_id: str, base_id: str, rarity: str, level: int,
                     affixes: tuple[RolledAffix, ...], legendary_power_id: str | None = None,
                     reroll_slot: int | None = None, reroll_count: int = 0, power_changed: bool = False, enhancement_level: int = 0,
                     set_id: str | None = None, set_piece_id: str | None = None, protected: bool = False) -> ItemInstance:
    try:
        if type(protected) is not bool:
            raise PersistenceError("Invalid item protection flag")
        UUID(item_id)
        base = BASE_ITEMS.get(base_id)
        if base is None:
            raise PersistenceError(f'Missing base item definition: {base_id}')
        rarity_enum = Rarity(rarity)
        if not isinstance(level, int) or level < base.required_level:
            raise PersistenceError(f'Invalid item level for {item_id}')
        low, high = AFFIX_COUNTS[rarity_enum]
        if not low <= len(affixes) <= high:
            raise PersistenceError(f'Invalid affix count for {item_id}')
        families = set()
        from scriptfall.game.enhancement import enhanced_base_stats
        modifiers = list(enhanced_base_stats(base_id, enhancement_level))
        for affix in affixes:
            definition = AFFIXES.get(affix.definition_id)
            if definition is None:
                raise PersistenceError(f'Missing affix definition: {affix.definition_id}')
            if (base.item_type not in definition.allowed_item_types or definition.family in families
                    or not isinstance(affix.tier, int) or not 1 <= affix.tier <= len(definition.tiers)):
                raise PersistenceError(f'Incompatible/duplicate affix: {affix.definition_id}')
            tier = definition.tiers[affix.tier - 1]
            if (level < tier.min_item_level or not isfinite(affix.value)
                    or not tier.min_value <= affix.value <= tier.max_value):
                raise PersistenceError(f'Invalid roll for affix: {affix.definition_id}')
            families.add(definition.family)
            modifiers.append(StatModifier(definition.stat, percent=affix.value) if definition.percent
                             else StatModifier(definition.stat, flat=affix.value))
        if legendary_power_id is not None:
            power = LEGENDARY_POWERS.get(legendary_power_id)
            if rarity_enum != Rarity.LEGENDARY or power is None or not power.eligible(base.item_type, level):
                raise PersistenceError(f'Invalid legendary power: {legendary_power_id}')
        if (type(reroll_count) is not int or reroll_count < 0 or type(power_changed) is not bool
                or (reroll_count == 0 and reroll_slot is not None)
                or (reroll_count > 0 and (type(reroll_slot) is not int or not 0 <= reroll_slot < len(affixes)))
                or (power_changed and (rarity_enum != Rarity.LEGENDARY or legendary_power_id is None))):
            raise PersistenceError('Invalid item crafting provenance')
        item = ItemInstance(item_id, base_id, rarity_enum, level, affixes, tuple(modifiers), legendary_power_id,
                            reroll_slot, reroll_count, power_changed, enhancement_level, set_id, set_piece_id, protected)
        from scriptfall.game.items.sets import validate_membership
        validate_membership(item)
        return item
    except (ValueError, TypeError, AttributeError) as error:
        if isinstance(error, PersistenceError):
            raise
        raise PersistenceError(f'Invalid saved item {item_id}: {error}') from error


def _timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise PersistenceError('Saved timestamp has no timezone')
    return parsed


@dataclass(frozen=True)
class _ValidatedRunHistory:
    """One fully validated immutable history, acknowledged after load or commit."""
    character_id: str
    class_id: str
    entered_runs: int
    runs: tuple[RunRecord, ...]

    @classmethod
    def from_state(cls, state):
        # Unusual mutable/custom input still takes the complete validation path.
        if type(state.runs) is tuple and all(type(run) is RunRecord for run in state.runs):
            return cls(state.character_id, state.class_id, state.entered_runs, state.runs)
        return None

    def compatible(self, state):
        return (state.character_id == self.character_id and state.class_id == self.class_id
                and state.entered_runs >= self.entered_runs and type(state.runs) is tuple)

    def matches(self, state):
        return (self.compatible(state) and (state.runs is self.runs or
                (len(state.runs) == len(self.runs) and
                 all(run is prior for run, prior in zip(state.runs, self.runs)))))


def _validate_run_history(state, *, previous=None):
    if len({run.id for run in state.runs}) != len(state.runs) or len({run.number for run in state.runs}) != len(state.runs):
        raise PersistenceError('Duplicate dungeon history')
    known = ({run.id: run for run in previous.runs}
             if previous is not None and previous.compatible(state) else {})
    for run in state.runs:
        # Identity preserves strict type checks; equality can coalesce bool/int/float.
        if known.get(run.id) is run:
            continue
        UUID(run.id)
        if type(run.challenge) is not int or not 0 <= run.challenge <= MAX_CHALLENGE or (run.challenge and run.tier != 7):
            raise PersistenceError('Invalid challenge history')
        if (type(run.tier) is not int or run.tier not in DUNGEON_TIERS or run.theme not in DUNGEON_THEMES
                or type(run.level_at_start) is not int or not 1 <= run.level_at_start <= LEVEL_CAP
                or (run.level_at_completion is not None and (type(run.level_at_completion) is not int or not run.level_at_start <= run.level_at_completion <= LEVEL_CAP))
                or type(run.failed) is not bool or (run.failed and run.returned_to_town)):
            raise PersistenceError('Invalid dungeon progression history')
        if (type(run.number) is not int or not 1 <= run.number <= state.entered_runs
                or type(run.seed) is not int or run.class_id != state.class_id
                or type(run.boss_defeated) is not bool or type(run.returned_to_town) is not bool):
            raise PersistenceError('Invalid dungeon history')
        checked_seed(run.seed)
        start = _timestamp(run.started_at)
        if run.completed_at is not None and _timestamp(run.completed_at) < start:
            raise PersistenceError('Invalid dungeon history timestamps')
        if run.returned_to_town and (not run.boss_defeated or run.completed_at is None):
            raise PersistenceError('Invalid completed dungeon history')


def validate(state: SaveState, *, _history: _ValidatedRunHistory | None = None) -> None:
    try:
        UUID(state.character_id)
        from scriptfall.game.economy import MAX_GOLD
        if type(state.gold) is not int or not 0 <= state.gold <= MAX_GOLD or type(state.economy_sequence) is not int or state.economy_sequence < 0:
            raise PersistenceError('Invalid economy balance/sequence')
        from scriptfall.game.consumables import CONSUMABLES
        if (len(state.consumables) != len(CONSUMABLES) or {c[0] for c in state.consumables} != set(CONSUMABLES)
            or any(type(q) is not int or not 0 <= q <= CONSUMABLES[id].max_stack
                   or type(cd) not in (int, float) or not isfinite(cd)
                   or not 0 <= cd <= CONSUMABLES[id].cooldown_seconds for id, q, cd in state.consumables)):
            raise PersistenceError('Invalid consumable quantities/cooldowns')
        from scriptfall.game.crafting import MATERIALS
        if (len(state.materials) != len(MATERIALS) or {m for m, _ in state.materials} != set(MATERIALS)
                or any(type(q) is not int or not 0 <= q <= 2**63 - 1 for _, q in state.materials)
                or type(state.crafting_sequence) is not int or state.crafting_sequence < 0
                or len(set(state.legendary_library)) != len(state.legendary_library)
                or any(id not in LEGENDARY_POWERS for id in state.legendary_library)):
            raise PersistenceError('Invalid crafting resources/library/sequence')
        Progression(state.level, state.experience)
        from scriptfall.game.paragon import Paragon
        Paragon(state.paragon_level, state.paragon_xp, state.paragon_allocations)
        if state.level < LEVEL_CAP and (state.paragon_level or state.paragon_xp):
            raise ValueError('Paragon requires normal level cap')
        from scriptfall.game.attributes import validate_allocations
        validate_allocations(state.level, state.attribute_allocations)
        from scriptfall.game.talents import validate_allocations as validate_talents
        validate_talents(state.class_id, state.level, state.talent_allocations)
        validate_records(state.build_presets, state.character_id, state.class_id)
        if state.class_id in CLASSES:
            from scriptfall.game.combat.actions import SkillBook
            if len(dict(state.skill_ranks)) != len(state.skill_ranks):
                raise PersistenceError('Duplicate saved skill ranks')
            legacy = state.skill_points is None and not state.skill_ranks and not state.skill_slots
            if not legacy and (state.skill_points is None or not state.skill_ranks or len(state.skill_slots) != 4):
                raise PersistenceError('Incomplete saved skill build')
            board = saved_gem_board(state)
            if board.class_id != state.class_id or (not legacy and tuple(board.bindings) != state.skill_slots):
                raise PersistenceError('Saved gem board does not match character or quick bindings')
            SkillBook(CLASSES[state.class_id].skills, level=state.level, class_id=state.class_id,
                      ranks=dict(state.skill_ranks), slots=list(board.bindings), skill_points=state.skill_points,
                      board=board)
        if state.class_id not in CLASSES or not state.name:
            raise PersistenceError('Invalid character class/name')
        if _timestamp(state.last_played_at) < _timestamp(state.created_at):
            raise PersistenceError('Invalid character timestamps')
        if not all(type(v) is int for v in (state.seed, state.entered_runs, state.completed_runs)):
            raise PersistenceError('Invalid character counters/seed')
        checked_seed(state.seed)
        if not 0 <= state.completed_runs <= state.entered_runs:
            raise PersistenceError('Invalid dungeon counters')
        validate_preferences(state.preferences)
        positions = [position for position, _ in state.inventory]
        slots = [slot for slot, _ in state.equipment]
        if (len(positions) != len(set(positions)) or any(type(p) is not int or not 0 <= p < Inventory().capacity for p in positions)
                or len(slots) != len(set(slots))):
            raise PersistenceError('Invalid inventory/equipment positions')
        stash_positions = [p for p, _ in state.stash]
        if len(stash_positions) != len(set(stash_positions)) or any(type(p) is not int or not 0 <= p < 60 for p in stash_positions):
            raise PersistenceError('Invalid stash positions or capacity')
        items = [item for _, item in state.inventory + state.equipment + state.stash]
        if len({item.id for item in items}) != len(items):
            raise PersistenceError('Duplicate item ownership')
        for item in items:
            restored = reconstruct_item(item.id, item.base_id, item.rarity, item.item_level, item.affixes, item.legendary_power_id, item.reroll_slot, item.reroll_count, item.power_changed, item.enhancement_level, item.set_id, item.set_piece_id, item.protected)
            if restored != item:
                raise PersistenceError(f'Saved modifiers differ from definitions: {item.id}')
        for slot, item in state.equipment:
            if EquipmentSlot(slot) not in BASE_ITEMS[item.base_id].allowed_slots:
                raise PersistenceError(f'Incompatible equipped item: {slot}')
        if (len(set(state.waypoints)) != len(state.waypoints)
                or any(not isinstance(w, str) or not w for w in state.waypoints)):
            raise PersistenceError('Invalid waypoint records')
        if _history is None or not _history.matches(state):
            _validate_run_history(state, previous=_history)
    except (ValueError, TypeError, AttributeError, OverflowError) as error:
        if isinstance(error, PersistenceError):
            raise
        raise PersistenceError(f'Invalid save content: {error}') from error


def restore(state: SaveState, *, loot_profiles=None) -> Simulation:
    validate(state)
    game = Simulation(state.class_id, state.seed, start='town', loot_namespace=UUID(state.character_id).int,
                      progression=Progression(state.level, state.experience), loot_profiles=loot_profiles)
    game.configure_loot(state.preferences)
    game.character_id, game.character_name = state.character_id, state.name
    game.talents.allocations = game.skills.talent_allocations = state.talent_allocations
    game.presets.records = state.build_presets
    from scriptfall.game.attributes import allocation_modifiers
    from scriptfall.game.paragon import Paragon
    game.paragon = Paragon(state.paragon_level, state.paragon_xp, state.paragon_allocations)
    game.player.stats.set_paragon_modifiers(game.paragon.modifiers())
    game.attributes.allocations = state.attribute_allocations
    game.player.stats.set_allocation_modifiers(allocation_modifiers(state.class_id, state.attribute_allocations))
    if state.skill_points is not None:
        game.skills.ranks = dict(state.skill_ranks)
        game.skills.skill_points = state.skill_points
    game.skills.restore_board(saved_gem_board(state))
    game.economy.wallet.gain(state.gold)
    game.economy.sequence = state.economy_sequence
    game.sync_effect_stats()
    for position, item in state.stash:
        game.items.stash.add(item, position=position)
    for position, item in state.inventory:
        game.items.inventory.add(item, position=position)
    for slot, item in state.equipment:
        staging = Inventory()
        staging.add(item)
        game.items.equipment.equip(staging, item.id, slot)
    game.player.stats.set_equipment_modifiers(game.items.equipment.modifiers())
    game.sync_powers()
    game.player.hp = game.player.max_hp
    game.player.stats.resource = game.player.stats.derived.max_resource
    game.world.run = state.entered_runs
    game.world.completed_runs = state.completed_runs
    game.crafting.balances.update(state.materials)
    for id, quantity, cooldown in state.consumables:
        game.consumables.quantities[id] = quantity
        game.consumables.cooldowns[id] = cooldown
    game.crafting.unlocked = set(state.legendary_library)
    game.crafting.sequence = state.crafting_sequence
    game.world.normal_completed = {r.tier for r in state.runs if r.returned_to_town and not r.failed and not r.challenge}
    game.world.challenges_completed = {r.challenge for r in state.runs if r.returned_to_town and not r.failed and r.challenge}
    return game


def logical_snapshot(state: SaveState) -> tuple:
    """Stable test/debug comparison; last-played timestamps are intentionally excluded."""
    return (state.character_id, state.name, state.class_id, state.created_at, state.seed,
            state.entered_runs, state.completed_runs, state.inventory, state.equipment,
            state.waypoints, state.runs, state.preferences, state.level, state.experience, state.materials, state.legendary_library, state.crafting_sequence, state.skill_points, state.skill_ranks, state.skill_slots, state.gold, state.economy_sequence, state.consumables, state.attribute_allocations, state.build_presets, state.paragon_level, state.paragon_xp, state.paragon_allocations, state.stash, state.talent_allocations, saved_gem_board(state))
