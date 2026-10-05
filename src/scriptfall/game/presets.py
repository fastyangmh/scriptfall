"""Character-owned build recipes, pure resolution and atomic town commands."""
from dataclasses import dataclass, fields, replace
from functools import lru_cache
from unicodedata import category, normalize
from uuid import UUID, uuid4
from scriptfall.game.attributes import ATTRIBUTE_IDS, available_points, allocation_modifiers
from scriptfall.game.classes import CLASSES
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


@dataclass(frozen=True)
class ProposedBuild:
    skill_points: int
    attribute_points: int
    passive_modifiers: tuple[StatModifier, ...]
    allocation_modifiers: tuple[StatModifier, ...]


@lru_cache(maxsize=256)
def resolve_build(recipe, character_id, class_id, level):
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
        if skill_id is not None and skill_id not in ranks:
            raise ValueError(f'Slot {index+1} skill is not learned: {skill_id}')
        if (skill_id is not None and level < SKILLS[skill_id].unlock_level and
                defaults.slots[index] != skill_id):
            raise ValueError(f'Slot {index+1}: {skill_id} requires level {SKILLS[skill_id].unlock_level}')
    remaining = defaults.skill_points - defaults.investment_cost(ranks)
    if remaining < 0:
        raise ValueError('Preset exceeds current skill-point budget')
    proposed = SkillBook(defaults.skill_ids, level=level, class_id=class_id, ranks=ranks,
                         slots=list(recipe.skill_slots), skill_points=remaining)
    return ProposedBuild(remaining, points, proposed.passive_modifiers(),
                         allocation_modifiers(class_id, recipe.attribute_allocations))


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


def preset_views(records, character_id, class_id, level, allocations, ranks, slots):
    result = []
    for recipe in records:
        try:
            resolve_build(recipe, character_id, class_id, level)
            valid, reason = True, ''
        except ValueError as error:
            valid, reason = False, str(error)
        matches = (recipe.attribute_allocations == allocations and dict(recipe.skill_ranks) == dict(ranks)
                   and recipe.skill_slots == slots)
        result.append(BuildPresetView(recipe, valid, reason, valid and matches))
    return tuple(result)


def preview_preset(state, preset_id):
    recipe = next((v.recipe for v in state.build_presets if v.id == preset_id), None)
    if recipe is None:
        raise ValueError('Unknown preset ID for this character')
    try:
        proposed = resolve_build(recipe, state.character_id, state.class_id, state.progression.level)
        from scriptfall.game.combat.effects import knight_position_modifiers
        position_modifiers = knight_position_modifiers(state.player.effects, state.player.position,
            recipe.skill_slots, dict(recipe.skill_ranks))
        from scriptfall.game.combat.legendary import dedicated_effect
        temporary = tuple(m for effect in state.player.effects
            if not dedicated_effect(effect) and (effect.id != 'berserk' or effect.id in recipe.skill_slots)
            for m in effect.stat_modifiers)
        after = calculate_stats(state.base_stats, state.primary_stat, state.preset_base_modifiers +
                                proposed.passive_modifiers + temporary + proposed.allocation_modifiers + position_modifiers)
        reason = ''
    except ValueError as error:
        proposed, after, reason = None, None, str(error)
    def changes(old, new):
        old, new = dict(old), dict(new)
        return tuple((key, old.get(key, 0), new.get(key, 0)) for key in sorted(old.keys() | new.keys())
                     if old.get(key, 0) != new.get(key, 0))
    ranks = tuple((v.id, v.rank) for v in state.skill_catalog if v.rank)
    return BuildPresetPreview(recipe.id, recipe.name, proposed is not None, reason,
        changes(state.attribute_allocations, recipe.attribute_allocations), changes(ranks, recipe.skill_ranks),
        tuple((i, old, new) for i, (old, new) in enumerate(zip(state.skill_slots, recipe.skill_slots)) if old != new),
        proposed.attribute_points if proposed else None, proposed.skill_points if proposed else None,
        state.stats, after, tuple((f.name, getattr(state.stats, f.name), getattr(after, f.name))
                                 for f in fields(Stats) if after and getattr(state.stats, f.name) != getattr(after, f.name)))


class BuildPresets:
    def __init__(self):
        self.records = ()
        self.persist = lambda: True

    def capture(self, game, id, name):
        recipe = BuildPreset(id, preset_name(name), game.character_id, game.class_definition.id,
            game.attributes.allocations, tuple(sorted(game.skills.ranks.items())), tuple(game.skills.slots))
        resolve_build(recipe, game.character_id, game.class_definition.id, game.progression.level)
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
            records = self.records
            if isinstance(command, SaveBuildPreset):
                if len(records) >= PRESET_LIMIT:
                    raise ValueError('At most three presets per character')
                recipe = self.capture(game, str(uuid4()), command.name)
                records += (recipe,)
            elif isinstance(command, RenameBuildPreset):
                recipe = replace(recipe, name=preset_name(command.name))
                records = tuple(recipe if p.id == recipe.id else p for p in records)
            elif isinstance(command, OverwriteBuildPreset):
                recipe = self.capture(game, recipe.id, recipe.name)
                records = tuple(recipe if p.id == recipe.id else p for p in records)
            elif isinstance(command, DeleteBuildPreset):
                records = tuple(p for p in records if p.id != recipe.id)
            elif isinstance(command, ApplyBuildPreset):
                proposed = resolve_build(recipe, game.character_id, game.class_definition.id, game.progression.level)
            validate_records(records, game.character_id, game.class_definition.id)
            stats, book = game.player.stats, game.skills
            old = (self.records, game.attributes.allocations, book.ranks, book.slots, book.skill_points,
                   stats.allocation_modifiers, stats.effect_modifiers, stats.derived, stats.health, stats.resource)
            try:
                if proposed is not None:
                    # One complete stat calculation; no intermediate clamp/reset/cast.
                    from scriptfall.game.combat.legendary import dedicated_effect
                    temporary = tuple(m for effect in game.player.effects
                        if not dedicated_effect(effect) and (effect.id != 'berserk' or effect.id in recipe.skill_slots)
                        for m in effect.stat_modifiers)
                    from scriptfall.game.combat.effects import knight_position_modifiers
                    position_modifiers = knight_position_modifiers(game.player.effects,
                        (game.player.x, game.player.y), recipe.skill_slots, dict(recipe.skill_ranks))
                    stats.set_build_modifiers(proposed.allocation_modifiers, proposed.passive_modifiers + temporary + position_modifiers)
                    game.attributes.allocations = recipe.attribute_allocations
                    book.ranks, book.slots, book.skill_points = dict(recipe.skill_ranks), list(recipe.skill_slots), proposed.skill_points
                self.records = records
                if not self.persist():
                    raise ValueError('Preset save failed')
            except Exception as error:
                (self.records, game.attributes.allocations, book.ranks, book.slots, book.skill_points,
                 stats.allocation_modifiers, stats.effect_modifiers, stats.derived, stats.health, stats.resource) = old
                raise ValueError('Preset save failed') from error
            if proposed is not None:
                if game.class_definition.id == "assassin":
                    book.mechanics.cancel_mark("successful preset apply")
                game.reconcile_knight()
                game.minions.reconcile(game)
            game.emit('preset_changed', 0, preset_id=recipe.id, action=type(command).__name__)
            game.logs.append('[Presets] ' + type(command).__name__)
        except ValueError as error:
            game.emit('preset_rejected', 0, message=str(error))
            game.logs.append('[Presets] rejected: ' + str(error))
