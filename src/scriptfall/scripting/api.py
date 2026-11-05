"""Public facades expose detached values and command submission only."""
from scriptfall.game.combat.assassin import MarkView

from collections.abc import Callable, Mapping
from math import hypot
from types import MappingProxyType

from scriptfall.game.attributes import AttributePreview, AttributeView
from scriptfall.game.talents import TalentPreview, TalentView
from scriptfall.game.commands import (
    ApplyLegendaryPower,
    Attack,
    CastSkill,
    ChooseDungeonEvent,
    Command,
    DropItem,
    EnterDungeon,
    EquipItem,
    ExitDungeon,
    Explore,
    Interact,
    Move,
    MoveTo,
    PickupItem,
    RerollAffix,
    ReturnToTown,
    SalvageItem,
    StartTraining,
    Stop,
    UnequipItem,
)
from scriptfall.game.consumables import ConsumableView
from scriptfall.game.crafting import (
    RerollOption,
    reroll_cost,
    reroll_options,
    salvage_yield,
)
from scriptfall.game.dungeon.maps import MapView, Tile, TileMap
from scriptfall.game.dungeon.objectives import ObjectiveView
from scriptfall.game.dungeon.pathfinding import NEIGHBORS, find_path
from scriptfall.game.dungeon.world import PERCEPTION_RANGE, ObjectView
from scriptfall.game.economy import MerchantOffer
from scriptfall.game.enhancement import EnhancementCost, enhancement_cost
from scriptfall.game.equipment import compare_item
from scriptfall.game.events import EventView
from scriptfall.game.gems import GemBoard
from scriptfall.game.item_safety import BatchPreview
from scriptfall.game.items.currency import GoldView
from scriptfall.game.items.materials import MaterialView
from scriptfall.game.items.models import ItemView
from scriptfall.game.items.powers import LegendaryPowerView
from scriptfall.game.items.sets import EquipmentSetView, SetBonusView, equipped_sets
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.models import EntityView, HazardView, Snapshot
from scriptfall.game.paragon import ParagonPreview, ParagonView
from scriptfall.game.presets import BuildPresetPreview, BuildPresetView
from scriptfall.game.skills import SkillView
from scriptfall.game.stats import Stats
from scriptfall.game.town import TownNPC
from scriptfall.game.training import TrainingView
from scriptfall.game.journey import JourneyView


def _inside_world(state: Snapshot, x: float, y: float) -> bool:
    return 8 <= x <= state.width - 8 and 8 <= y <= state.height - 8


def _mastered_gems(state: Snapshot) -> tuple[str, ...]:
    return tuple(skill.id for skill in state.skill_catalog if skill.learned)


class EventsAPI:
    def __init__(self, read: Callable[[], Snapshot]) -> None:
        self._read = read

    @property
    def tick(self) -> int:
        """Current simulation tick."""
        return self._read().tick

    def recent(self, limit: int = 50) -> tuple[EventView, ...]:
        """Newest retained facts in chronological order (at most 512)."""
        if type(limit) is not int or limit < 0:
            raise ValueError("limit must be a nonnegative integer")
        return self._read().events[-limit:] if limit else ()

    def since(self, tick: int) -> tuple[EventView, ...]:
        """Retained events with tick strictly greater than tick."""
        return tuple(e for e in self._read().events if e.tick > tick)

    def after(self, event_id: int) -> tuple[EventView, ...]:
        """Retained events with larger IDs; useful for same-tick deduplication."""
        return tuple(e for e in self._read().events if e.id > event_id)


