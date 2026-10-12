"""Application lifecycle: safe tick-boundary saves, preferences and run history."""
from collections.abc import Iterable
from dataclasses import fields, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import monotonic
from uuid import uuid4
from scriptfall.game.seeds import checked_seed
from scriptfall.game.simulation import Simulation
from scriptfall.persistence import MissingCharacterError, PersistenceError
from scriptfall.persistence.database import DEFAULT_DATABASE, Database
from scriptfall.persistence.mappers import Preferences, RunRecord, SaveState, now, restore
from scriptfall.persistence.repositories import SaveRepository, _preference_fields


class Application:
    def __init__(self, database: Database, state: SaveState) -> None:
        self.database = database
        self.repository = SaveRepository(database)
        self.state = state
        self.repository._loaded_timestamps[state.character_id] = state.last_played_at
        self.repository._committed_runs = (state.character_id, state.last_played_at, state.runs)
        self.preferences = state.preferences
        self.simulation = self._restore_simulation()
        try:
            self._last_timestamp = datetime.fromisoformat(state.last_played_at).astimezone(timezone.utc)
        except OverflowError as error:
            raise PersistenceError('Saved timestamp is outside the supported UTC range') from error
        if self._last_timestamp == datetime.max.replace(tzinfo=timezone.utc):
            raise PersistenceError('Saved timestamp cannot advance within the supported UTC range')
        self.runs = list(state.runs)
        self.waypoints = state.waypoints
        self._observed_run = state.entered_runs
        self._observed_completed = state.completed_runs
        self._observed_progression = (state.level, state.experience)
        self._observed_ownership = self._ownership()
        self._revision = self._persisted_revision = 0
        self._retry_at = 0
        self._retry_time = 0.0
        self._last_save_error = None
        self._invalidation_reason = None
        self._pending_preference_fields: set[str] = set()

    def _restore_simulation(self) -> Simulation:
        """Restore the character and attach application-owned persistence services."""
        game = restore(self.state)
        game.configure_loot(self.preferences)
        persist = self._save_transaction
        game.economy.persist = persist
        game.talents.persist = persist
        game.attributes.persist = persist
        game.paragon.persist = persist
        game.presets.persist = persist
        game.skills.persist = persist
        game.items.persist_stash = persist
        return game

    def _save_transaction(self) -> bool:
        """Leave rollback of provisional state to the initiating gameplay domain."""
        return self.save(transaction=True)

    def _discard_encounter(self) -> None:
        """Release transient state before replacing the simulation or closing its host."""
        game = self.simulation
        game.evade.clear_window()
        game.reset_mechanics()
        game.sync_effect_stats()
        game.minions.clear(game)
        game.world.objective = None
        game.commands.drain()

    @property
    def invalidated(self) -> bool:
        return self._invalidation_reason is not None

    @property
    def invalidation_reason(self) -> str | None:
        return self._invalidation_reason

    @property
    def pending_save(self) -> bool:
        return not self.invalidated and self._revision != self._persisted_revision

    @classmethod
    def open(cls, path: Path | str = DEFAULT_DATABASE, *, class_id: str | None = None,
             new: bool = False, seed: int | None = None, character_id: str | None = None,
             name: str = 'Player', log=print) -> 'Application':
        if seed is not None:
            try:
                seed = checked_seed(seed)
            except ValueError as error:
                raise PersistenceError(str(error)) from error
        database = Database(path, log)
        try:
            repository = SaveRepository(database)
            # A supplied identity is always a load request unless creation is explicit.
            # An empty database must not turn a stale selection into a new character.
            state = None if new else repository.load(character_id)
            if state is None:
                timestamp = now()
                state = SaveState(character_id or str(uuid4()), name.strip(), class_id or 'warrior',
                                  timestamp, timestamp, 0 if seed is None else seed, 0, 0, (), (), preferences=repository.preferences())
                # Validate and construct before writing a new active character.
                app = cls(database, state)
                state = app.capture()
                app.state = state
                app.repository.save(state, preference_fields=())
                app.simulation.logs.append(f'[Save] Created {state.class_id} character')
            else:
                if class_id is not None and class_id != state.class_id:
                    raise PersistenceError(f'Saved class is {state.class_id}; use --new --class {class_id} for a separate character')
                if seed is not None:
                    state = replace(state, seed=seed)
                app = cls(database, state)
                # Retain the loaded identity so another session's deletion cannot be undone.
                app.repository = repository
                app.simulation.logs.append(f'[Load] Loaded {app.simulation.class_definition.name}; '
                                           f'{len(state.inventory)} inventory items and {len(state.equipment)} equipment slots restored')
            return app
        except Exception:
            database.close()
            raise

    def _ownership(self) -> tuple:
        items = self.simulation.items
        return (self.simulation.paragon.view(), self.simulation.presets.records, self.simulation.attributes.allocations, items.inventory.slots(), items.stash.slots(), tuple((view.slot, view.item if view.item else None)
                                               for view in items.equipment.views()), tuple(self.simulation.crafting.balances.items()),
                tuple(sorted(self.simulation.crafting.unlocked)), self.simulation.crafting.sequence, self.simulation.skills.skill_points,
                tuple(sorted(self.simulation.skills.ranks.items())), tuple(self.simulation.skills.slots), self.simulation.economy.wallet.gold, self.simulation.economy.sequence, tuple(self.simulation.consumables.quantities.items()))

    def _timestamp(self) -> str:
        """Keep save revisions and run chronology increasing across clock corrections."""
        try:
            current = datetime.fromisoformat(now()).astimezone(timezone.utc)
            timestamp = max(current, self._last_timestamp + timedelta(microseconds=1))
        except OverflowError as error:
            raise PersistenceError('Save timestamp is outside the supported UTC range') from error
        if timestamp == datetime.max.replace(tzinfo=timezone.utc):
            raise PersistenceError('Save timestamp cannot advance within the supported UTC range')
        self._last_timestamp = timestamp
        return timestamp.isoformat()

    def _observe(self) -> bool:
        game = self.simulation
        changed = False
        if game.world.run != self._observed_run:
            self.runs.append(RunRecord(str(uuid4()), game.world.run, game.world.layout.seed,
                                       game.class_definition.id, self._timestamp(), tier=game.world.layout.tier, level_at_start=game.progression.level, theme=game.world.layout.theme, challenge=game.world.layout.challenge))
            self._observed_run = game.world.run
            changed = True
        if self.runs:
            boss_dead = game.world.boss_defeated_run == self.runs[-1].number or any(o.kind == 'exit' and o.state == 'active' for o in game.world.objects.values())
            if boss_dead and not self.runs[-1].boss_defeated:
                self.runs[-1] = replace(self.runs[-1], boss_defeated=True)
                changed = True
        if game.world.completed_runs != self._observed_completed:
            self.runs[-1] = replace(self.runs[-1], boss_defeated=True, returned_to_town=True, completed_at=self._timestamp(), level_at_completion=game.progression.level)
            self._observed_completed = game.world.completed_runs
            changed = True
        if game.world.failed_run_number and self.runs and self.runs[-1].number == game.world.failed_run_number and not self.runs[-1].failed:
            self.runs[-1] = replace(self.runs[-1], failed=True, completed_at=self._timestamp(), level_at_completion=game.progression.level)
            changed = True
        if changed:
            self._revision += 1
        return changed

    def capture(self) -> SaveState:
        self._observe()
        game = self.simulation
        equipment = game.items.equipment.items()
        return replace(self.state, talent_allocations=game.talents.allocations, paragon_level=game.paragon.level, paragon_xp=game.paragon.xp, paragon_allocations=game.paragon.allocations, build_presets=game.presets.records, attribute_allocations=game.attributes.allocations, last_played_at=self._timestamp(), seed=game.seed,
                       entered_runs=game.world.run, completed_runs=game.world.completed_runs,
                       inventory=game.items.inventory.slots(), equipment=equipment, stash=game.items.stash.slots(),
                       preferences=self.preferences, waypoints=tuple(sorted(self.waypoints)), runs=tuple(self.runs),
                       level=game.progression.level, experience=game.progression.xp, materials=tuple(game.crafting.balances.items()),
                       legendary_library=tuple(sorted(game.crafting.unlocked)), crafting_sequence=game.crafting.sequence,
                       skill_points=game.skills.skill_points, skill_ranks=tuple(sorted(game.skills.ranks.items())),
                       skill_slots=tuple(game.skills.slots), gold=game.economy.wallet.gold, economy_sequence=game.economy.sequence,
                       consumables=tuple((v.definition.id, v.quantity, v.remaining_cooldown) for v in game.consumables.views()))

    def save(self, *, transaction: bool = False) -> bool:
        if self.invalidated:
            return False
        # Transaction domains own rollback of provisional state. Never queue that state
        # for retry; normal retries always capture the latest live state.
        if not transaction and not self.pending_save:
            self._revision += 1
        try:
            state = self.capture()
            selected = self._pending_preference_fields | {
                field.name for field in fields(Preferences)
                if getattr(self.preferences, field.name) != getattr(self.state.preferences, field.name)}
            self.repository.save(state, preference_fields=selected)
            self.state = state
            self._pending_preference_fields.clear()
            self._observed_ownership = self._ownership()
            self._observed_progression = (self.simulation.progression.level, self.simulation.progression.xp)
            self._persisted_revision = self._revision
            self._retry_at = 0
            self._retry_time = 0.0
            self._last_save_error = None
            self.simulation.logs.append('[Save] Character saved')
            return True
        except MissingCharacterError as error:
            self._invalidation_reason = 'This character is no longer in the save. Return to Title or Quit.'
            self._retry_at = 0
            self._retry_time = 0.0
            self._last_save_error = str(error)
            self.simulation.halt()
            self.simulation.logs.append(f'[Save] Character session ended: {error}. {self.invalidation_reason}')
            return False
        except PersistenceError as error:
            self._retry_at = self.simulation.ticks + 60
            self._retry_time = monotonic() + 1.0
            if str(error) != self._last_save_error:
                self.simulation.logs.append(f'[Save] Failed: {error}')
                self._last_save_error = str(error)
            return False

    def tick(self) -> None:
        if self.invalidated:
            self.simulation.commands.drain()
            return
        self.simulation.tick()
        self._finish_commands()

    def flush_management(self) -> None:
        if self.invalidated:
            self.simulation.commands.drain()
            return
        self.simulation.flush_management()
        self._finish_commands()

    def _finish_commands(self) -> None:
        if self.invalidated:
            self.simulation.commands.drain()
            return
        self._observe()
        fingerprint = self._ownership()
        if (fingerprint != self._observed_ownership or
                self._observed_progression != (self.simulation.progression.level, self.simulation.progression.xp)):
            self._revision += 1
            self._observed_ownership = fingerprint
            self._observed_progression = (self.simulation.progression.level, self.simulation.progression.xp)
        # Management panels freeze ticks, but pending durable state still retries.
        if self.pending_save and (self.simulation.ticks >= self._retry_at or
                                  monotonic() >= self._retry_time):
            self.save()

    def set_preferences(self, *, automation: bool | None = None, show_log: bool | None = None,
                        editor_visible: bool | None = None, console_visible: bool | None = None,
                        presentation: Preferences | None = None,
                        preference_fields: Iterable[str] = ()) -> None:
        """Save local setting changes, including explicitly reaffirmed field values."""
        if self.invalidated:
            return
        explicit = {name: value for name, value in dict(automation=automation, show_log=show_log,
                    editor_visible=editor_visible, console_visible=console_visible).items() if value is not None}
        updated = replace(presentation or self.preferences, **explicit)
        selected = _preference_fields(preference_fields) | explicit.keys() | {
            field.name for field in fields(Preferences)
            if getattr(updated, field.name) != getattr(self.preferences, field.name)}
        self.preferences = updated
        self._pending_preference_fields.update(selected)
        self.simulation.configure_loot(self.preferences)
        self.save()

    def restart(self) -> None:
        """End the transient encounter and retain the current persistent build."""
        if self.invalidated:
            raise MissingCharacterError(self.state.character_id, self.invalidation_reason)
        if not self.save():
            raise PersistenceError('Cannot restart: save failed')
        self._discard_encounter()
        self.simulation = self._restore_simulation()
        self._observed_ownership = self._ownership()
        self.simulation.logs.append('[Load] Restarted in town with saved equipment')

    def close(self) -> bool:
        try:
            return self.save()
        finally:
            self._discard_encounter()
            self.database.close()
