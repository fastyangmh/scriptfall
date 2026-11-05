"""Character-owned build recipes, pure resolution and atomic town commands."""
from dataclasses import dataclass, fields, replace
from functools import lru_cache
from unicodedata import category, normalize
from uuid import UUID, uuid4
from scriptfall.game.attributes import ATTRIBUTE_IDS, available_points, allocation_modifiers
from scriptfall.game.classes import CLASSES
from scriptfall.game.gems import GemBoard, GemLayout
from scriptfall.game.immutable import value_hash, value_state
from scriptfall.game.skills import SKILLS, rank_requirement
from scriptfall.game.stats import Stats, StatModifier, calculate_stats

PRESET_LIMIT = 3
PRESET_FORMAT = 1
NAME_LIMIT = 24


def preset_name(value):
    if type(value) is not str or any(category(c).startswith('C') for c in value):
        raise ValueError('Preset name must be text without control characters')
    name = normalize('NFC', value).strip()
    if not 1 <= len(name) <= NAME_LIMIT:
        raise ValueError('Preset name must contain 1–24 characters')
    return name


@dataclass(frozen=True)
class BuildPreset:
    __hash__ = value_hash
    __getstate__ = value_state
    id: str
    name: str
    character_id: str
    class_id: str
    attribute_allocations: tuple[tuple[str, int], ...]
    skill_ranks: tuple[tuple[str, int], ...]
    skill_slots: tuple[str | None, ...]
    format_version: int = PRESET_FORMAT
    equipment: tuple[tuple[str, str, str], ...] | None = None
    talents: tuple[tuple[str, int], ...] | None = None
    gem_layout: GemLayout | None = None

    @property
    def equipment_captured(self):
        return self.equipment is not None


def validate_records(records, character_id, class_id):
    """Reject structural corruption; retain well-formed inapplicable recipes."""
    if type(records) is not tuple or len(records) > PRESET_LIMIT:
        raise ValueError('At most three presets per character')
    ids, names = set(), set()
    for recipe in records:
        if not isinstance(recipe, BuildPreset):
            raise ValueError('Invalid preset record')
        if type(recipe.id) is not str:
            raise ValueError('Invalid preset ID')
        UUID(recipe.id)
        UUID(recipe.character_id)
        if recipe.character_id != character_id or recipe.class_id != class_id:
            raise ValueError('Preset ownership/class mismatch')
        if recipe.name != preset_name(recipe.name):
            raise ValueError('Invalid normalized preset name')
        if recipe.id in ids or recipe.name.casefold() in names:
            raise ValueError('Duplicate preset ID or name')
        ids.add(recipe.id)
        names.add(recipe.name.casefold())
        if type(recipe.format_version) is not int or recipe.format_version < 1:
            raise ValueError('Invalid preset format version')
        if recipe.equipment is not None:
            from scriptfall.game.items.slots import EquipmentSlot
            if type(recipe.equipment) is not tuple or len(recipe.equipment) > len(EquipmentSlot):
                raise ValueError('Invalid preset equipment')
            equipment_slots, item_ids = set(), set()
            for entry in recipe.equipment:
                if type(entry) is not tuple or len(entry) != 3:
                    raise ValueError('Invalid preset equipment entry')
                slot, item_id, name = entry
                if (type(slot) is not str or slot not in EquipmentSlot or slot in equipment_slots or
                        type(item_id) is not str or item_id in item_ids or type(name) is not str or
                        not 1 <= len(name) <= 512 or any(category(c).startswith('C') for c in name)):
                    raise ValueError('Invalid or duplicate preset equipment identity')
                UUID(item_id)
                equipment_slots.add(slot)
                item_ids.add(item_id)
        if recipe.talents is not None:
            from scriptfall.game.talents import validate_allocations
            validate_allocations(class_id, 40, recipe.talents)
        for pairs, limit, minimum in ((recipe.attribute_allocations, 16, 0), (recipe.skill_ranks, 128, 1)):
            if type(pairs) is not tuple or len(pairs) > limit:
                raise ValueError('Invalid preset payload')
            seen = set()
            for pair in pairs:
                if type(pair) is not tuple or len(pair) != 2:
                    raise ValueError('Invalid preset payload entry')
                key, amount = pair
                if (type(key) is not str or not key or len(key) > 80 or
                        any(category(c).startswith('C') for c in key) or key in seen or
                        type(amount) is not int or not minimum <= amount <= 2**63-1):
                    raise ValueError('Invalid or duplicate preset content entry')
                seen.add(key)
        if (type(recipe.skill_slots) is not tuple or len(recipe.skill_slots) != 4 or
                any(s is not None and (type(s) is not str or not s or len(s) > 80 or
                    any(category(c).startswith('C') for c in s)) for s in recipe.skill_slots)):
            raise ValueError('Invalid preset slots')
        if recipe.gem_layout is not None:
            if not isinstance(recipe.gem_layout, GemLayout) or recipe.gem_layout.bindings != recipe.skill_slots:
                raise ValueError('Preset gem layout and quick bindings disagree')


