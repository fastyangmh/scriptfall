"""Domain state and detached read models; no graphics dependencies."""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from scriptfall.game.gems import GemBoard

from scriptfall.game.combat.assassin import MarkView
from scriptfall.game.paragon import ParagonView
from dataclasses import dataclass, field
from math import hypot
from scriptfall.game.combat.effects import StatusEffect, StatusView
from scriptfall.game.skills import SkillView
from scriptfall.game.stats import CharacterStats, PrimaryStat, StatModifier, Stats
from scriptfall.game.items.currency import GoldView
from scriptfall.game.items.materials import MaterialView
from scriptfall.game.consumables import ConsumableView
from scriptfall.game.items.models import EquipmentView, ItemView
from scriptfall.game.dungeon.maps import MapView
from scriptfall.game.dungeon.world import ObjectView
from scriptfall.game.dungeon.objectives import ObjectiveView
from scriptfall.game.skills import DamageType
from scriptfall.game.progression import ProgressionView
from scriptfall.game.events import EventView
from scriptfall.game.challenges import ChallengeView
from scriptfall.game.training import TrainingView
from scriptfall.game.items.powers import LegendaryPowerView
from scriptfall.game.loot_policy import LootPolicy
from scriptfall.game.evade import EvadeView
from scriptfall.game.journey import JourneyView, journey_view


@dataclass(frozen=True)
class EntityView:
    id: int
    name: str
    position: tuple[float, float]
    hp: float
    max_hp: float
    effects: tuple[StatusView, ...] = ()
    monster_id: str = ''
    elite: str = ''
    is_boss: bool = False
    level: int = 1
    elite_modifiers: tuple[str, ...] = ()
    reach: float = 18
    attack_cooldown: float = 0

    @property
    def alive(self) -> bool:
        return self.hp > 0


@dataclass
class Entity:
    id: int
    name: str
    x: float
    y: float
    stats: CharacterStats
    reach: float = 18
    cooldown: float = 0
    effects: list[StatusEffect] = field(default_factory=list)
    monster_id: str = ''
    elite: str = ''
    is_boss: bool = False
    detection_range: float = 150
    damage_type: DamageType = DamageType.PHYSICAL
    level: int = 1
    dungeon_tier: int = 1
    elite_modifiers: tuple[str, ...] = ()

    @property
    def hp(self) -> float:
        return self.stats.health

    @hp.setter
    def hp(self, value: float) -> None:
        self.stats.health = max(0, min(self.max_hp, value))

    @property
    def max_hp(self) -> float:
        return self.stats.derived.max_health

    @property
    def damage(self) -> float:
        return self.stats.derived.attack_power

    @property
    def speed(self) -> float:
        return self.stats.derived.movement_speed

    def view(self, *, visible_source_ids: set[int] | None = None) -> EntityView:
        # Internal views can retain ownership IDs. Public publishers supply the
        # current visible/owned actor set so effects cannot reveal hidden sources.
        effects = tuple(StatusView(e.id, e.duration,
                        'unseen' if (visible_source_ids is not None and type(e.source) is int
                                     and e.source != self.id and e.source not in visible_source_ids) else e.source,
                        e.remaining, e.movement_multiplier, e.stat_modifiers, e.tick_interval, e.tick_remaining, e.tick_damage, e.direction, e.position, e.radius, e.cone_cosine, e.resolve_generated)
                        for e in self.effects)
        return EntityView(self.id, self.name, (self.x, self.y), self.hp, self.max_hp, effects, self.monster_id, self.elite, self.is_boss, self.level, self.elite_modifiers, self.reach, self.cooldown)

    def distance(self, other: 'Entity') -> float:
        return hypot(self.x - other.x, self.y - other.y)


@dataclass(frozen=True)
class HazardView:
    position: tuple[float, float]
    radius: float
    remaining: float
    damage_type: DamageType
    duration: float = 1
    label: str = 'BLAST'


