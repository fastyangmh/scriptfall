"""The authoritative skill board: placement, mastery, linked effects and gem loot."""
from dataclasses import dataclass, replace
from functools import lru_cache
from math import acos, cos, pi
from random import Random
from types import MappingProxyType

from scriptfall.game.classes import CLASSES
from scriptfall.game.skills import SKILLS, SkillCategory, SkillDefinition, Targeting


BOARD_SIZE = 5
REROLL_ASH = 1000
BRIDGE_ID = 'prism_link'
MAX_COPIES = 999
MAX_ASH = 1_000_000
_VARIANTS = ('bent', 'compact', 'bulky')
_SHORTCUTS = (None,) * 4
_START_STOCK = (('focus_link', 1), ('swift_link', 1), ('wide_link', 1))
_PROJECTILES = frozenset(('fireball', 'basic_shot', 'multishot', 'rain_of_arrows', 'spirit_bolt'))
_DOT = ((0, 0),)
_BAR = ((0, 0), (1, 0))
_ELBOW = ((0, 0), (1, 0), (0, 1))
_SQUARE = ((0, 0), (1, 0), (0, 1), (1, 1))
_SHAPES = (_DOT, _BAR, _ELBOW, _SQUARE)


@dataclass(frozen=True)
class SupportGem:
    name: str
    description: str
    required_tag: str
    class_id: str | None = None


SUPPORTS = MappingProxyType({
    'swift_link': SupportGem('Haste', 'Active skill cooldown ×0.80.', 'active'),
    'wide_link': SupportGem('Spread', 'Area radius or cone angle ×1.40; direct hit damage ×0.85.', 'area'),
    'focus_link': SupportGem('Concentrate', 'Area radius or cone angle ×0.70; direct hit damage ×1.25.', 'area'),
    'fork_link': SupportGem('Fork', 'One additional projectile target; direct hit damage ×0.70.', 'projectile', 'ranger'),
    'vigor_link': SupportGem('Might', 'Melee hit damage ×1.20; resource cost ×1.15.', 'melee', 'barbarian'),
    'thrift_link': SupportGem('Conserve', 'Resource cost ×0.75 for spenders.', 'spender', 'mage'),
    BRIDGE_ID: SupportGem('Prism', 'Enables adjacent supports belonging to other classes.', ''),
})


def gem_name(gem_id):
    return SUPPORTS[gem_id].name if gem_id in SUPPORTS else SKILLS[gem_id].name


@lru_cache(maxsize=16)
def _catalog(class_id):
    if class_id not in CLASSES:
        raise ValueError('Unknown gem board class')
    cls = CLASSES[class_id]
    return cls.active_skills + cls.passives


def gem_tags(skill_id):
    skill = SKILLS[skill_id]
    if skill.category != SkillCategory.ACTIVE:
        return frozenset(('passive',))
    tags = {'active', *skill.tags}
    if skill_id in _PROJECTILES:
        tags.add('projectile')
    if skill.resource_cost:
        tags.add('spender')
    return frozenset(tags)


def _gem_size(gem_id):
    if gem_id in SUPPORTS:
        return 1 if gem_id == BRIDGE_ID else 3 if gem_id == 'fork_link' else 2
    if gem_id not in SKILLS:
        raise ValueError('Unknown gem')
    if SKILLS[gem_id].category == SkillCategory.PASSIVE:
        return 1
    return 3 if 'area' in gem_tags(gem_id) else 2


@lru_cache(maxsize=2048, typed=True)
def gem_shape(gem_id, rotation=0, variant='base'):
    """Local cells with a top-left origin. Rotation is clockwise in screen coordinates."""
    if type(rotation) is not int or not 0 <= rotation < 4:
        raise ValueError('Gem rotation must be 0–3')
    size = _gem_size(gem_id)
    if variant == 'compact':
        cells = _SHAPES[max(1, size - 1) - 1]
    elif variant == 'bulky':
        cells = _SHAPES[size]
    elif variant == 'bent':
        cells = tuple((0, i) for i in range(size))
    elif variant == 'base':
        cells = _SHAPES[size - 1]
    else:
        raise ValueError('Unknown gem shape variant')
    for _ in range(rotation):
        cells = tuple((-y, x) for x, y in cells)
    left, top = min(x for x, _ in cells), min(y for _, y in cells)
    return tuple(sorted(((x - left, y - top) for x, y in cells), key=lambda cell: cell[::-1]))