class WorldAPI:
    @property
    def journey(self) -> JourneyView:
        """Earned chapter completion and next goal; never submits an action."""
        return self._read().journey

    def __init__(
        self,
        read: Callable[[], Snapshot],
        submit: Callable[[Command], None] | None = None,
    ) -> None:
        self._read, self._submit = read, submit

    def _terrain_for(self, view: MapView) -> TileMap:
        cached = getattr(self, "_terrain_cache", None)
        if cached is None or cached[0] is not view:
            terrain = TileMap(
                view.width,
                view.height,
                view.tile_size,
                tuple(tuple(tile or Tile.WALL for tile in row) for row in view.tiles),
            )
            self._path_cache = None
            # Publish key and value together, including across script deadlines.
            self._terrain_cache = (view, terrain)
            return terrain
        return cached[1]

    def enemies(self) -> tuple[EntityView, ...]:
        return self._read().enemies

    def nearest_enemy(self) -> EntityView | None:
        state = self._read()
        x, y = state.player.position
        return min(
            state.enemies,
            key=lambda e: hypot(e.position[0] - x, e.position[1] - y),
            default=None,
        )

    def enemies_in_range(self, radius: float) -> tuple[EntityView, ...]:
        state = self._read()
        x, y = state.player.position
        return tuple(
            e
            for e in state.enemies
            if hypot(e.position[0] - x, e.position[1] - y) <= radius
        )

    def items(self) -> tuple[ItemView, ...]:
        return tuple(i for i in self._read().ground_items if isinstance(i, ItemView))

    def gold_drops(self) -> tuple[GoldView, ...]:
        """Known currency facts, independent of equipment loot filters."""
        return tuple(i for i in self._read().ground_items if isinstance(i, GoldView))

    def material_drops(self) -> tuple[MaterialView, ...]:
        return tuple(
            i for i in self._read().ground_items if isinstance(i, MaterialView)
        )

    def town_npcs(self) -> tuple[TownNPC, ...]:
        from scriptfall.game.town import NPCS

        return tuple(NPCS.values()) if self.in_town() else ()

    def merchant_offers(self) -> tuple[MerchantOffer, ...]:
        from scriptfall.game.economy import OFFERS

        return OFFERS if self.in_town() else ()

    def _nearest_drop(self, drop_type):
        state = self._read()
        x, y = state.player.position
        return min(
            (drop for drop in state.ground_items if isinstance(drop, drop_type)),
            key=lambda drop: (
                hypot(drop.position[0] - x, drop.position[1] - y)
                if drop.position
                else float("inf")
            ),
            default=None,
        )

    def nearest_material(self) -> MaterialView | None:
        return self._nearest_drop(MaterialView)

    def nearest_gold(self) -> GoldView | None:
        return self._nearest_drop(GoldView)

    def nearest_item(self) -> ItemView | None:
        return self._nearest_drop(ItemView)

    def distance(
        self,
        a: EntityView | ItemView | ObjectView | tuple[float, float],
        b: EntityView | ItemView | ObjectView | tuple[float, float],
    ) -> float:
        """Euclidean distance between known views or coordinate pairs."""
        from math import dist, isfinite

        positions = tuple(
            value.position if hasattr(value, "position") else value for value in (a, b)
        )
        if any(
            p is None or len(p) != 2 or not all(isfinite(v) for v in p)
            for p in positions
        ):
            raise ValueError("distance requires two finite coordinate pairs")
        return dist(*positions)

    def _nearest_object(self, kind: str) -> ObjectView | None:
        state = self._read()
        return min(
            (obj for obj in state.objects if obj.kind == kind),
            key=lambda obj: self.distance(state.player.position, obj),
            default=None,
        )

    def nearest_chest(self) -> ObjectView | None:
        """Nearest discovered chest, including used chests."""
        return self._nearest_object("chest")

    def nearest_shrine(self) -> ObjectView | None:
        """Nearest discovered shrine, including used shrines."""
        return self._nearest_object("shrine")

    def nearest_door(self) -> ObjectView | None:
        """Nearest discovered door, including open doors."""
        return self._nearest_object("door")

    def current_map(self) -> str:
        return self._read().map_name

    def in_town(self) -> bool:
        return self._read().map_kind == "town"

    def in_dungeon(self) -> bool:
        return self._read().map_kind == "dungeon"

    @property
    def completed_runs(self) -> int:
        return self._read().completed_runs

    def doors(self) -> tuple[ObjectView, ...]:
        return tuple(o for o in self._read().objects if o.kind == "door")

    def chests(self) -> tuple[ObjectView, ...]:
        return tuple(o for o in self._read().objects if o.kind == "chest")

    def dungeon_events(self) -> tuple[ObjectView, ...]:
        """Discovered optional events with descriptions and explicit choices."""
        return tuple(o for o in self._read().objects if o.kind == "event")

    def objective(self) -> "ObjectiveView | None":
        """Immutable aggregate objective facts; no hidden targets or positions."""
        return self._read().objective

    def seals(self) -> tuple[ObjectView, ...]:
        """Only seals revealed by ordinary dungeon discovery."""
        return tuple(o for o in self._read().objects if o.kind == "seal")

    def shrines(self) -> tuple[ObjectView, ...]:
        return tuple(o for o in self._read().objects if o.kind == "shrine")

    def entrance(self) -> ObjectView | None:
        return next((o for o in self._read().objects if o.kind == "entrance"), None)

    def exit(self) -> ObjectView | None:
        return next((o for o in self._read().objects if o.kind == "exit"), None)

    def exit_available(self) -> bool:
        portal = self.exit()
        return portal is not None and portal.state == "active"

    def exploration_complete(self) -> bool:
        return self._read().exploration_target is None

    def is_walkable(self, x: float, y: float) -> bool:
        state = self._read()
        if state.map_view is None:
            return _inside_world(state, x, y)
        return state.map_view.is_walkable(x, y)

    def is_visible(self, x: float, y: float) -> bool:
        state = self._read()
        view = state.map_view
        if view is None:
            return True
        terrain = self._terrain_for(view)
        return hypot(
            x - state.player.position[0], y - state.player.position[1]
        ) <= PERCEPTION_RANGE and terrain.line_clear(
            terrain.cell(*state.player.position), terrain.cell(x, y), view.closed_doors
        )

    def can_interact(self, entity: ObjectView | str) -> bool:
        state = self._read()
        entity_id = entity.id if isinstance(entity, ObjectView) else entity
        obj = next((o for o in state.objects if o.id == entity_id), None)
        if (
            obj is None
            or not state.player.alive
            or hypot(
                obj.position[0] - state.player.position[0],
                obj.position[1] - state.player.position[1],
            )
            > state.interaction_range
        ):
            return False
        view = state.map_view
        if view is None:
            return False
        terrain = self._terrain_for(view)
        closed = (
            view.closed_doors - {terrain.cell(*obj.position)}
            if obj.kind == "door"
            else view.closed_doors
        )
        return terrain.line_clear(
            terrain.cell(*state.player.position),
            terrain.cell(*obj.position),
            frozenset(closed),
        )

    def path_to(self, x: float, y: float) -> tuple[tuple[float, float], ...]:
        """Known tiles only. Closed door destinations resolve to an adjacent tile."""
        state = self._read()
        view = state.map_view
        if view is None:
            return (state.player.position, (x, y)) if _inside_world(state, x, y) else ()
        from math import isfinite

        if not all(isfinite(v) for v in (x, y)):
            return ()
        terrain = self._terrain_for(view)
        start, goal = terrain.cell(*state.player.position), terrain.cell(x, y)
        cached = self._path_cache
        if cached is not None and cached[0] == (start, goal):
            return cached[1]
        goals = (
            [(goal[0] + dx, goal[1] + dy) for dx, dy in NEIGHBORS]
            if goal in view.closed_doors
            else [goal]
        )
        paths = [
            path
            for destination in goals
            if (path := find_path(terrain, start, destination, view.closed_doors))
        ]
        path = min(paths, key=lambda p: (len(p), p)) if paths else ()
        result = tuple(terrain.center(cell) for cell in path)
        self._path_cache = ((start, goal), result)
        return result

    def available_dungeon_tiers(self) -> tuple[int, ...]:
        return self._read().available_tiers

    def current_dungeon_tier(self) -> int | None:
        return self._read().dungeon_tier

    def available_dungeon_themes(self) -> tuple[str, ...]:
        return self._read().available_themes

    def hazards(self) -> tuple[HazardView, ...]:
        return self._read().hazards

    def current_dungeon_theme(self) -> str | None:
        return self._read().dungeon_theme

    def enter_dungeon(
        self, seed: int | None = None, *, tier: int = 1, theme: str = "ashen_catacombs"
    ) -> None:
        if self._submit is None:
            raise RuntimeError("World API has no command sink")
        self._submit(EnterDungeon(seed, tier, theme))

    def available_challenges(self) -> tuple[int, ...]:
        return tuple(c.level for c in self._read().challenges if c.available)

    def highest_completed_challenge(self) -> int:
        return max((c.level for c in self._read().challenges if c.completed), default=0)

    def challenge_progress(self) -> tuple:
        return self._read().challenges

    def mutators(self) -> tuple:
        """Immutable factual active run rules, in selection order."""
        return self._read().mutators

    def mutator_challenge(self) -> int:
        return self._read().mutator_challenge

    def mutator_reward_percent(self) -> int:
        return self._read().mutator_reward_percent

    def current_challenge(self) -> int:
        return self._read().current_challenge

    def challenge_modifiers(self) -> tuple[str, ...]:
        return self._read().challenge_modifiers

    def enter_challenge(
        self, level: int, theme: str = "ashen_catacombs", seed: int | None = None
    ) -> None:
        from scriptfall.game.challenges import MAX_CHALLENGE

        if type(level) is not int or not 1 <= level <= MAX_CHALLENGE:
            raise ValueError(f"challenge must be between 1 and {MAX_CHALLENGE}")
        if self._submit is None:
            raise RuntimeError("World API has no command sink")
        self._submit(EnterDungeon(seed, 7, theme, level))

    def start_training(self) -> None:
        if self._submit is None:
            raise RuntimeError("World API has no command sink")
        self._submit(StartTraining())

    def training_dummy(self) -> EntityView | None:
        return next(
            (e for e in self._read().enemies if e.monster_id == "training_dummy"), None
        )

    def training_results(self) -> TrainingView:
        return self._read().training

    def exit_dungeon(self) -> None:
        if self._submit is None:
            raise RuntimeError("World API has no command sink")
        self._submit(ExitDungeon())

    def return_to_town(self) -> None:
        """Queue retreat for a living dungeon player, forfeiting completion rewards."""
        if self._submit is None:
            raise RuntimeError("World API has no command sink")
        self._submit(ReturnToTown())


