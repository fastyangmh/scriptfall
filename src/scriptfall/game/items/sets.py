"""Static equipment sets and detached, cumulative equipped threshold facts."""
from dataclasses import dataclass, replace
from types import MappingProxyType
from scriptfall.game.items.slots import EquipmentSlot as Slot
from scriptfall.game.stats import StatModifier


@dataclass(frozen=True)
class SetPiece:
    id: str
    name: str
    base_id: str
    slot: Slot


@dataclass(frozen=True)
class SetBonus:
    id: str
    pieces: int
    description: str
    hook: str
    value: float
    modifiers: tuple[StatModifier, ...] = ()


@dataclass(frozen=True)
class EquipmentSet:
    id: str
    name: str
    class_id: str
    pieces: tuple[SetPiece, ...]
    bonuses: tuple[SetBonus, ...]

    def __post_init__(self):
        from scriptfall.game.items.definitions import BASE_ITEMS
        from scriptfall.game.classes import CLASSES
        if (not self.id or not self.name or self.class_id not in CLASSES or len(self.pieces) != 4
                or len({p.id for p in self.pieces}) != 4 or len({p.slot for p in self.pieces}) != 4
                or any(p.slot not in BASE_ITEMS[p.base_id].allowed_slots for p in self.pieces)
                or tuple(b.pieces for b in self.bonuses) != (2, 3, 4)
                or len({b.id for b in self.bonuses}) != 3):
            raise ValueError('invalid equipment set definition')


@dataclass(frozen=True)
class SetBonusView:
    id: str
    set_id: str
    pieces: int
    description: str
    active: bool


@dataclass(frozen=True)
class EquipmentSetView:
    id: str
    name: str
    class_id: str
    equipped_pieces: int
    total_pieces: int
    qualifies: bool
    piece_ids: tuple[str, ...]
    bonuses: tuple[SetBonusView, ...]


def _set(id, name, class_id, bases, bonuses):
    slots = (Slot.HELMET, Slot.CHEST, Slot.GLOVES, Slot.BOOTS)
    pieces = tuple(SetPiece(f'{id}:{slot}', f'{name} {slot.title()}', base, slot)
                   for slot, base in zip(slots, bases, strict=True))
    return EquipmentSet(id, name, class_id, pieces, tuple(
        SetBonus(f'{id}:{count}', count, description, hook, value, modifiers)
        for count, description, hook, value, modifiers in bonuses))


# F26 contracts: primer, follow-up, utility field. Opportunities are actor effects.
SECOND_SET_ROUTES = MappingProxyType({
    'ironpromise': ('bulwark', 'heavy_strike', 'buff_duration'),
    'trailbinding': ('binding_arrow', 'spacing_shot', 'slow_duration'),
    'pulsekeeper': ('arcane_pulse', 'ice_lance', 'area_of_effect'),
    'duelistweave': ('quick_strike', 'finisher', 'range'),
    'returninghand': ('counter', 'turning_sweep', 'counter_window'),
    'wardcaller': ('summon_guard', 'directed_ward', 'buff_duration'),
    'oathbreaker': ('judgment', 'resolve_wave', 'range'),
    'stillfury': ('heavy_swing', 'fury_surge', 'range'),
    'patientedge': ('prepared_dart', 'precision_strike', 'range'),
})