@dataclass(frozen=True)
class ProposedBuild:
    skill_points: int
    attribute_points: int
    passive_modifiers: tuple[StatModifier, ...]
    allocation_modifiers: tuple[StatModifier, ...]
    gem_board: GemBoard
    equipped_ids: tuple[str, ...]


@lru_cache(maxsize=256)
def resolve_build(recipe, character_id, class_id, level, board=None):
    validate_records((recipe,), character_id, class_id)
    if recipe.format_version != PRESET_FORMAT:
        raise ValueError(f'Unsupported preset payload version: {recipe.format_version}')
    unknown = set(id for id, _ in recipe.attribute_allocations) - set(ATTRIBUTE_IDS)
    if unknown:
        raise ValueError("Unknown attribute ID: " + ", ".join(sorted(unknown)))
    points = available_points(level, recipe.attribute_allocations)
    from scriptfall.game.combat.actions import SkillBook
    defaults = SkillBook(CLASSES[class_id].skills, level=level, class_id=class_id)
    ranks = dict(recipe.skill_ranks)
    for skill_id, rank in recipe.skill_ranks:
        if skill_id not in defaults.catalog or skill_id not in SKILLS:
            raise ValueError(f'Unknown or other-class skill: {skill_id}')
        if not 1 <= rank <= SKILLS[skill_id].max_rank:
            raise ValueError(f'Invalid rank for {skill_id}: {rank}')
        # Free rank-one starter grants exist even before their unlock level.
        if level < rank_requirement(SKILLS[skill_id], rank) and (skill_id not in defaults.skill_ids or rank > 1):
            raise ValueError(f'{skill_id} requires level {rank_requirement(SKILLS[skill_id], rank)}')
    if any(ranks.get(s, 0) < 1 for s in defaults.skill_ids):
        raise ValueError('Preset is missing free starter skill grants')
    for index, skill_id in enumerate(recipe.skill_slots):
        if recipe.gem_layout is None and skill_id is not None and skill_id not in ranks:
            raise ValueError(f'Slot {index+1} skill is not learned: {skill_id}')
        if skill_id is not None and skill_id not in defaults.catalog:
            raise ValueError(f'Unknown or other-class skill: {skill_id}')
        if (recipe.gem_layout is None and skill_id is not None and level < SKILLS[skill_id].unlock_level and
                defaults.slots[index] != skill_id):
            raise ValueError(f'Slot {index+1}: {skill_id} requires level {SKILLS[skill_id].unlock_level}')
    remaining = defaults.skill_points - defaults.investment_cost(ranks)
    if remaining < 0:
        raise ValueError('Preset exceeds current skill-point budget')
    if recipe.talents is not None:
        from scriptfall.game.talents import validate_allocations
        validate_allocations(class_id, level, recipe.talents)
    current = board if board is not None else defaults.board
    # Only the layout belongs to a preset. Always resolve it against the live
    # character's gem stock and current shapes; never restore historical balances.
    layout = recipe.gem_layout
    if layout is None:
        try:
            layout = GemBoard.from_legacy(class_id, recipe.skill_slots, auto_cast=current.auto_cast).layout
            # Historical recipes never selected a shape. Use the currently owned
            # form, but still reject the recipe if that form cannot fit its anchor.
            forms = ((p.gem_id, current.selected_shape(p.gem_id, ranks)) for p in layout.placements)
            layout = replace(layout, shapes=tuple((key, form) for key, form in forms if form != 'base'))
        except ValueError as error:
            raise ValueError(f'Invalid skill build: {error}') from error
    target_board = current.with_layout(layout, learned=ranks)
    proposed = SkillBook(defaults.skill_ids, level=level, class_id=class_id, ranks=ranks,
                         slots=list(recipe.skill_slots), skill_points=remaining, board=target_board)
    return ProposedBuild(remaining, points, proposed.passive_modifiers(),
                         allocation_modifiers(class_id, recipe.attribute_allocations), target_board,
                         tuple(proposed.equipped_ids))