class PlayerAPI:
    @property
    def gold(self) -> int:
        return self._read().gold

    def __init__(
        self, read: Callable[[], Snapshot], submit: Callable[[Command], None]
    ) -> None:
        self._read, self._submit = read, submit

    @property
    def hp(self) -> float:
        return self._read().player.hp

    @property
    def max_hp(self) -> float:
        return self._read().player.max_hp

    @property
    def hp_percent(self) -> float:
        player = self._read().player
        return 100 * player.hp / player.max_hp

    @property
    def position(self) -> tuple[float, float]:
        return self._read().player.position

    def move_to(self, x: float, y: float) -> None:
        self._submit(MoveTo(x, y))

    def move(self, direction: str) -> None:
        dx, dy = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[
            direction
        ]
        self._submit(Move(dx, dy))

    @property
    def evade_state(self):
        """Immutable charge, recharge and current-window facts; no prediction."""
        return self._read().evade

    def evade(self, direction: str | tuple[float, float]) -> None:
        """Queue explicit cardinal or world-space vector intent."""
        from scriptfall.game.commands import Evade
        if isinstance(direction, str):
            direction = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[direction]
        if not isinstance(direction, (tuple, list)) or len(direction) != 2:
            raise TypeError('Direction must contain two numbers or be a cardinal name')
        self._submit(Evade(*direction))

    def stop(self) -> None:
        self._submit(Stop())

    def minions(self) -> tuple:
        """Immutable owned minion facts; hidden positions/targets are omitted."""
        return self._read().minions

    def focus_minions(self, target: EntityView | int) -> None:
        """Queue focus on an explicitly supplied visible enemy; no instant attack."""
        from scriptfall.game.commands import FocusMinions

        self._submit(
            FocusMinions(target.id if isinstance(target, EntityView) else target)
        )

    def regroup_minions(self) -> None:
        """Queue legal regroup movement; no healing, teleport or cooldown reset."""
        from scriptfall.game.commands import RegroupMinions

        self._submit(RegroupMinions())

    def attack(self, target: EntityView | int) -> None:
        self._submit(Attack(target if isinstance(target, int) else target.id))

    @property
    def class_name(self) -> str:
        return self._read().class_name

    @property
    def resource_name(self) -> str:
        return self._read().resource_name

    @property
    def resource(self) -> float:
        return self._read().resource

    @property
    def max_resource(self) -> float:
        return self._read().max_resource

    @property
    def mark(self) -> MarkView | None:
        return self._read().mark

    @property
    def combo_points(self) -> int:
        return self._read().combo_points

    @property
    def max_combo_points(self) -> int:
        return self._read().max_combo_points

    @property
    def flow(self) -> int:
        return self._read().flow

    @property
    def max_flow(self) -> int:
        return self._read().max_flow

    @property
    def flow_remaining(self) -> float:
        return self._read().flow_remaining

    def effects(self) -> tuple:
        return self._read().player.effects

    def traps(self) -> tuple:
        return self._read().traps

    def skills(self) -> tuple[SkillView, ...]:
        return self._read().skills

    @property
    def skill_points(self) -> int:
        return self._read().skill_points

    def learned_skills(self) -> tuple[SkillView, ...]:
        return tuple(s for s in self._read().skill_catalog if s.learned)

    def equipped_skills(self) -> tuple[SkillView, ...]:
        return self.skills()

    def skill_slots(self) -> tuple[str | None, ...]:
        return self._read().skill_slots

    def gem_board(self) -> GemBoard:
        """Detached board, including placements, active links, stock and quick bindings."""
        return self._read().gem_board

    def preview_gem(self, gem_id: str, x: int, y: int, rotation: int = 0) -> GemBoard:
        """Return the proposed layout from one observation; reject an illegal footprint."""
        from scriptfall.game.gem_actions import preview_placement

        state = self._read()
        return preview_placement(state.gem_board, gem_id, x, y, rotation,
                                 learned=_mastered_gems(state), level=state.progression.level)

    def gem_shapes(self, gem_id: str) -> tuple[str, ...]:
        """Shape variants owned for this gem type, from one character observation."""
        state = self._read()
        return state.gem_board.owned_shapes(gem_id, _mastered_gems(state))

    def select_gem_shape(self, gem_id: str, variant: str) -> None:
        from scriptfall.game.commands import SelectGemShape

        self._submit(SelectGemShape(gem_id, variant))

    def place_gem(self, gem_id: str, x: int, y: int, rotation: int = 0) -> None:
        from scriptfall.game.commands import PlaceGem

        self._submit(PlaceGem(gem_id, x, y, rotation))

    def remove_gem(self, gem_id: str) -> None:
        from scriptfall.game.commands import RemoveGem

        self._submit(RemoveGem(gem_id))

    def bind_gem(self, gem_id: str | None, slot: int) -> None:
        from scriptfall.game.commands import BindGem

        self._submit(BindGem(gem_id, slot))

    def reroll_gem(self, gem_id: str) -> None:
        from scriptfall.game.commands import RerollGem

        self._submit(RerollGem(gem_id))

    def set_gem_autocast(self, enabled: bool) -> None:
        from scriptfall.game.commands import SetGemAutocast

        self._submit(SetGemAutocast(enabled))

    def available_skills(self) -> tuple[SkillView, ...]:
        return self._read().skill_catalog

    def skill_rank(self, skill_id: str) -> int:
        return next((s.rank for s in self._read().skill_catalog if s.id == skill_id), 0)

    def learn_skill(self, skill_id: str) -> None:
        from scriptfall.game.commands import LearnSkill

        self._submit(LearnSkill(skill_id))

    def upgrade_skill(self, skill_id: str) -> None:
        from scriptfall.game.commands import UpgradeSkill

        self._submit(UpgradeSkill(skill_id))

    def equip_skill(self, skill_id: str, slot: int) -> None:
        from scriptfall.game.commands import EquipSkill

        self._submit(EquipSkill(skill_id, slot))

    def unequip_skill(self, slot: int) -> None:
        from scriptfall.game.commands import UnequipSkill

        self._submit(UnequipSkill(slot))

    @property
    def paragon(self) -> ParagonView:
        """Immutable character-specific Paragon level, XP, threshold and allocations."""
        return self._read().paragon

    def preview_paragon(self, node: str, quantity: int = 1) -> ParagonPreview:
        """Pure final-stat preview of a proposed Paragon allocation."""
        from scriptfall.game.paragon import preview_snapshot

        return preview_snapshot(self._read(), node, quantity)

    def allocate_paragon(self, node: str, quantity: int = 1) -> None:
        """Queue town-only Paragon investment; live authority checks budget and cap."""
        from scriptfall.game.commands import AllocateParagon

        self._submit(AllocateParagon(node, quantity))

    def reset_paragon(self) -> None:
        """Queue a free town-only allocation reset, preserving earned progression."""
        from scriptfall.game.commands import ResetParagon

        self._submit(ResetParagon())

    @property
    def attribute_points(self) -> int:
        from scriptfall.game.attributes import available_points

        state = self._read()
        return available_points(state.progression.level, state.attribute_allocations)

    def attributes(self) -> tuple[AttributeView, ...]:
        from scriptfall.game.attributes import attribute_views

        state = self._read()
        return attribute_views(state.class_id, state.attribute_allocations)

    def preview_attribute(self, attribute: str, quantity: int = 1) -> AttributePreview:
        from scriptfall.game.attributes import preview_snapshot

        return preview_snapshot(self._read(), attribute, quantity)

    def allocate_attribute(self, attribute: str, quantity: int = 1) -> None:
        from scriptfall.game.commands import AllocateAttribute

        self._submit(AllocateAttribute(attribute, quantity))

    def reset_attributes(self) -> None:
        from scriptfall.game.commands import ResetAttributes

        self._submit(ResetAttributes())

    @property
    def talent_points(self) -> int:
        from scriptfall.game.talents import validate_allocations
        state = self._read()
        return validate_allocations(state.class_id, state.progression.level, state.talent_allocations)

    def talents(self) -> tuple[TalentView, ...]:
        from scriptfall.game.talents import views
        state = self._read()
        return views(state.class_id, state.progression.level, state.talent_allocations)

    def preview_talent(self, node_id: str) -> TalentPreview:
        from scriptfall.game.talents import preview_snapshot
        return preview_snapshot(self._read(), node_id)

    def allocate_talent(self, node_id: str) -> None:
        from scriptfall.game.commands import AllocateTalent
        self._submit(AllocateTalent(node_id))

    def reset_talents(self) -> None:
        from scriptfall.game.commands import ResetTalents
        self._submit(ResetTalents())

    def build_presets(self) -> tuple[BuildPresetView, ...]:
        return self._read().build_presets

    def save_build_preset(self, name: str, capture_equipment: bool = False) -> None:
        from scriptfall.game.commands import SaveBuildPreset

        self._submit(SaveBuildPreset(name, capture_equipment))

    def rename_build_preset(self, preset_id: str, name: str) -> None:
        from scriptfall.game.commands import RenameBuildPreset

        self._submit(RenameBuildPreset(preset_id, name))

    def overwrite_build_preset(self, preset_id: str, capture_equipment: bool = False) -> None:
        from scriptfall.game.commands import OverwriteBuildPreset

        self._submit(OverwriteBuildPreset(preset_id, capture_equipment))

    def preview_build_preset(self, preset_id: str, mode: str = "full") -> BuildPresetPreview:
        from scriptfall.game.presets import preview_preset

        return preview_preset(self._read(), preset_id, mode)

    def apply_build_preset(self, preset_id: str, mode: str = "full") -> None:
        from scriptfall.game.commands import ApplyBuildPreset

        self._submit(ApplyBuildPreset(preset_id, mode))

    def delete_build_preset(self, preset_id: str) -> None:
        from scriptfall.game.commands import DeleteBuildPreset

        self._submit(DeleteBuildPreset(preset_id))

    def respec_skills(self) -> None:
        from scriptfall.game.commands import RespecSkills

        self._submit(RespecSkills())

    def unlocked_skills(self) -> tuple[SkillView, ...]:
        return tuple(skill for skill in self.skills() if skill.unlocked)

    @property
    def level(self) -> int:
        return self._read().progression.level

    @property
    def xp(self) -> int:
        return self._read().progression.xp

    @property
    def xp_to_next_level(self) -> int:
        return self._read().progression.xp_to_next_level

    @property
    def progress_to_next_level(self) -> float:
        return self._read().progression.progress_to_next_level

    def cooldown(self, skill_id: str) -> float:
        """Read an owned skill gem's cooldown, including while it is stored."""
        state = self._read()
        for skill in state.skill_catalog:
            if skill.id == skill_id and (skill.learned or skill.equipped or
                    (state.gem_board is not None and state.gem_board.copies(skill_id, ()) > 0)):
                return skill.remaining_cooldown
        raise ValueError(f"Unknown or unlearned skill: {skill_id}")

    def skill_ready(self, skill_id: str) -> bool:
        state = self._read()
        return state.player.alive and any(
            s.id == skill_id
            and s.category == "active"
            and s.unlocked
            and not s.preview_reason
            and s.remaining_cooldown <= 1e-9
            and s.effective_resource_cost is not None
            and state.resource >= s.effective_resource_cost
            for s in state.skills
        )

    def cast(
        self,
        skill_id: str,
        target: EntityView | int | None = None,
        *,
        position: tuple[float, float] | None = None,
        direction: tuple[float, float] | None = None,
        target_self: bool = False,
    ) -> None:
        target_id = target.id if isinstance(target, EntityView) else target
        self._submit(CastSkill(skill_id, target_id, position, direction, target_self))

    @property
    def stats(self) -> Stats:
        return self._read().stats

    @property
    def loot_filter(self):
        return self._read().loot_filter

    @property
    def auto_loot_policy(self):
        return self._read().auto_loot_policy

    @property
    def auto_loot_enabled(self) -> bool:
        return self._read().auto_loot_enabled

    @property
    def auto_loot_status(self) -> str:
        return self._read().auto_loot_status

    @property
    def pickup_range(self) -> float:
        return self._read().pickup_range

    @property
    def inventory_capacity(self) -> int:
        return self._read().inventory_capacity

    def consumables(self) -> tuple[ConsumableView, ...]:
        return self._read().consumables

    def potion_count(self, consumable_id: str = "health_potion") -> int:
        view = next(
            (v for v in self.consumables() if v.definition.id == consumable_id), None
        )
        if view is None:
            raise ValueError("unknown consumable")
        return view.quantity

    def use_consumable(self, consumable_id: str = "health_potion") -> None:
        from scriptfall.game.commands import UseConsumable

        self._submit(UseConsumable(consumable_id))

    def enhancement_cost(self, item: ItemView | str) -> EnhancementCost:
        state = self._read()
        id = item if isinstance(item, str) else item.id
        owned = (*state.inventory, *(e.item for e in state.equipment if e.item))
        view = next((i for i in owned if i.id == id), None)
        if view is None:
            raise ValueError("item is not owned")
        return enhancement_cost(view)

    def materials(self) -> Mapping[str, int]:
        return MappingProxyType(dict(self._read().materials))

    def legendary_powers(self) -> tuple[LegendaryPowerView, ...]:
        return self._read().legendary_library

    @staticmethod
    def _carried(inventory, item):
        item_id = item if isinstance(item, str) else item.id
        known = next((i for i in inventory if i.id == item_id), None)
        if known is None:
            raise ValueError("item is not in inventory")
        return known

    def salvage_yield(self, item: ItemView | str) -> Mapping[str, int]:
        return salvage_yield(self._carried(self._read().inventory, item))

    def salvage(self, item: ItemView | str) -> None:
        self._submit(SalvageItem(item if isinstance(item, str) else item.id))

    def reroll_cost(self, item: ItemView | str) -> Mapping[str, int]:
        return reroll_cost(self._carried(self._read().inventory, item))

    def reroll_options(
        self, item: ItemView | str, affix_index: int
    ) -> tuple[RerollOption, ...]:
        state = self._read()
        return reroll_options(
            self._carried(state.inventory, item),
            affix_index,
            state.crafting_identity,
            state.crafting_sequence,
        )

    def reroll(
        self,
        item: ItemView | str,
        affix_index: int,
        choice: int,
        *,
        sequence: int | None = None,
    ) -> None:
        self._submit(
            RerollAffix(
                item if isinstance(item, str) else item.id,
                affix_index,
                choice,
                self._read().crafting_sequence if sequence is None else sequence,
            )
        )

    def apply_legendary_power(self, item: ItemView | str, power_id: str) -> None:
        self._submit(
            ApplyLegendaryPower(item if isinstance(item, str) else item.id, power_id)
        )

    def set_protected(self, item_id: str, protected: bool) -> None:
        from scriptfall.game.commands import SetItemProtected

        self._submit(SetItemProtected(item_id, protected, self._read().character_id))

    def preview_sell(self, item_ids: tuple[str, ...]) -> BatchPreview:
        from scriptfall.game.item_safety import preview_batch

        return preview_batch(self._read(), "sell", item_ids)

    def preview_salvage(self, item_ids: tuple[str, ...]) -> BatchPreview:
        from scriptfall.game.item_safety import preview_batch

        return preview_batch(self._read(), "salvage", item_ids)

    def sell_batch(self, preview: BatchPreview) -> None:
        from scriptfall.game.commands import ExecuteItemBatch
        from scriptfall.game.item_safety import validate_preview

        validate_preview(preview)
        if preview.action != "sell":
            raise ValueError("Expected sell preview")
        self._submit(ExecuteItemBatch(preview))

    def salvage_batch(self, preview: BatchPreview) -> None:
        from scriptfall.game.commands import ExecuteItemBatch
        from scriptfall.game.item_safety import validate_preview

        validate_preview(preview)
        if preview.action != "salvage":
            raise ValueError("Expected salvage preview")
        self._submit(ExecuteItemBatch(preview))

    @property
    def stash_capacity(self) -> int:
        return self._read().stash_capacity

    def stash(self) -> tuple[ItemView, ...]:
        return self._read().stash

    def deposit(self, item_id: str) -> None:
        from scriptfall.game.commands import DepositItem

        self._submit(DepositItem(item_id, self._read().character_id))

    def withdraw(self, item_id: str) -> None:
        from scriptfall.game.commands import WithdrawItem

        self._submit(WithdrawItem(item_id, self._read().character_id))

    def inventory(self) -> tuple[ItemView, ...]:
        return self._read().inventory

    def equipment(self) -> Mapping[EquipmentSlot, ItemView | None]:
        return MappingProxyType(
            {view.slot: view.item for view in self._read().equipment}
        )

    def equipment_sets(self) -> tuple[EquipmentSetView, ...]:
        """Detached factual counts and every threshold for currently worn sets."""
        state = self._read()
        return equipped_sets(
            tuple((v.slot, v.item) for v in state.equipment), state.class_id
        )

    def active_set_bonuses(self) -> tuple[SetBonusView, ...]:
        return tuple(b for s in self.equipment_sets() for b in s.bonuses if b.active)

    def pickup(self, item: ItemView | GoldView | MaterialView | str) -> None:
        self._submit(
            PickupItem(
                item.id
                if isinstance(item, (ItemView, GoldView, MaterialView))
                else item
            )
        )

    def drop(self, item: ItemView | str) -> None:
        self._submit(DropItem(item.id if isinstance(item, ItemView) else item))

    def equip(
        self, item: ItemView | str, slot: EquipmentSlot | str | None = None
    ) -> None:
        self._submit(EquipItem(item.id if isinstance(item, ItemView) else item, slot))

    def unequip(self, slot: EquipmentSlot | str) -> None:
        self._submit(UnequipItem(slot))

    def compare(
        self, item: ItemView | str, slot: EquipmentSlot | str | None = None
    ) -> Mapping[str, float]:
        state = self._read()
        item_id = item.id if isinstance(item, ItemView) else item
        if state is not getattr(self, "_comparison_state", None):
            parts = (state.ground_items, state.inventory, state.equipment)
            if parts != getattr(self, "_comparison_parts", None):
                known = {}
                for views in (
                    state.ground_items,
                    state.inventory,
                    (view.item for view in state.equipment if view.item is not None),
                ):
                    for view in views:
                        known.setdefault(view.id, view)
                self._comparison_items = known
                self._comparison_parts = parts
            self._comparison_state = state
            context = (
                state.base_stats,
                state.primary_stat,
                state.intrinsic_modifiers,
                state.equipment,
                state.class_id,
            )
            if context != getattr(self, "_comparison_context", None):
                self._comparison_results = {}
                self._comparison_context = context
        try:
            candidate = self._comparison_items.get(item_id)
        except TypeError:
            candidate = None
        if not isinstance(candidate, ItemView):
            raise ValueError("Unknown, stale or non-equipment item")
        key = (candidate, slot)
        if key in self._comparison_results:
            return self._comparison_results[key]
        result = compare_item(
            state.base_stats,
            state.primary_stat,
            state.intrinsic_modifiers,
            state.equipment,
            candidate,
            slot,
            class_id=state.class_id,
        )
        if len(self._comparison_results) >= 512:
            self._comparison_results.clear()
        self._comparison_results[key] = result
        return result

    @property
    def interaction_range(self) -> float:
        return self._read().interaction_range

    def interact(self, entity: ObjectView | str) -> None:
        self._submit(Interact(entity.id if isinstance(entity, ObjectView) else entity))

    def choose_event(self, entity: ObjectView | str, choice: str) -> None:
        """Choose accept or leave; simulation validates discovery, range and costs."""
        self._submit(
            ChooseDungeonEvent(
                entity.id if isinstance(entity, ObjectView) else entity, choice
            )
        )

    def explore(self) -> None:
        self._submit(Explore())