EQUIPMENT_SETS = MappingProxyType({s.id: s for s in (
    _set('stormforged', 'Stormforged', 'warrior',
         ('iron_helmet', 'plate_chest', 'iron_gauntlets', 'iron_boots'), (
             (2, 'Cleave generates 3 additional Rage on a hit.', 'cleave_gain', 3, ()),
             (3, 'Whirlwind radius increases by 12.', 'whirlwind_radius', 12, ()),
             (4, 'Whirlwind restores 4 Rage per hit target, up to 8 per cast.', 'whirlwind_refund', 4, ()),
         )),
    _set('volleyguard', 'Volleyguard', 'ranger',
         ('leather_hood', 'leather_armor', 'leather_gloves', 'travel_boots'), (
             (2, 'Damaging ranged skills cost 10% less Energy.', 'ranged_efficiency', .1, ()),
             (3, 'Multishot widens its cone: targeting cosine decreases by 0.15.', 'volley_cone', .15, ()),
             (4, 'Multishot restores 2 Energy per hit target, up to 6 per cast.', 'multishot_refund', 2, ()),
         )),
    _set('ashwalker', 'Ashwalker', 'mage',
         ('cloth_hood', 'mage_robe', 'leather_gloves', 'travel_boots'), (
             (2, 'Fire skills extend their burn by 2 seconds.', 'burn_duration', 2, ()),
             (3, 'Maximum Mana increases by 15.', 'stats', 15, (StatModifier('max_resource', flat=15),)),
             (4, 'A fire cast hitting an already burning target restores 5 Mana once.', 'burn_refund', 5, ()),
         )),
    _set('venomknife', 'Venomknife', 'rogue',
         ('leather_hood', 'leather_armor', 'leather_gloves', 'travel_boots'), (
             (2, 'Combo generators gain one additional point, respecting the cap.', 'combo_gain', 1, ()),
             (3, 'Poison skills extend their poison by 2 seconds.', 'poison_duration', 2, ()),
             (4, 'Finishers cast at 3 Combo Points cost 50% less Energy.', 'finisher_efficiency', .5, ()),
         )),
    _set('flowweaver', 'Flowweaver', 'martial_artist',
         ('leather_hood', 'leather_armor', 'leather_gloves', 'travel_boots'), (
             (2, 'Spirit generators restore 2 additional Spirit on a hit.', 'spirit_gain', 2, ()),
             (3, 'Successful Flow techniques retain Flow for one additional second.', 'flow_retention', 1, ()),
             (4, 'Multihit techniques gain one hit when cast at 3 Flow.', 'flow_hit', 1, ()),
         )),
    _set('concordant', 'Concordant Host', 'summoner',
         ('cloth_hood', 'mage_robe', 'leather_gloves', 'travel_boots'), (
             (2, 'Summon Guard and Summon Spirit cost 10% less Mana.', 'summon_efficiency', .1, ()),
             (3, 'Guard/Spirit max health +15%; refresh never heals.', 'minion_health', .15, ()),
             (4, 'Focus, live Guard+Spirit: minions +20% attack speed, 2s; once/6s.', 'focus_coordination', .2, ()),
         )),
    _set('vigilant', 'Vigilant Bastion', 'knight',
         ('iron_helmet', 'plate_chest', 'iron_gauntlets', 'iron_boots'), (
             (2, 'Judgment costs 10% less Resolve.', 'judgment_efficiency', .1, ()),
             (3, 'Sanctuary radius increases by 8.', 'sanctuary_radius', 8, ()),
             (4, 'First frontal block: Sanctuary within 2s +1s (max 4s/60% cooldown).', 'guard_sanctuary', 1, ()),
         )),
    _set('tempered', 'Tempered Fury', 'barbarian',
         ('iron_helmet', 'plate_chest', 'iron_gauntlets', 'iron_boots'), (
             (2, 'Heavy Swing costs 10% less Fury.', 'swing_efficiency', .1, ()),
             (3, 'Ground Slam radius increases by 6.', 'slam_radius', 6, ()),
             (4, 'Paid calm hit: Berserk within 3s +1s; drawback, >=4s recovery; once/8s.', 'calm_berserk', 1, ()),
         )),
    _set('wayfarer', "Wayfarer's Measure", 'assassin',
         ('leather_hood', 'leather_armor', 'leather_gloves', 'travel_boots'), (
             (2, 'Measured Step costs 20% less Energy.', 'step_efficiency', .2, ()),
             (3, 'Precision Strike range increases by 6.', 'precision_range', 6, ()),
             (4, 'Ready Mark consumed: equipped Step cooldown -2s once (min 0).', 'mark_step', 2, ()),
         )),
    _set('ironpromise', 'Iron Promise', 'warrior', ('iron_helmet', 'plate_chest', 'iron_gauntlets', 'iron_boots'), (
        (2, 'Heavy Strike costs 10% less resource.', 'second_efficiency', .1, ()),
        (3, 'Bulwark duration +0.5s.', 'second_utility', 0.5, ()),
        (4, 'Bulwark: next Heavy Strike costs 30% less, within 3s; once/8s.', 'second_sequence', .3, ()),
    )),
    _set('trailbinding', 'Trailbinding', 'ranger', ('leather_hood', 'leather_armor', 'leather_gloves', 'travel_boots'), (
        (2, 'Spacing Shot costs 10% less resource.', 'second_efficiency', .1, ()),
        (3, 'Binding Arrow slow duration +0.5s.', 'second_utility', 0.5, ()),
        (4, 'Binding Arrow: next Spacing Shot costs 30% less, within 3s; once/8s.', 'second_sequence', .3, ()),
    )),
    _set('pulsekeeper', 'Pulsekeeper', 'mage', ('cloth_hood', 'mage_robe', 'leather_gloves', 'travel_boots'), (
        (2, 'Ice Lance costs 10% less resource.', 'second_efficiency', .1, ()),
        (3, 'Arcane Pulse radius +6.', 'second_utility', 6, ()),
        (4, 'Arcane Pulse: next Ice Lance costs 30% less, within 3s; once/8s.', 'second_sequence', .3, ()),
    )),
    _set('duelistweave', 'Duelist Weave', 'rogue', ('leather_hood', 'leather_armor', 'leather_gloves', 'travel_boots'), (
        (2, 'Finisher costs 10% less resource.', 'second_efficiency', .1, ()),
        (3, 'Quick Strike range +4.', 'second_utility', 4, ()),
        (4, 'Quick Strike: next Finisher costs 30% less, within 3s; once/8s.', 'second_sequence', .3, ()),
    )),
    _set('returninghand', 'Returning Hand', 'martial_artist', ('leather_hood', 'leather_armor', 'leather_gloves', 'travel_boots'), (
        (2, 'Turning Sweep costs 10% less resource.', 'second_efficiency', .1, ()),
        (3, 'Counter readiness window +0.2s.', 'second_utility', 0.2, ()),
        (4, 'Counter: next Turning Sweep costs 30% less, within 3s; once/8s.', 'second_sequence', .3, ()),
    )),
    _set('wardcaller', 'Wardcaller', 'summoner', ('cloth_hood', 'mage_robe', 'leather_gloves', 'travel_boots'), (
        (2, 'Directed Ward costs 10% less resource.', 'second_efficiency', .1, ()),
        (3, 'Directed Ward duration +0.5s.', 'second_utility', 0.5, ()),
        (4, 'Summon Guard: next Directed Ward costs 30% less, within 3s; once/8s.', 'second_sequence', .3, ()),
    )),
    _set('oathbreaker', 'Oathbreaker', 'knight', ('iron_helmet', 'plate_chest', 'iron_gauntlets', 'iron_boots'), (
        (2, 'Resolve Wave costs 10% less resource.', 'second_efficiency', .1, ()),
        (3, 'Judgment range +6.', 'second_utility', 6, ()),
        (4, 'Judgment: next Resolve Wave costs 30% less, within 3s; once/8s.', 'second_sequence', .3, ()),
    )),
    _set('stillfury', 'Still Fury', 'barbarian', ('iron_helmet', 'plate_chest', 'iron_gauntlets', 'iron_boots'), (
        (2, 'Fury Surge costs 10% less resource.', 'second_efficiency', .1, ()),
        (3, 'Heavy Swing range +4.', 'second_utility', 4, ()),
        (4, 'Heavy Swing: next Fury Surge costs 30% less, within 3s; once/8s.', 'second_sequence', .3, ()),
    )),
    _set('patientedge', 'Patient Edge', 'assassin', ('leather_hood', 'leather_armor', 'leather_gloves', 'travel_boots'), (
        (2, 'Precision Strike costs 10% less resource.', 'second_efficiency', .1, ()),
        (3, 'Prepared Dart range +6.', 'second_utility', 6, ()),
        (4, 'Prepared Dart: next Precision Strike costs 30% less, within 3s; once/8s.', 'second_sequence', .3, ()),
    )),
)})
SET_PIECES = MappingProxyType({p.id: (s, p) for s in EQUIPMENT_SETS.values() for p in s.pieces})