@dataclass(frozen=True)
class BuildPresetView:
    __hash__ = value_hash
    __getstate__ = value_state
    recipe: BuildPreset
    valid: bool
    reason: str
    matches_current: bool

    @property
    def id(self):
        return self.recipe.id

    @property
    def name(self):
        return self.recipe.name

    @property
    def equipment_captured(self):
        return self.recipe.equipment_captured


@dataclass(frozen=True)
class BuildPresetPreview:
    __hash__ = value_hash
    __getstate__ = value_state
    id: str
    name: str
    valid: bool
    reason: str
    attribute_changes: tuple[tuple[str, int, int], ...]
    rank_changes: tuple[tuple[str, int, int], ...]
    slot_changes: tuple[tuple[int, str | None, str | None], ...]
    attribute_points: int | None
    skill_points: int | None
    before: Stats
    after: Stats | None
    stat_changes: tuple[tuple[str, float, float], ...]
    equipment_captured: bool = False
    mode: str = "full"
    equipment_changes: tuple = ()
    equipment_reasons: tuple[str, ...] = ()
    resulting_sets: tuple = ()
    build_reason: str = ""
    talent_changes: tuple[tuple[str, int, int], ...] = ()
    talent_points: int | None = None
    talent_effects: tuple = ()
    gem_layout_before: GemLayout | None = None
    gem_layout_after: GemLayout | None = None


def preset_views(records, character_id, class_id, level, allocations, ranks, slots, equipment=(), talents=(), *, board=None):
    result = []
    for recipe in records:
        try:
            proposed = resolve_build(recipe, character_id, class_id, level, board)
            valid, reason = True, ''
        except ValueError as error:
            valid, reason = False, str(error)
        matches = (recipe.attribute_allocations == allocations and dict(recipe.skill_ranks) == dict(ranks)
                   and recipe.skill_slots == slots)
        if valid and board is not None:
            matches = matches and proposed.gem_board.layout == board.layout
        if recipe.talents is not None:
            matches = matches and dict(recipe.talents) == dict(talents)
        if recipe.equipment_captured:
            matches = matches and tuple((str(slot), item.id) for slot, item in equipment) == tuple(
                (slot, item_id) for slot, item_id, _ in recipe.equipment)
        result.append(BuildPresetView(recipe, valid, reason, valid and matches))
    return tuple(result)


def apply_mode(mode):
    if type(mode) is not str or mode not in ('full', 'build_only'):
        raise ValueError("Preset apply mode must be 'full' or 'build_only'")
    return mode


