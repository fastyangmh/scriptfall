"""One small repository: exact rows in, validated detached save data out."""
from scriptfall.persistence.models import BuildPresetRow
from scriptfall.game.presets import BuildPreset
from collections.abc import Iterable
import json
from dataclasses import dataclass, fields
from sqlalchemy import Integer, select, type_coerce
from sqlalchemy.exc import SQLAlchemyError
from scriptfall.game.items.models import RolledAffix
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.persistence import MissingCharacterError, PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import Preferences, RunRecord, SaveState, _ValidatedRunHistory, _timestamp, reconstruct_item, validate
from scriptfall.persistence.models import (Character, Item, Affix, InventorySlot,
    EquipmentSlotRow, StashSlot, Waypoint, DungeonRun, Setting, MaterialBalance, LegendaryUnlock)


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('Duplicate saved JSON key')
    return result


def _preference_fields(selected: Iterable[str] | None) -> frozenset[str]:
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
class CharacterSummary:
    """Detached, read-only identity and progress for character selection."""

    character_id: str
    name: str
    class_id: str
    level: int
    created_at: str
    last_played_at: str
    gold: int


class SaveRepository:
    def __init__(self, database: Database) -> None:
        self.database = database
        self._loaded_timestamps = {}
        self._known_characters = set()
        self._committed_runs = None
        self._validated_history = None

    def save_preferences(self, preferences, *, preference_fields: Iterable[str] | None = None):
        # Validate through a detached temporary state; no character is created.
        from scriptfall.persistence.mappers import now
        from uuid import uuid4
        stamp = now()
        validate(SaveState(str(uuid4()), 'Preferences', 'warrior', stamp, stamp,
                           0, 0, 0, (), (), preferences=preferences))
        selected = _preference_fields(preference_fields)
        try:
            with self.database.sessions.begin() as session:
                for field in fields(Preferences):
                    if field.name in selected:
                        session.merge(Setting(key=field.name, value_json=json.dumps(getattr(preferences, field.name))))
        except SQLAlchemyError as error:
            raise PersistenceError(f'Cannot save preferences: {error}') from error

    def preferences(self):
        try:
            with self.database.sessions() as session:
                settings = {r.key: json.loads(r.value_json) for r in session.scalars(select(Setting))}
                result = Preferences(**{f.name: settings.get(f.name, f.default) for f in fields(Preferences)})
            from scriptfall.persistence.mappers import now
            stamp = now()
            validate(SaveState('00000000-0000-4000-8000-000000000001', 'Preferences', 'warrior',
                               stamp, stamp, 0, 0, 0, (), (), preferences=result))
            return result
        except (SQLAlchemyError, ValueError, TypeError, OverflowError) as error:
            raise PersistenceError(f'Cannot load preferences: {error}') from error

    def characters(self):
        return tuple((entry.character_id, entry.name, entry.class_id, entry.level)
                     for entry in self.character_summaries())

    def character_summaries(self) -> tuple[CharacterSummary, ...]:
        """Read summaries without loading ownership or changing active selection."""
        try:
            with self.database.sessions() as session:
                return tuple(CharacterSummary(c.id, c.name, c.class_id, c.level,
                    c.created_at, c.last_played_at, c.gold) for c in session.scalars(
                    select(Character).order_by(Character.last_played_at.desc(), Character.id)))
        except SQLAlchemyError as error:
            raise PersistenceError(f'Cannot list saved characters: {error}') from error

    def delete_character(self, character_id: str) -> None:
        """Delete owned progress and repair the active selection in one transaction."""
        try:
            with self.database.sessions.begin() as session:
                character = session.get(Character, character_id)
                if character is None:
                    raise MissingCharacterError(character_id)
                active = session.get(Setting, 'active_character')
                if active is not None and json.loads(active.value_json) == character_id:
                    replacement = session.scalar(select(Character.id)
                        .where(Character.id != character_id)
                        .order_by(Character.last_played_at.desc(), Character.id).limit(1))
                    if replacement is None:
                        session.delete(active)
                    else:
                        active.value_json = json.dumps(replacement)
                # Foreign keys cascade through every owned table, including item affixes.
                session.delete(character)
            self._known_characters.add(character_id)
            self._loaded_timestamps.pop(character_id, None)
            if self._committed_runs is not None and self._committed_runs[0] == character_id:
                self._committed_runs = None
            if self._validated_history is not None and self._validated_history.character_id == character_id:
                self._validated_history = None
        except MissingCharacterError as error:
            raise MissingCharacterError(error.character_id, f'Cannot delete character: {error}') from error
        except (SQLAlchemyError, PersistenceError, ValueError, TypeError) as error:
            raise PersistenceError(f'Cannot delete character: {error}') from error

    def check_all(self):
        """Validate characters and global settings without changing selection."""
        for character_id, *_ in self.characters():
            self.load(character_id)
        if self.load() is None:
            # Settings survive deleting the last character. An empty save still
            # needs their validation before an audit or import can accept it.
            self.preferences()

    def load(self, character_id: str | None = None) -> SaveState | None:
        try:
            with self.database.sessions.begin() as session:
                settings = {row.key: json.loads(row.value_json) for row in session.scalars(select(Setting))}
                active = character_id if character_id is not None else settings.get('active_character')
                if active is None:
                    if session.scalar(select(Character.id).limit(1)) is not None:
                        raise PersistenceError('Characters exist but active character is missing')
                    return None
                if not isinstance(active, str):
                    raise PersistenceError('Invalid active character setting')
                character = session.get(Character, active)
                if character is None:
                    if character_id is None:
                        raise PersistenceError('Active character does not exist')
                    raise MissingCharacterError(active, 'Active character does not exist')
                preferences = Preferences(**{field.name: settings.get(field.name, field.default)
                                             for field in fields(Preferences)})
                items = {}
                rolls = {}
                for affix in session.scalars(select(Affix).join(Item, Affix.item_id == Item.id)
                        .where(Item.character_id == active).order_by(Affix.item_id, Affix.position)):
                    rolls.setdefault(affix.item_id, []).append(affix)
                for row in session.scalars(select(Item).where(Item.character_id == active)):
                    affixes = rolls.get(row.id, [])
                    if [a.position for a in affixes] != list(range(len(affixes))):
                        raise PersistenceError(f'Invalid affix ordering for {row.id}')
                    items[row.id] = reconstruct_item(row.id, row.base_id, row.rarity, row.item_level,
                                                    tuple(RolledAffix(a.definition_id, a.tier, a.value) for a in affixes), row.legendary_power_id, row.reroll_slot, row.reroll_count, row.power_changed, row.enhancement_level, row.set_id, row.set_piece_id, row.protected)
                def owned_item(item_id):
                    if item_id not in items:
                        raise PersistenceError(f'Ownership references missing or foreign item: {item_id}')
                    return items[item_id]
                inventory = tuple((r.position, owned_item(r.item_id)) for r in session.scalars(
                    select(InventorySlot).where(InventorySlot.character_id == active).order_by(InventorySlot.position)))
                equipment = tuple((EquipmentSlot(r.slot), owned_item(r.item_id)) for r in session.scalars(
                    select(EquipmentSlotRow).where(EquipmentSlotRow.character_id == active)))
                equipment = tuple(sorted(equipment, key=lambda pair: list(EquipmentSlot).index(pair[0])))
                stash = tuple((r.position, owned_item(r.item_id)) for r in session.scalars(
                    select(StashSlot).where(StashSlot.character_id == active).order_by(StashSlot.position)))
                if {item.id for _, item in inventory + equipment + stash} != set(items):
                    raise PersistenceError('Saved items have missing ownership records')
                waypoints = tuple(session.scalars(select(Waypoint.waypoint_id).where(Waypoint.character_id == active).order_by(Waypoint.waypoint_id)))
                runs = []
                # Boolean's result processor would turn corrupt values such as 7 into
                # True. Read the raw SQLite flags alongside the ORM row, without a
                # SQL CAST that could itself normalize malformed stored values.
                flags = (DungeonRun.boss_defeated, DungeonRun.returned_to_town, DungeonRun.failed)
                query = select(DungeonRun, *(type_coerce(flag, Integer).label('raw_' + flag.key) for flag in flags)).where(
                    DungeonRun.character_id == active).order_by(DungeonRun.run_number)
                for r, boss, returned, failed in session.execute(query):
                    if any(type(flag) is not int or flag not in (0, 1) for flag in (boss, returned, failed)):
                        raise PersistenceError('Invalid stored dungeon history flags')
                    runs.append(RunRecord(r.id, r.run_number, r.seed, r.class_id, r.started_at, r.completed_at,
                        bool(boss), bool(returned), r.tier, r.level_at_start, r.level_at_completion,
                        bool(failed), r.theme, r.challenge))
                runs = tuple(runs)
                from scriptfall.game.crafting import MATERIALS
                quantities = {r.material_id: r.quantity for r in session.scalars(select(MaterialBalance).where(MaterialBalance.character_id == active))}
                library = tuple(session.scalars(select(LegendaryUnlock.legendary_power_id).where(LegendaryUnlock.character_id == active).order_by(LegendaryUnlock.legendary_power_id)))
                build = json.loads(character.skill_build_json, object_pairs_hook=_unique_object) if character.skill_build_json is not None else None
                if build is not None and (not isinstance(build, dict) or set(build) not in ({'points', 'ranks', 'slots'}, {'points', 'ranks', 'slots', 'talents'})
                    or not isinstance(build['ranks'], dict) or not isinstance(build['slots'], list)):
                    raise PersistenceError('Invalid saved skill build')
                talents = build.get('talents', {}) if build is not None else {}
                if not isinstance(talents, dict):
                    raise PersistenceError('Invalid saved Talents')
                from scriptfall.game.consumables import CONSUMABLES
                consumables = json.loads(character.consumables_json, object_pairs_hook=_unique_object)
                if not isinstance(consumables, dict) or any(id not in CONSUMABLES for id in consumables):
                    raise PersistenceError('Invalid saved consumables')
                from scriptfall.game.attributes import ATTRIBUTE_IDS
                def allocation_object(pairs):
                    result = dict(pairs)
                    if len(result) != len(pairs):
                        raise PersistenceError("Duplicate saved attribute IDs")
                    return result
                allocations = json.loads(character.attribute_allocations_json, object_pairs_hook=allocation_object)
                if not isinstance(allocations, dict) or (allocations and set(allocations) != set(ATTRIBUTE_IDS)):
                    raise PersistenceError("Invalid saved attribute allocations")
                allocations = tuple((id, allocations.get(id, 0)) for id in ATTRIBUTE_IDS)
                from scriptfall.game.paragon import NODES
                paragon = json.loads(character.paragon_json, object_pairs_hook=allocation_object)
                if (not isinstance(paragon, dict) or set(paragon) != {'level', 'xp', 'allocations'}
                        or not isinstance(paragon['allocations'], dict) or set(paragon['allocations']) != set(NODES)):
                    raise PersistenceError('Invalid saved Paragon structure')
                stacks = tuple((id, *consumables.get(id, [0, 0.])) for id in CONSUMABLES)
                presets = []
                for row in session.scalars(select(BuildPresetRow).where(BuildPresetRow.character_id == active).order_by(BuildPresetRow.position)):
                    payload = json.loads(row.payload_json, object_pairs_hook=allocation_object)
                    if (not isinstance(payload, dict) or not {'version', 'allocations', 'ranks', 'slots'} <= set(payload) or set(payload) - {'version', 'allocations', 'ranks', 'slots', 'equipment', 'talents'} or
                            not isinstance(payload['allocations'], list) or not isinstance(payload['ranks'], list) or
                            not isinstance(payload['slots'], list)):
                        raise PersistenceError('Invalid preset payload structure')
                    presets.append(BuildPreset(row.id, row.name, row.character_id, row.class_id,
                        tuple(tuple(p) for p in payload['allocations']), tuple(tuple(p) for p in payload['ranks']),
                        tuple(payload['slots']), payload['version'],
                        tuple(tuple(entry) for entry in payload['equipment']) if payload.get('equipment') is not None else None,
                        tuple(tuple(entry) for entry in payload['talents']) if 'talents' in payload else None))
                state = SaveState(character.id, character.name, character.class_id, character.created_at,
                                  character.last_played_at, character.seed, character.entered_runs, character.completed_runs,
                                  inventory, equipment, waypoints, runs, preferences, character.level, character.experience,
                                  tuple((m, quantities.get(m, 0)) for m in MATERIALS), library, character.crafting_sequence,
                                  build['points'] if build is not None else None,
                                  tuple(sorted(build['ranks'].items())) if build is not None else (),
                                  tuple(build['slots']) if build is not None else (), character.gold, character.economy_sequence, stacks, allocations, tuple(presets), paragon['level'], paragon['xp'], tuple((id, paragon['allocations'][id]) for id in NODES), stash, tuple(sorted(talents.items())))
                validate(state)
            # The caller keeps its previous state if the read transaction fails
            # to commit. Do not acknowledge newer timestamps or history until
            # that boundary succeeds, or a later stale save could overwrite it.
            self._loaded_timestamps[state.character_id] = state.last_played_at
            self._known_characters.add(state.character_id)
            self._committed_runs = (state.character_id, state.last_played_at, state.runs)
            self._validated_history = _ValidatedRunHistory.from_state(state)
            return state
        except MissingCharacterError as error:
            raise MissingCharacterError(error.character_id, f'Cannot load save: {error}') from error
        except (SQLAlchemyError, ValueError, KeyError, TypeError, OverflowError) as error:
            raise PersistenceError(f'Cannot load save: {error}') from error

    def save(self, state: SaveState, *, preference_fields: Iterable[str] | None = None) -> None:
        """Commit character state and the explicitly selected global preferences."""
        validate(state, _history=self._validated_history)
        selected = _preference_fields(preference_fields)
        try:
            with self.database.sessions.begin() as session:
                existing = session.get(Character, state.character_id)
                if existing is None and state.character_id in self._known_characters:
                    raise MissingCharacterError(state.character_id, 'Deleted character cannot be saved')
                if existing is not None and (existing.class_id != state.class_id or existing.created_at != state.created_at):
                    raise PersistenceError('Character identity cannot be overwritten')
                if (existing is not None and state.character_id in self._loaded_timestamps
                        and existing.last_played_at != self._loaded_timestamps[state.character_id]):
                    raise PersistenceError('Stale reader cannot overwrite newer character state')
                if existing is not None and _timestamp(existing.last_played_at) > _timestamp(state.last_played_at):
                    raise PersistenceError('Stale save cannot overwrite newer character state')
                committed_stamp = existing.last_played_at if existing is not None else None
                session.merge(Character(id=state.character_id, name=state.name, class_id=state.class_id,
                    created_at=state.created_at, last_played_at=state.last_played_at, seed=state.seed,
                    entered_runs=state.entered_runs, completed_runs=state.completed_runs, level=state.level, experience=state.experience, crafting_sequence=state.crafting_sequence, gold=state.gold, economy_sequence=state.economy_sequence,
                    paragon_json=json.dumps({'level': state.paragon_level, 'xp': state.paragon_xp, 'allocations': dict(state.paragon_allocations)}),
                    attribute_allocations_json=json.dumps(dict(state.attribute_allocations)),
                    consumables_json=json.dumps({id: [q, cd] for id, q, cd in state.consumables}),
                    skill_build_json=json.dumps({'points': state.skill_points, 'ranks': dict(state.skill_ranks),
                                                 'slots': state.skill_slots, **({'talents': dict(state.talent_allocations)} if state.talent_allocations else {})}, sort_keys=True) if state.skill_points is not None else None))
                session.flush()
                def owned(model):
                    return select(model).where(model.character_id == state.character_id)
                self._sync_rows(session, BuildPresetRow, owned(BuildPresetRow), [dict(
                    id=recipe.id, character_id=state.character_id, position=position,
                    name=recipe.name, class_id=recipe.class_id, payload_json=json.dumps({
                        'version': recipe.format_version, 'allocations': recipe.attribute_allocations,
                        'ranks': recipe.skill_ranks, 'slots': recipe.skill_slots,
                        **({'equipment': recipe.equipment} if recipe.equipment_captured else {}),
                        **({'talents': recipe.talents} if recipe.talents is not None else {})}, ensure_ascii=False))
                    for position, recipe in enumerate(state.build_presets)])
                self._save_items(session, state)
                for model, collection, key in ((InventorySlot, state.inventory, 'position'),
                        (StashSlot, state.stash, 'position'), (EquipmentSlotRow, state.equipment, 'slot')):
                    self._sync_rows(session, model, owned(model), [dict(
                        character_id=state.character_id, item_id=item.id,
                        **{key: position.value if key == 'slot' else position}) for position, item in collection])
                self._sync_rows(session, Waypoint, owned(Waypoint), [dict(
                    character_id=state.character_id, waypoint_id=id) for id in state.waypoints])
                checkpoint = self._committed_runs
                prior = (checkpoint[2] if existing is not None and checkpoint is not None
                    and checkpoint[:2] == (state.character_id, committed_stamp) else None)
                self._save_runs(session, state, prior)
                self._sync_rows(session, MaterialBalance, owned(MaterialBalance), [dict(
                    character_id=state.character_id, material_id=id, quantity=q) for id, q in state.materials])
                self._sync_rows(session, LegendaryUnlock, owned(LegendaryUnlock), [dict(
                    character_id=state.character_id, legendary_power_id=id) for id in state.legendary_library])
                if existing is None:
                    # New saves keep explicit default rows, but creating another
                    # character must not overwrite settings changed since startup.
                    # The character write above already owns the SQLite write lock.
                    present = set(session.scalars(select(Setting.key)))
                    selected |= {field.name for field in fields(Preferences) if field.name not in present}
                values = [('active_character', state.character_id)] + [
                    (field.name, getattr(state.preferences, field.name)) for field in fields(Preferences)
                    if field.name in selected]
                self._sync_rows(session, Setting, select(Setting).where(Setting.key.in_([key for key, _ in values])),
                    [dict(key=key, value_json=json.dumps(value)) for key, value in values])
                session.flush()
            self._loaded_timestamps[state.character_id] = state.last_played_at
            self._known_characters.add(state.character_id)
            self._committed_runs = (state.character_id, state.last_played_at, state.runs)
            if self._validated_history is None or not self._validated_history.matches(state):
                self._validated_history = _ValidatedRunHistory.from_state(state)
        except MissingCharacterError as error:
            raise MissingCharacterError(error.character_id, f'Cannot save character: {error}') from error
        except (SQLAlchemyError, PersistenceError, ValueError, TypeError, OverflowError) as error:
            raise PersistenceError(f'Cannot save character: {error}') from error

    @staticmethod
    def _sync_rows(session, model, query, values):
        """Retain unchanged rows; release uniqueness before moves or replacements."""
        keys = tuple(column.name for column in model.__table__.primary_key)
        existing = {tuple(getattr(row, key) for key in keys): row for row in session.scalars(query)}
        desired = {tuple(value[key] for key in keys): value for value in values}
        for key, row in tuple(existing.items()):
            value = desired.get(key)
            if value is None or any(getattr(row, name) != v for name, v in value.items()):
                session.delete(row)
                del existing[key]
        session.flush()
        session.add_all(model(**value) for key, value in desired.items() if key not in existing)

    @classmethod
    def _save_items(cls, session, state):
        owned = state.inventory + state.equipment + state.stash
        existing = {row.id: row for row in session.scalars(select(Item).where(Item.character_id == state.character_id))}
        desired = {item.id for _, item in owned}
        for id, row in existing.items():
            if id not in desired:
                session.delete(row)
        for _, item in owned:
            values = dict(id=item.id, character_id=state.character_id, base_id=item.base_id,
                rarity=item.rarity.value, item_level=item.item_level, legendary_power_id=item.legendary_power_id,
                reroll_slot=item.reroll_slot, reroll_count=item.reroll_count, power_changed=item.power_changed,
                enhancement_level=item.enhancement_level, set_id=item.set_id,
                set_piece_id=item.set_piece_id, protected=item.protected)
            row = existing.get(item.id)
            if row is None:
                session.add(Item(**values))
            else:
                for name, value in values.items():
                    if getattr(row, name) != value:
                        setattr(row, name, value)
        session.flush()
        cls._sync_rows(session, Affix, select(Affix).join(Item, Affix.item_id == Item.id)
            .where(Item.character_id == state.character_id), [dict(item_id=item.id, position=position,
                definition_id=roll.definition_id, tier=roll.tier, value=roll.value)
                for _, item in owned for position, roll in enumerate(item.affixes)])

    @staticmethod
    def _save_runs(session, state: SaveState, previous=None) -> None:
        """A timestamp-checked committed checkpoint limits history reads to changes.

        Fresh repositories fall back to database comparison. Only successful load
        or commit acknowledges a checkpoint; rollback never advances it. A single
        character checkpoint is retained, including removals and number swaps.
        """
        if previous is not None and previous == state.runs:
            return
        desired = {run.id: run for run in state.runs}
        if previous is not None:
            prior = {run.id: run for run in previous}
            changed = sorted(id for id in prior.keys() | desired.keys()
                if (old := prior.get(id)) is not (new := desired.get(id)) and old != new)
            existing = {}
            for start in range(0, len(changed), 900):
                existing.update((row.id, row) for row in session.scalars(select(DungeonRun).where(
                    DungeonRun.character_id == state.character_id, DungeonRun.id.in_(changed[start:start+900]))))
            desired = {id: desired[id] for id in changed if id in desired}
        else:
            existing = {row.id: row for row in session.scalars(
                select(DungeonRun).where(DungeonRun.character_id == state.character_id))}
        # Release number uniqueness before inserts or renumbering, including swaps.
        for id, row in tuple(existing.items()):
            if id not in desired or row.run_number != desired[id].number:
                session.delete(row)
                del existing[id]
        session.flush()
        for run in desired.values():
            values = {field.name: getattr(run, field.name) for field in fields(RunRecord)
                      if field.name != 'number'}
            values['run_number'] = run.number
            values['character_id'] = state.character_id
            row = existing.get(run.id)
            if row is None:
                session.add(DungeonRun(**values))
            else:
                for name, value in values.items():
                    if getattr(row, name) != value:
                        setattr(row, name, value)