def validate_membership(item):
    """One central identity contract for generation, equipment and persistence."""
    if item.set_id is None and item.set_piece_id is None:
        return
    entry = SET_PIECES.get(item.set_piece_id)
    if (entry is None or entry[0].id != item.set_id or entry[1].base_id != item.base_id
            or item.rarity != 'Rare' or getattr(item, 'legendary_power_id', None) is not None
            or getattr(item, 'legendary_power', None) is not None or item.power_changed):
        raise ValueError('invalid set membership; Set pieces are Rare and cannot carry Legendary powers')


def equipped_sets(items, class_id):
    """Count valid distinct identities/slots/instances; never carried items."""
    counts = {}
    seen_items, seen_slots = set(), set()
    for slot, item in items:
        if item is None or not item.set_id:
            continue
        try:
            validate_membership(item)
        except ValueError:
            continue
        definition, piece = SET_PIECES[item.set_piece_id]
        if slot != piece.slot or slot in seen_slots or item.id in seen_items:
            continue
        counts.setdefault(definition.id, set()).add(piece.id)
        seen_slots.add(slot)
        seen_items.add(item.id)
    return tuple(EquipmentSetView(s.id, s.name, s.class_id, len(counts[s.id]), len(s.pieces),
        class_id == s.class_id, tuple(p.id for p in s.pieces if p.id in counts[s.id]),
        tuple(SetBonusView(b.id, s.id, b.pieces, b.description,
                          class_id == s.class_id and len(counts[s.id]) >= b.pieces) for b in s.bonuses))
        for s in EQUIPMENT_SETS.values() if s.id in counts)