@dataclass(frozen=True)
class GemPlacement:
    gem_id: str
    x: int
    y: int
    rotation: int = 0

    def __post_init__(self):
        if type(self.gem_id) is not str or self.gem_id not in SKILLS and self.gem_id not in SUPPORTS:
            raise ValueError('Unknown placed gem')
        if any(type(v) is not int or not 0 <= v < BOARD_SIZE for v in (self.x, self.y)):
            raise ValueError('Gem origin outside board')
        if type(self.rotation) is not int or not 0 <= self.rotation < 4:
            raise ValueError('Gem rotation must be 0–3')

    def to_dict(self):
        return dict(gem_id=self.gem_id, x=self.x, y=self.y, rotation=self.rotation)


def _object(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise ValueError('Invalid gem board data')


@dataclass(frozen=True)
class GemLayout:
    placements: tuple[GemPlacement, ...]
    bindings: tuple[str | None, ...]
    auto_cast: bool
    shapes: tuple[tuple[str, str], ...] = ()

    def __post_init__(self):
        if type(self.placements) is not tuple or len(self.placements) > BOARD_SIZE ** 2 or any(
                not isinstance(p, GemPlacement) for p in self.placements):
            raise ValueError('Invalid gem placements')
        ids = {p.gem_id for p in self.placements}
        if len(ids) != len(self.placements):
            raise ValueError('A gem type can only be placed once')
        if type(self.bindings) is not tuple or len(self.bindings) != 4 or type(self.auto_cast) is not bool:
            raise ValueError('Invalid gem board shortcuts or auto-cast setting')
        bound = tuple(s for s in self.bindings if s is not None)
        if any(type(s) is not str or s not in ids or s not in SKILLS for s in bound) or len(set(bound)) != len(bound):
            raise ValueError('Shortcuts must name unique placed skills')
        shapes = _shape_choices(self.shapes, ids)
        object.__setattr__(self, 'placements', tuple(sorted(self.placements, key=lambda p: (p.y, p.x, p.gem_id))))
        object.__setattr__(self, 'shapes', shapes)

    def to_dict(self):
        return dict(placements=[p.to_dict() for p in self.placements], bindings=list(self.bindings),
                    auto_cast=self.auto_cast, shapes=dict(self.shapes))

    @classmethod
    def from_dict(cls, data):
        base = ('placements', 'bindings', 'auto_cast')
        _object(data, (*base, 'shapes') if isinstance(data, dict) and 'shapes' in data else base)
        if type(data['placements']) is not list or len(data['placements']) > BOARD_SIZE ** 2 or type(data['bindings']) is not list:
            raise ValueError('Invalid gem layout lists')
        shapes = data.get('shapes', {})
        if type(shapes) is not dict:
            raise ValueError('Invalid selected gem shapes')
        placements = []
        for raw in data['placements']:
            _object(raw, ('gem_id', 'x', 'y', 'rotation'))
            placements.append(GemPlacement(**raw))
        return cls(tuple(placements), tuple(data['bindings']), data['auto_cast'], tuple(shapes.items()))


def _shape_choices(entries, allowed):
    if type(entries) is not tuple or len(entries) > len(allowed):
        raise ValueError('Invalid selected gem shapes')
    seen = set()
    for pair in entries:
        if type(pair) is not tuple or len(pair) != 2:
            raise ValueError('Invalid gem shape entry')
        key, variant = pair
        if type(key) is not str or key in seen or key not in allowed or variant not in _VARIANTS:
            raise ValueError('Invalid or duplicate selected gem shape')
        seen.add(key)
    return tuple(sorted(entries))


def _cells(p, variants):
    return frozenset((p.x + dx, p.y + dy) for dx, dy in gem_shape(p.gem_id, p.rotation, variants.get(p.gem_id, 'base')))


def _touch(left, right):
    return any((x+dx, y+dy) in right for x, y in left for dx, dy in ((0,1),(0,-1),(1,0),(-1,0)))


@lru_cache(maxsize=256)
def _connections(class_id, placements, variants):
    shapes = dict(variants)
    cells = {p.gem_id: _cells(p, shapes) for p in placements}
    prism = cells.get(BRIDGE_ID, ())
    enabled = tuple(key for key, occupied in cells.items() if key in SUPPORTS and key != BRIDGE_ID and
                    (SUPPORTS[key].class_id in (None, class_id) or _touch(occupied, prism)))
    links = {key: tuple(s for s in enabled if SUPPORTS[s].required_tag in gem_tags(key) and _touch(occupied, cells[s]))
             for key, occupied in cells.items() if key in SKILLS}
    return MappingProxyType(links), enabled


@lru_cache(maxsize=256)
def _placed_skills(placements):
    return tuple(p.gem_id for p in placements if p.gem_id in SKILLS)


@dataclass(frozen=True)
class GemBoard:
    class_id: str
    placements: tuple[GemPlacement, ...] = ()
    bindings: tuple[str | None, ...] = _SHORTCUTS
    auto_cast: bool = True
    stock: tuple[tuple[str, int], ...] = _START_STOCK
    variants: tuple[tuple[str, str], ...] = ()
    ash: int = 0
    craft_sequence: int = 0
    # stock counts every earned physical copy. variant_stock accounts for its
    # non-base subset; each mastered skill separately supplies exactly one stone.
    variant_stock: tuple[tuple[str, str, int], ...] = ()
    mastery_shapes: tuple[tuple[str, str], ...] = ()

    def __post_init__(self):
        catalog = _catalog(self.class_id)
        if type(self.ash) is not int or not 0 <= self.ash <= MAX_ASH or type(self.craft_sequence) is not int or self.craft_sequence < 0:
            raise ValueError('Invalid gem currency or craft sequence')
        allowed = set(catalog).union(SUPPORTS)
        if type(self.stock) is not tuple or len(self.stock) > len(allowed):
            raise ValueError('Invalid gem inventory')
        stock = {}
        for entry in self.stock:
            if type(entry) is not tuple or len(entry) != 2:
                raise ValueError('Invalid gem inventory entry')
            key, count = entry
            if type(key) is not str or key not in allowed or key in stock:
                raise ValueError('Invalid or duplicate gem inventory ID')
            if type(count) is not int or not 1 <= count <= MAX_COPIES:
                raise ValueError('Invalid gem quantity')
            stock[key] = count
        object.__setattr__(self, 'stock', tuple(sorted(stock.items())))
        object.__setattr__(self, 'variants', _shape_choices(self.variants, allowed))
        object.__setattr__(self, 'mastery_shapes', _shape_choices(self.mastery_shapes, catalog))
        # Reject more shaped copies than earned, duplicate rows, or unknown variants.
        if type(self.variant_stock) is not tuple or len(self.variant_stock) > len(allowed) * len(_VARIANTS):
            raise ValueError('Invalid physical gem shapes')
        forms = {}
        ordinary = stock.copy()
        for entry in self.variant_stock:
            if type(entry) is not tuple or len(entry) != 3:
                raise ValueError('Invalid physical gem entry')
            key, variant, count = entry
            if (type(key) is not str or key not in stock or type(variant) is not str or variant not in _VARIANTS
                    or (key, variant) in forms or type(count) is not int or not 1 <= count <= ordinary[key]):
                raise ValueError('Invalid physical gem shape quantity')
            forms[key, variant] = count
            ordinary[key] -= count
        object.__setattr__(self, 'variant_stock', tuple(sorted((key, form, n) for (key, form), n in forms.items())))
        variants, mastery = dict(self.variants), dict(self.mastery_shapes)
        if any((key, form) not in forms and mastery.get(key) != form for key, form in self.variants):
            raise ValueError('Selected gem shape is not owned')
        layout = GemLayout(self.placements, self.bindings, self.auto_cast)
        object.__setattr__(self, 'placements', layout.placements)
        occupied = set()
        for p in self.placements:
            if p.gem_id not in catalog and p.gem_id not in SUPPORTS:
                raise ValueError('Skill belongs to another class')
            if p.gem_id in SUPPORTS and p.gem_id not in stock:
                raise ValueError('Support gem not owned')
            cells = _cells(p, variants)
            if any(not (0 <= x < BOARD_SIZE and 0 <= y < BOARD_SIZE) for x, y in cells):
                raise ValueError('Gem shape extends outside board')
            if occupied.intersection(cells):
                raise ValueError('Gem shapes overlap')
            occupied.update(cells)

    @classmethod
    def from_legacy(cls, class_id, slots, *, auto_cast=False):
        bindings = tuple(slots)
        if len(bindings) > 4:
            raise ValueError('Legacy loadout has at most four slots')
        bindings += (None,) * (4 - len(bindings))
        anchors = ((0, 0), (3, 0), (0, 3), (3, 3))
        placements = tuple(GemPlacement(s, x, y) for s, (x, y) in zip(bindings, anchors) if s is not None)
        return cls(class_id, placements, bindings, auto_cast)

    @property
    def placed_skills(self):
        return _placed_skills(self.placements)

    @property
    def layout(self):
        ids = {p.gem_id for p in self.placements}
        return GemLayout(self.placements, self.bindings, self.auto_cast,
                         tuple(entry for entry in self.variants if entry[0] in ids))

    def layout_dict(self):
        return self.layout.to_dict()

    def with_layout(self, data, *, learned):
        layout = data if isinstance(data, GemLayout) else GemLayout.from_dict(data)
        learned = frozenset(learned)
        selections, choices = dict(self.variants), dict(layout.shapes)
        for p in layout.placements:
            choice = choices.get(p.gem_id, 'base')
            if choice not in self.owned_shapes(p.gem_id, learned):
                raise ValueError('Preset requires a gem shape that is not owned')
            if choice == 'base':
                selections.pop(p.gem_id, None)
            else:
                selections[p.gem_id] = choice
        board = replace(self, placements=layout.placements, bindings=layout.bindings,
                        auto_cast=layout.auto_cast, variants=tuple(selections.items()))
        board.validate(learned)
        return board

    def to_dict(self):
        return dict(version=2, class_id=self.class_id, placements=[p.to_dict() for p in self.placements],
                    bindings=list(self.bindings), auto_cast=self.auto_cast, stock=dict(self.stock),
                    variants=dict(self.variants), ash=self.ash, craft_sequence=self.craft_sequence,
                    variant_stock=[list(row) for row in self.variant_stock], mastery_shapes=dict(self.mastery_shapes))

    @classmethod
    def from_dict(cls, data, *, class_id, learned):
        keys = ('version', 'class_id', 'placements', 'bindings', 'auto_cast', 'stock', 'variants', 'ash', 'craft_sequence')
        version = data.get('version') if type(data) is dict else None
        if type(version) is not int or version not in (1, 2):
            raise ValueError('Incompatible gem board version')
        _object(data, keys if version == 1 else (*keys, 'variant_stock', 'mastery_shapes'))
        if data['class_id'] != class_id:
            raise ValueError('Incompatible gem board class or version')
        layout = GemLayout.from_dict({key: data[key] for key in ('placements', 'bindings', 'auto_cast')})
        if type(data['stock']) is not dict or type(data['variants']) is not dict:
            raise ValueError('Invalid gem inventory data')
        learned = frozenset(learned)
        if version == 1:
            # v1 recorded one shape for a whole stack. Preserve the count and
            # shape of those existing stones; subsequent loot always has base shape.
            forms = tuple((key, form, data['stock'][key]) for key, form in data['variants'].items() if key in data['stock'])
            mastery = tuple((key, form) for key, form in data['variants'].items()
                            if key in _catalog(class_id) and (key in learned or key not in data['stock']))
        else:
            if type(data['mastery_shapes']) is not dict or type(data['variant_stock']) is not list or any(
                    type(row) is not list for row in data['variant_stock']):
                raise ValueError('Invalid physical gem inventory data')
            forms = tuple(tuple(row) for row in data['variant_stock'])
            mastery = tuple(data['mastery_shapes'].items())
        board = cls(class_id, layout.placements, layout.bindings, layout.auto_cast, tuple(data['stock'].items()),
                    tuple(data['variants'].items()), data['ash'], data['craft_sequence'], forms, mastery)
        board.validate(learned)
        return board

    def validate(self, learned):
        learned = frozenset(learned)
        owned = set(self.available(learned))
        if any(key not in owned for key in self.placed_skills):
            raise ValueError('Placed skill gem is not learned or owned')
        selected = dict(self.variants)
        if any(selected.get(p.gem_id, 'base') not in self.owned_shapes(p.gem_id, learned) for p in self.placements):
            raise ValueError('Placed gem shape is not owned')

    def available(self, learned):
        owned = set(learned).union(key for key, _ in self.stock)
        return tuple(key for key in _catalog(self.class_id) if key in owned) + tuple(
            key for key, _ in self.stock if key in SUPPORTS)

    def copies(self, gem_id, learned):
        """Mastery grants one original skill stone; stock counts extra skills and all supports."""
        return dict(self.stock).get(gem_id, 0) + int(gem_id in _catalog(self.class_id) and gem_id in learned)

    def _earned_forms(self, gem_id):
        counts = {form: count for key, form, count in self.variant_stock if key == gem_id}
        counts['base'] = dict(self.stock).get(gem_id, 0) - sum(counts.values())
        return counts

    def shape_counts(self, gem_id, learned):
        counts = self._earned_forms(gem_id)
        if gem_id in _catalog(self.class_id) and gem_id in learned:
            form = dict(self.mastery_shapes).get(gem_id, 'base')
            counts[form] = counts.get(form, 0) + 1
        return tuple((form, counts[form]) for form in ('base', *_VARIANTS) if counts.get(form))

    def owned_shapes(self, gem_id, learned):
        return tuple(form for form, _ in self.shape_counts(gem_id, learned))

    def selected_shape(self, gem_id, learned):
        choices = self.owned_shapes(gem_id, learned)
        selected = dict(self.variants).get(gem_id, 'base')
        return selected if selected in choices or not choices else choices[0]

    def select_shape(self, gem_id, variant, *, learned):
        """Switch between real copies. If socketed, the new shape must fit in place."""
        if variant not in self.owned_shapes(gem_id, learned):
            raise ValueError('Gem shape is not owned')
        selections = dict(self.variants)
        if variant == 'base':
            selections.pop(gem_id, None)
        else:
            selections[gem_id] = variant
        return replace(self, variants=tuple(selections.items()))

    def shape(self, gem_id, rotation=0, *, learned=None):
        variant = dict(self.variants).get(gem_id, 'base') if learned is None else self.selected_shape(gem_id, learned)
        return gem_shape(gem_id, rotation, variant)

    def place(self, gem_id, x, y, rotation=0, *, learned):
        learned = frozenset(learned)
        if gem_id not in self.available(learned):
            raise ValueError('Gem is not owned or learned for this class')
        binding = self.bindings
        if gem_id in SKILLS and gem_id not in self.placed_skills and None in binding:
            index = binding.index(None)
            binding = binding[:index] + (gem_id,) + binding[index+1:]
        placement = GemPlacement(gem_id, x, y, rotation)
        selections = dict(self.variants)
        selected = self.selected_shape(gem_id, learned)
        if selected == 'base':
            selections.pop(gem_id, None)
        else:
            selections[gem_id] = selected
        return replace(self, placements=tuple(p for p in self.placements if p.gem_id != gem_id) + (placement,),
                       bindings=binding, variants=tuple(selections.items()))

    def remove(self, gem_id):
        if not any(p.gem_id == gem_id for p in self.placements):
            raise ValueError('Gem is not on the board')
        return replace(self, placements=tuple(p for p in self.placements if p.gem_id != gem_id),
                       bindings=tuple(None if s == gem_id else s for s in self.bindings))

    def bind(self, gem_id, slot):
        if type(slot) is not int or not 0 <= slot < len(self.bindings):
            raise ValueError('Invalid manual shortcut')
        if gem_id is not None and gem_id not in self.placed_skills:
            raise ValueError('Bind a placed skill gem')
        bindings = [None if s == gem_id else s for s in self.bindings]
        bindings[slot] = gem_id
        return replace(self, bindings=tuple(bindings))

    def legacy_equip(self, skill_id, slot, *, learned):
        """Old equip command replaces its shortcut's stone and picks a legal cell."""
        if type(slot) is not int or not 0 <= slot < len(self.bindings):
            raise ValueError('Invalid skill slot')
        learned = frozenset(learned)
        if skill_id not in SKILLS or skill_id not in self.available(learned):
            raise ValueError('Skill gem is not learned for this class')
        old = self.bindings[slot]
        board = self.remove(old) if old and old != skill_id else self
        if skill_id in board.placed_skills:
            return board.bind(skill_id, slot)
        occupied = {cell for p in board.placements for cell in _cells(p, dict(board.variants))}
        for rotation in range(4):
            shape = board.shape(skill_id, rotation, learned=learned)
            for y in range(BOARD_SIZE):
                for x in range(BOARD_SIZE):
                    if all(x + dx < BOARD_SIZE and y + dy < BOARD_SIZE and (x + dx, y + dy) not in occupied for dx, dy in shape):
                        return board.place(skill_id,x,y,rotation,learned=learned).bind(skill_id,slot)
        raise ValueError('No room for skill gem')

    def links(self, skill_id):
        links, _ = _connections(self.class_id, self.placements, self.variants)
        return links.get(skill_id, ())

    def support_enabled(self, gem_id):
        _, enabled = _connections(self.class_id, self.placements, self.variants)
        return gem_id in enabled

    def effective(self, skill: SkillDefinition):
        links = self.links(skill.id)
        if not links:
            return skill
        area = (1.40 if 'wide_link' in links else 1) * (.70 if 'focus_link' in links else 1)
        damage = (.85 if 'wide_link' in links else 1) * (1.25 if 'focus_link' in links else 1)
        damage *= (.70 if 'fork_link' in links else 1) * (1.20 if 'vigor_link' in links else 1)
        cost = (1.15 if 'vigor_link' in links else 1) * (.75 if 'thrift_link' in links else 1)
        changes = dict(cooldown=skill.cooldown * (.80 if 'swift_link' in links else 1),
                       area_of_effect=skill.area_of_effect * area, resource_cost=skill.resource_cost * cost,
                       damage=skill.damage * damage, damage_multiplier=skill.damage_multiplier * damage)
        if area != 1 and skill.targeting == Targeting.DIRECTION:
            changes['cone_cosine'] = cos(min(pi, acos(skill.cone_cosine) * area))
        if 'fork_link' in links:
            changes['extra_projectiles'] = skill.extra_projectiles + 1
        return replace(skill, **changes)

    def reward(self, seed, *, elite=False, boss=False, learned=(), level=1):
        """One settled kill uses a private seeded draw, never the simulation's RNG."""
        if type(level) is not int or level < 1:
            raise ValueError('Gem reward requires a positive character level')
        rng = Random(seed)
        ash = min(MAX_ASH, self.ash + (180 if boss else 60 if elite else 12))
        stock = dict(self.stock)
        if elite or boss or rng.randrange(4) == 0:
            if (boss or elite) and rng.randrange(6 if boss else 16) == 0:
                gem = BRIDGE_ID
            else:
                skills = [key for key in _catalog(self.class_id) if SKILLS[key].unlock_level <= level]
                # Give first discoveries a second entry; known skills can drop duplicates for crafting.
                known = set(learned).union(stock)
                pool = [key for key in SUPPORTS if key != BRIDGE_ID] + skills + [key for key in skills if key not in known]
                gem = rng.choice(pool)
            stock[gem] = min(MAX_COPIES, stock.get(gem, 0) + 1)
        return replace(self, ash=ash, stock=tuple(stock.items()))

    def reroll(self, gem_id, *, learned):
        """Consume three copies and ash. The result goes to the collection to avoid collisions."""
        learned = frozenset(learned)
        if gem_id not in self.available(learned) or self.copies(gem_id, learned) < 3:
            raise ValueError('Reroll requires three copies of the same gem')
        if self.ash < REROLL_ASH:
            raise ValueError('Reroll requires 1,000 ash')
        board = self.remove(gem_id) if any(p.gem_id == gem_id for p in self.placements) else self
        stock = dict(self.stock)
        earned = self._earned_forms(gem_id)
        remaining = 3
        for form in ('base', *_VARIANTS):
            spent = min(remaining, earned.get(form, 0))
            earned[form] = earned.get(form, 0) - spent
            remaining -= spent
        stock[gem_id] -= 2
        if not stock[gem_id]:
            del stock[gem_id]
        # Stable across save/reload without using the combat RNG.
        rng = Random(f'gem-shape:{self.class_id}:{gem_id}:{self.craft_sequence}')
        result = rng.choices(_VARIANTS, weights=(40,30,30), k=1)[0]
        mastery = dict(self.mastery_shapes)
        if remaining:
            # Two earned stones and the mastery stone were consumed. Keep the
            # output attached to mastery so refund/relearn cannot clone it.
            mastery[gem_id] = result
        else:
            earned[result] += 1
        forms = [row for row in self.variant_stock if row[0] != gem_id]
        forms.extend((gem_id, form, earned[form]) for form in _VARIANTS if earned[form])
        variants = dict(self.variants)
        variants[gem_id] = result
        return replace(board, stock=tuple(stock.items()), variants=tuple(variants.items()),
                       ash=self.ash-REROLL_ASH, craft_sequence=self.craft_sequence+1,
                       variant_stock=tuple(forms), mastery_shapes=tuple(mastery.items()))