def preview_preset(state, preset_id, mode='full'):
    apply_mode(mode)
    recipe = next((v.recipe for v in state.build_presets if v.id == preset_id), None)
    if recipe is None:
        raise ValueError('Unknown preset ID for this character')
    plan, proposed, after = None, None, None
    resulting_sets, build_reason, errors = (), '', []
    try:
        proposed = resolve_build(recipe, state.character_id, state.class_id, state.progression.level, state.gem_board)
    except ValueError as error:
        build_reason = str(error)
        errors.append(build_reason)
    from scriptfall.game.talents import modifiers as talent_modifiers, validate_allocations as validate_talents, invalid_window_ids, NODES
    talents = state.talent_allocations if recipe.talents is None else recipe.talents
    base_modifiers = state.preset_base_modifiers
    if recipe.equipment_captured and mode == 'full':
        from scriptfall.game.preset_equipment import plan_equipment
        from scriptfall.game.items.sets import set_modifiers, equipped_sets
        try:
            validate_records((recipe,), state.character_id, state.class_id)
            plan = plan_equipment(recipe.equipment, state.inventory_slots,
                state.stash_slots, tuple((v.slot, v.item) for v in state.equipment if v.item),
                state.inventory_capacity, state.stash_capacity)
            errors.extend(plan.reasons)
            if not plan.reasons:
                base_modifiers = state.preset_intrinsic_modifiers
                base_modifiers += tuple(m for _, item in plan.equipment for m in item.modifiers) + set_modifiers(plan.equipment, state.class_id)
                resulting_sets = equipped_sets(plan.equipment, state.class_id)
        except ValueError as error:
            if str(error) not in errors:
                errors.append(str(error))
    if proposed is not None and not errors:
        try:
            from scriptfall.game.combat.effects import knight_position_modifiers
            position_modifiers = knight_position_modifiers(state.player.effects, state.player.position,
                proposed.equipped_ids, dict(recipe.skill_ranks))
            from scriptfall.game.combat.legendary import dedicated_effect
            active_ids = {getattr(item.legendary_power, 'id', None) for _, item in plan.equipment} if plan else set()
            temporary = tuple(m for effect in state.player.effects
                if effect.id not in invalid_window_ids(state.talent_allocations, talents) and not dedicated_effect(effect) and (effect.id != 'berserk' or effect.id in proposed.equipped_ids)
                and (plan is None or not effect.id.startswith('power:') or effect.id.removeprefix('power:').removesuffix(':cooldown') in active_ids)
                for m in effect.stat_modifiers)
            after = calculate_stats(state.base_stats, state.primary_stat, base_modifiers +
                                    proposed.passive_modifiers + temporary + proposed.allocation_modifiers + position_modifiers + talent_modifiers(talents))
        except ValueError as error:
            build_reason = str(error)
            errors.append(build_reason)
    reason = '; '.join(errors)
    def changes(old, new):
        old, new = dict(old), dict(new)
        return tuple((key, old.get(key, 0), new.get(key, 0)) for key in sorted(old.keys() | new.keys())
                     if old.get(key, 0) != new.get(key, 0))
    ranks = tuple((v.id, v.rank) for v in state.skill_catalog if v.rank)
    return BuildPresetPreview(recipe.id, recipe.name, after is not None, reason,
        changes(state.attribute_allocations, recipe.attribute_allocations), changes(ranks, recipe.skill_ranks),
        tuple((i, old, new) for i, (old, new) in enumerate(zip(state.skill_slots, recipe.skill_slots)) if old != new),
        proposed.attribute_points if proposed else None, proposed.skill_points if proposed else None,
        state.stats, after, tuple((f.name, getattr(state.stats, f.name), getattr(after, f.name))
                                 for f in fields(Stats) if after and getattr(state.stats, f.name) != getattr(after, f.name)),
        recipe.equipment_captured, mode, plan.changes if plan else (), plan.reasons if plan else (), resulting_sets, build_reason,
        changes(state.talent_allocations, talents),
        validate_talents(state.class_id,state.progression.level,talents) if proposed else None,
        tuple(NODES[id] for id,_ in talents if id in NODES),
        state.gem_board.layout if state.gem_board else None, proposed.gem_board.layout if proposed else None)