@dataclass(frozen=True)
class Snapshot:
    journey: JourneyView = field(default=journey_view(1, frozenset(), frozenset()), kw_only=True)
    talent_allocations: tuple[tuple[str, int], ...] = field(default=(), kw_only=True)
    talent_preview_modifiers: tuple[StatModifier, ...] = field(default=(), kw_only=True)
    evade: EvadeView = field(default=EvadeView(), kw_only=True)
    loot_filter: LootPolicy = field(default=LootPolicy(), kw_only=True)
    auto_loot_policy: LootPolicy = field(default=LootPolicy(False, False, False, False, False), kw_only=True)
    auto_loot_enabled: bool = field(default=False, kw_only=True)
    auto_loot_status: str = field(default="", kw_only=True)
    player: EntityView
    enemies: tuple[EntityView, ...]
    width: int
    height: int
    class_name: str
    resource_name: str
    resource: float
    max_resource: float
    stats: Stats
    skills: tuple[SkillView, ...]
    ground_items: tuple[ItemView | GoldView | MaterialView, ...]
    inventory: tuple[ItemView, ...]
    equipment: tuple[EquipmentView, ...]
    inventory_capacity: int
    base_stats: Stats
    primary_stat: PrimaryStat
    intrinsic_modifiers: tuple[StatModifier, ...]
    pickup_range: float
    map_kind: str
    map_name: str
    map_view: MapView | None
    objects: tuple[ObjectView, ...]
    completed_runs: int
    interaction_range: float
    exploration_target: tuple[float, float] | None
    progression: ProgressionView = ProgressionView(1, 0, 100)
    available_tiers: tuple[int, ...] = (1,)
    dungeon_tier: int | None = None
    level_notice: str = ''
    tick: int = 0
    events: tuple[EventView, ...] = ()
    dungeon_theme: str | None = None
    available_themes: tuple[str, ...] = ('ashen_catacombs',)
    hazards: tuple[HazardView, ...] = ()
    materials: tuple[tuple[str, int], ...] = ()
    legendary_library: tuple[LegendaryPowerView, ...] = ()
    crafting_sequence: int = 0
    crafting_identity: int = 0
    challenges: tuple[ChallengeView, ...] = ()
    current_challenge: int = 0
    challenge_modifiers: tuple[str, ...] = ()
    training: TrainingView = TrainingView()
    skill_points: int = 0
    skill_catalog: tuple[SkillView, ...] = ()
    skill_slots: tuple[str | None, ...] = (None, None, None, None)
    combo_points: int = 0
    max_combo_points: int = 0
    mark: MarkView | None = field(default=None, kw_only=True)
    flow: int = 0
    max_flow: int = 0
    flow_remaining: float = 0
    traps: tuple = ()
    gold: int = 0
    economy_sequence: int = 0
    consumables: tuple[ConsumableView, ...] = ()
    class_id: str = ''

    attribute_allocations: tuple[tuple[str, int], ...] = (("strength", 0), ("dexterity", 0), ("intelligence", 0))
    attribute_preview_modifiers: tuple[StatModifier, ...] = ()
    character_id: str = ''
    scene_id: tuple[str, str, int] = field(default=('', '', 0), kw_only=True)
    character_name: str = 'Player'
    build_presets: tuple = ()
    preset_base_modifiers: tuple[StatModifier, ...] = ()
    preset_intrinsic_modifiers: tuple[StatModifier, ...] = field(default=(), kw_only=True)
    temporary_stat_modifiers: tuple[StatModifier, ...] = ()
    paragon: ParagonView = ParagonView()
    paragon_preview_modifiers: tuple[StatModifier, ...] = ()
    minions: tuple = ()
    minion_order: str = "follow"
    minion_focus: int | None = None
    minion_cap: int = 3
    minion_type_cap: int = 2
    objective: 'ObjectiveView | None' = None
    stash: tuple[ItemView, ...] = ()
    stash_capacity: int = 60
    inventory_slots: tuple = field(default=(), kw_only=True)
    stash_slots: tuple = field(default=(), kw_only=True)
    destructive_services: tuple[str, ...] = ()
    mutators: tuple = ()
    mutator_challenge: int = 0
    mutator_reward_percent: int = 100
    gem_board: "GemBoard | None" = field(default=None, kw_only=True)