def active_bonuses(items, class_id):
    ids = {b.id for s in equipped_sets(items, class_id) for b in s.bonuses if b.active}
    return tuple(b for s in EQUIPMENT_SETS.values() for b in s.bonuses if b.id in ids)


def set_modifiers(items, class_id):
    return tuple(m for b in active_bonuses(items, class_id) for m in b.modifiers)


def generate_set_piece(set_id, piece_id, item_level, rng):
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    definition, piece = SET_PIECES[piece_id]
    if definition.id != set_id:
        raise ValueError('piece does not belong to set')
    item = replace(generate_item(piece.base_id, Rarity.RARE, item_level, rng),
                   set_id=set_id, set_piece_id=piece_id)
    validate_membership(item)
    return item


def set_resource_cost(skill, cost, bonuses, combo_points=0):
    """Same factual affordability formula in combat and Python readiness."""
    for bonus in bonuses:
        if (bonus.hook == 'second_efficiency' and skill.id == SECOND_SET_ROUTES[bonus.id.split(':')[0]][1]
                or bonus.hook == 'ranged_efficiency' and 'ranged' in skill.tags
                or bonus.hook == 'finisher_efficiency' and skill.combo_spender and combo_points == 3
                or bonus.hook == 'summon_efficiency' and skill.id in ('summon_guard', 'summon_spirit')
                or bonus.hook == 'judgment_efficiency' and skill.id == 'judgment'
                or bonus.hook == 'swing_efficiency' and skill.id == 'heavy_swing'
                or bonus.hook == 'step_efficiency' and skill.id == 'measured_step'):
            cost *= 1 - bonus.value
    return cost