class BuildPresets:
    def __init__(self):
        self.records = ()
        self.persist = lambda: True

    def capture(self, game, id, name, capture_equipment=False):
        if type(capture_equipment) is not bool:
            raise ValueError('capture_equipment must be a bool')
        from scriptfall.game.items.views import item_view
        captured = tuple((str(slot), item.id, item_view(item).name) for slot, item in game.items.equipment.items()) if capture_equipment else None
        recipe = BuildPreset(id, preset_name(name), game.character_id, game.class_definition.id,
            game.attributes.allocations, tuple(sorted(game.skills.ranks.items())), tuple(game.skills.slots), equipment=captured, talents=game.talents.allocations, gem_layout=game.skills.board.layout)
        resolve_build(recipe, game.character_id, game.class_definition.id, game.progression.level, game.skills.board)
        return recipe

    def execute(self, game, command):
        from scriptfall.game.commands import (SaveBuildPreset, RenameBuildPreset, OverwriteBuildPreset,
                                             ApplyBuildPreset, DeleteBuildPreset)
        try:
            if game.world.kind != 'town' or game.player.hp <= 0:
                raise ValueError('Preset changes require a living character in town')
            recipe = None
            if not isinstance(command, SaveBuildPreset):
                recipe = next((p for p in self.records if p.id == command.preset_id), None)
                if recipe is None:
                    raise ValueError('Unknown preset ID for this character')
            proposed = None
            plan = None
            records = self.records
            if isinstance(command, SaveBuildPreset):
                if len(records) >= PRESET_LIMIT:
                    raise ValueError('At most three presets per character')
                recipe = self.capture(game, str(uuid4()), command.name, command.capture_equipment)
                records += (recipe,)
            elif isinstance(command, RenameBuildPreset):
                recipe = replace(recipe, name=preset_name(command.name))
                records = tuple(recipe if p.id == recipe.id else p for p in records)
            elif isinstance(command, OverwriteBuildPreset):
                recipe = self.capture(game, recipe.id, recipe.name, command.capture_equipment)
                records = tuple(recipe if p.id == recipe.id else p for p in records)
            elif isinstance(command, DeleteBuildPreset):
                records = tuple(p for p in records if p.id != recipe.id)
            elif isinstance(command, ApplyBuildPreset):
                apply_mode(command.mode)
                proposed = resolve_build(recipe, game.character_id, game.class_definition.id, game.progression.level, game.skills.board)
                if recipe.equipment_captured and command.mode == 'full':
                    from scriptfall.game.preset_equipment import plan_equipment
                    items = game.items
                    plan = plan_equipment(recipe.equipment, items.inventory.slots(), items.stash.slots(),
                        items.equipment.items(), items.inventory.capacity, items.stash.capacity)
                    if plan.reasons:
                        raise ValueError('; '.join(plan.reasons))
            validate_records(records, game.character_id, game.class_definition.id)
            stats, book = game.player.stats, game.skills
            old = (self.records, game.attributes.allocations, book.ranks, book.skill_points, book.board,
                   stats.allocation_modifiers, stats.effect_modifiers, stats.derived, stats.health, stats.resource,
                   stats.equipment_modifiers, game.items.inventory.slots(), game.items.stash.slots(),
                   game.items.equipment._slots.copy(), game.items.equipment.revision, game.talents.allocations, book.talent_allocations)
            try:
                if proposed is not None:
                    if plan is not None:
                        game.items.inventory.restore_slots(plan.inventory)
                        game.items.stash.restore_slots(plan.stash)
                        game.items.equipment._slots = dict(plan.equipment)
                        game.items.equipment.revision += 1
                        stats.equipment_modifiers = game.items.equipment.modifiers()
                    from scriptfall.game.talents import modifiers as talent_modifiers, invalid_window_ids
                    talents = game.talents.allocations if recipe.talents is None else recipe.talents
                    # One complete stat calculation; no intermediate clamp/reset/cast.
                    from scriptfall.game.combat.legendary import dedicated_effect
                    temporary = tuple(m for effect in game.player.effects
                        if effect.id not in invalid_window_ids(game.talents.allocations, talents) and not dedicated_effect(effect) and (effect.id != 'berserk' or effect.id in proposed.equipped_ids)
                        and (plan is None or not effect.id.startswith('power:') or effect.id.removeprefix('power:').removesuffix(':cooldown') in {item.legendary_power_id for _, item in plan.equipment})
                        for m in effect.stat_modifiers)
                    from scriptfall.game.combat.effects import knight_position_modifiers
                    position_modifiers = knight_position_modifiers(game.player.effects,
                        (game.player.x, game.player.y), proposed.equipped_ids, dict(recipe.skill_ranks))
                    stats.set_build_modifiers(proposed.allocation_modifiers, proposed.passive_modifiers + temporary + position_modifiers + talent_modifiers(talents))
                    game.talents.allocations = book.talent_allocations = talents
                    game.attributes.allocations = recipe.attribute_allocations
                    book.ranks, book.skill_points = dict(recipe.skill_ranks), proposed.skill_points
                    book.restore_board(proposed.gem_board, recipe.skill_slots)
                self.records = records
                if not self.persist():
                    raise ValueError('Preset save failed')
            except Exception as error:
                (self.records, game.attributes.allocations, book.ranks, book.skill_points, old_board,
                 stats.allocation_modifiers, stats.effect_modifiers, stats.derived, stats.health, stats.resource,
                 stats.equipment_modifiers, inventory, stash, equipment, revision, game.talents.allocations, book.talent_allocations) = old
                book.restore_board(old_board)
                game.items.inventory.restore_slots(inventory)
                game.items.stash.restore_slots(stash)
                game.items.equipment._slots, game.items.equipment.revision = equipment, revision
                raise ValueError('Preset save failed') from error
            if proposed is not None:
                from scriptfall.game.talents import reconcile
                reconcile(game,old[-2],game.talents.allocations)
                if game.class_definition.id == "assassin":
                    book.mechanics.cancel_mark("successful preset apply")
                if plan is not None:
                    active = {item.legendary_power_id for _, item in plan.equipment}
                    game.player.effects[:] = [effect for effect in game.player.effects
                        if not effect.id.startswith('power:') or
                        effect.id.removeprefix('power:').removesuffix(':cooldown') in active]
                game.reconcile_knight()
                game.minions.reconcile(game)
                if plan is not None:
                    # Rebind sources without firing/refreshing proximity hooks.
                    game.sync_powers(refresh_proximity=False)
            game.emit('preset_changed', 0, preset_id=recipe.id, action=type(command).__name__)
            game.logs.append('[Presets] ' + type(command).__name__)
        except ValueError as error:
            game.emit('preset_rejected', 0, message=str(error))
            game.logs.append('[Presets] rejected: ' + str(error))
