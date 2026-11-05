"""Shared intentions submitted by input and automation."""
from dataclasses import dataclass, replace
from collections import Counter, deque
from contextlib import contextmanager
from contextvars import ContextVar
from numbers import Real
from scriptfall.game.items.slots import EquipmentSlot


@dataclass(frozen=True)
class FocusMinions:
    target_id: int


@dataclass(frozen=True)
class RegroupMinions:
    pass


@dataclass(frozen=True)
class AllocateTalent:
    node_id: str


@dataclass(frozen=True)
class ResetTalents:
    pass


TALENT_COMMAND_TYPES = (AllocateTalent, ResetTalents)


MINION_COMMAND_TYPES = (FocusMinions, RegroupMinions)


@dataclass(frozen=True)
class MoveTo:
    x: float
    y: float


@dataclass(frozen=True)
class Move:
    dx: float
    dy: float


@dataclass(frozen=True)
class Evade:
    dx: float
    dy: float


@dataclass(frozen=True)
class Stop:
    pass


@dataclass(frozen=True)
class Attack:
    target_id: int
    # Python retains pursuit/repeat; manual attacks are a single stationary cast.
    pursue: bool = True


@dataclass(frozen=True)
class CastSkill:
    skill_id: str
    target_id: int | None = None
    position: tuple[float, float] | None = None
    direction: tuple[float, float] | None = None
    target_self: bool = False


@dataclass(frozen=True)
class PickupItem:
    item_id: str


@dataclass(frozen=True)
class DropItem:
    item_id: str


@dataclass(frozen=True)
class EquipItem:
    item_id: str
    slot: EquipmentSlot | str | None = None


@dataclass(frozen=True)
class UnequipItem:
    slot: EquipmentSlot | str


@dataclass(frozen=True)
class SalvageItem:
    item_id: str


@dataclass(frozen=True)
class RerollAffix:
    item_id: str
    affix_index: int
    choice: int
    sequence: int


@dataclass(frozen=True)
class ApplyLegendaryPower:
    item_id: str
    power_id: str


@dataclass(frozen=True)
class LearnSkill:
    skill_id: str


@dataclass(frozen=True)
class UpgradeSkill:
    skill_id: str


@dataclass(frozen=True)
class EquipSkill:
    skill_id: str
    slot: int


@dataclass(frozen=True)
class UnequipSkill:
    slot: int


@dataclass(frozen=True)
class RespecSkills:
    pass


@dataclass(frozen=True)
class PlaceGem:
    gem_id: str
    x: int
    y: int
    rotation: int = 0


@dataclass(frozen=True)
class RemoveGem:
    gem_id: str


@dataclass(frozen=True)
class BindGem:
    gem_id: str | None
    slot: int


@dataclass(frozen=True)
class RerollGem:
    gem_id: str


@dataclass(frozen=True)
class SelectGemShape:
    gem_id: str
    variant: str


@dataclass(frozen=True)
class SetGemAutocast:
    enabled: bool


GemCommand = PlaceGem | RemoveGem | BindGem | RerollGem | SelectGemShape | SetGemAutocast
GEM_COMMAND_TYPES = (PlaceGem, RemoveGem, BindGem, RerollGem, SelectGemShape, SetGemAutocast)


@dataclass(frozen=True)
class BuyItem:
    offer_id: str
    sequence: int

@dataclass(frozen=True)
class SellItem:
    item_id: str
    sequence: int

@dataclass(frozen=True)
class EnhanceItem:
    item_id: str
    sequence: int

@dataclass(frozen=True)
class UseConsumable:
    consumable_id: str = 'health_potion'

ECONOMY_COMMAND_TYPES = (BuyItem, SellItem, EnhanceItem)

@dataclass(frozen=True)
class AllocateAttribute:
    attribute: str
    quantity: int = 1


@dataclass(frozen=True)
class ResetAttributes:
    pass


@dataclass(frozen=True)
class SaveBuildPreset:
    name: str
    capture_equipment: bool = False


@dataclass(frozen=True)
class RenameBuildPreset:
    preset_id: str
    name: str


@dataclass(frozen=True)
class OverwriteBuildPreset:
    preset_id: str
    capture_equipment: bool = False


@dataclass(frozen=True)
class ApplyBuildPreset:
    preset_id: str
    mode: str = "full"


@dataclass(frozen=True)
class DeleteBuildPreset:
    preset_id: str


PRESET_COMMAND_TYPES = (SaveBuildPreset, RenameBuildPreset, OverwriteBuildPreset, ApplyBuildPreset, DeleteBuildPreset)

ATTRIBUTE_COMMAND_TYPES = (AllocateAttribute, ResetAttributes)

BUILD_COMMAND_TYPES = (LearnSkill, UpgradeSkill, EquipSkill, UnequipSkill, RespecSkills)
BuildCommand = LearnSkill | UpgradeSkill | EquipSkill | UnequipSkill | RespecSkills


CRAFT_COMMAND_TYPES = (SalvageItem, RerollAffix, ApplyLegendaryPower)


@dataclass(frozen=True)
class DepositItem:
    item_id: str
    character_id: str

@dataclass(frozen=True)
class WithdrawItem:
    item_id: str
    character_id: str

@dataclass(frozen=True)
class SetItemProtected:
    item_id: str
    protected: bool
    character_id: str

@dataclass(frozen=True)
class ExecuteItemBatch:
    preview: object

SAFETY_COMMAND_TYPES = (SetItemProtected, ExecuteItemBatch)

STASH_COMMAND_TYPES = (DepositItem, WithdrawItem)

ItemCommand = PickupItem | DropItem | EquipItem | UnequipItem
ITEM_COMMAND_TYPES = (PickupItem, DropItem, EquipItem, UnequipItem)
@dataclass(frozen=True)
class Interact:
    entity_id: str


@dataclass(frozen=True)
class ChooseDungeonEvent:
    entity_id: str
    choice: str


@dataclass(frozen=True)
class EnterDungeon:
    seed: int | None = None
    tier: int = 1
    theme: str = 'ashen_catacombs'
    challenge: int = 0


@dataclass(frozen=True)
class ExitDungeon:
    pass


@dataclass(frozen=True)
class ReturnToTown:
    """Abandon the current dungeon without claiming completion rewards."""
    pass


@dataclass(frozen=True)
class Explore:
    pass


@dataclass(frozen=True)
class StartTraining:
    pass


@dataclass(frozen=True)
class AllocateParagon:
    node: str
    quantity: int = 1

@dataclass(frozen=True)
class ResetParagon:
    pass

PARAGON_COMMAND_TYPES = (AllocateParagon, ResetParagon)

WORLD_COMMAND_TYPES = (ChooseDungeonEvent, Interact, EnterDungeon, ExitDungeon, ReturnToTown, Explore, StartTraining)

# Overlay operations can validate and persist without advancing combat time.
# Pickup, drops, world transitions, potions and offensive actions remain tick-bound.
MANAGEMENT_COMMAND_TYPES = (*SAFETY_COMMAND_TYPES, *STASH_COMMAND_TYPES,
    *ECONOMY_COMMAND_TYPES, *CRAFT_COMMAND_TYPES, *BUILD_COMMAND_TYPES, *GEM_COMMAND_TYPES,
    *ATTRIBUTE_COMMAND_TYPES, *PRESET_COMMAND_TYPES, *PARAGON_COMMAND_TYPES,
    *TALENT_COMMAND_TYPES, EquipItem, UnequipItem, Stop)
Command = GemCommand | AllocateTalent | ResetTalents | SetItemProtected | ExecuteItemBatch | DepositItem | WithdrawItem | ChooseDungeonEvent | FocusMinions | RegroupMinions | AllocateParagon | ResetParagon | SaveBuildPreset | RenameBuildPreset | OverwriteBuildPreset | ApplyBuildPreset | DeleteBuildPreset | AllocateAttribute | ResetAttributes | UseConsumable | EnhanceItem | BuyItem | SellItem | BuildCommand | MoveTo | Move | Evade | Stop | Attack | CastSkill | ItemCommand | SalvageItem | RerollAffix | ApplyLegendaryPower | StartTraining | Interact | EnterDungeon | ExitDungeon | ReturnToTown | Explore


def checked_command(command: Command) -> Command:
    """Validate transport shapes; eligibility/range/cost still belong to simulation."""
    def number(value):
        if not isinstance(value, Real) or isinstance(value, bool):
            raise TypeError('Coordinates/directions must be real numbers')
        try:
            return float(value)
        except (OverflowError, ValueError) as error:
            raise ValueError('Coordinate outside supported numeric range') from error

    def pair(value):
        if value is None:
            return None
        if not isinstance(value, (tuple, list)) or len(value) != 2:
            raise TypeError('Position/direction must contain two numbers')
        return tuple(number(component) for component in value)

    def text(value, name):
        if not isinstance(value, str):
            raise TypeError(f'{name} must be a string')

    if isinstance(command, SetItemProtected):
        text(command.item_id, 'Item ID')
        text(command.character_id, 'Character ID')
        if type(command.protected) is not bool:
            raise TypeError('protected must be a bool')
    elif isinstance(command, ExecuteItemBatch):
        from scriptfall.game.item_safety import validate_preview
        validate_preview(command.preview)
    elif isinstance(command, FocusMinions):
        if type(command.target_id) is not int:
            raise TypeError('Target ID must be an integer')
    elif isinstance(command, (Move, Evade, MoveTo)):
        if isinstance(command, (Move, Evade)):
            command = replace(command, dx=number(command.dx), dy=number(command.dy))
        else:
            command = replace(command, x=number(command.x), y=number(command.y))
    elif isinstance(command, (Attack, CastSkill)):
        target = command.target_id
        if target is not None and (type(target) is not int):
            raise TypeError('Target ID must be an integer')
        if isinstance(command, Attack) and type(command.pursue) is not bool:
            raise TypeError('pursue must be a bool')
        if isinstance(command, CastSkill):
            text(command.skill_id, 'Skill ID')
            if type(command.target_self) is not bool:
                raise TypeError('target_self must be a bool')
            command = replace(command, position=pair(command.position), direction=pair(command.direction))
    elif isinstance(command, STASH_COMMAND_TYPES):
        text(command.item_id, 'Item ID')
        text(command.character_id, 'Character ID')
    elif isinstance(command, PRESET_COMMAND_TYPES):
        if not isinstance(command, SaveBuildPreset):
            text(command.preset_id, "Preset ID")
        if isinstance(command, (SaveBuildPreset, RenameBuildPreset)):
            text(command.name, "Preset name")
        if isinstance(command, (SaveBuildPreset, OverwriteBuildPreset)) and type(command.capture_equipment) is not bool:
            raise TypeError('capture_equipment must be a bool')
        if isinstance(command, ApplyBuildPreset):
            from scriptfall.game.presets import apply_mode
            apply_mode(command.mode)
    elif isinstance(command, AllocateParagon):
        text(command.node, 'Paragon node')
        if type(command.quantity) is not int or command.quantity <= 0:
            raise ValueError('Paragon quantity must be a positive integer')
    elif isinstance(command, AllocateAttribute):
        text(command.attribute, "Attribute ID")
        if type(command.quantity) is not int or command.quantity <= 0:
            raise ValueError("Attribute quantity must be a positive integer")
    elif isinstance(command, UseConsumable):
        text(command.consumable_id, "Consumable ID")
    elif isinstance(command, ECONOMY_COMMAND_TYPES):
        text(command.offer_id if isinstance(command, BuyItem) else command.item_id, 'Transaction ID')
        if type(command.sequence) is not int or command.sequence < 0:
            raise TypeError('Transaction sequence must be a nonnegative integer')
    elif isinstance(command, GEM_COMMAND_TYPES):
        if isinstance(command, SetGemAutocast):
            if type(command.enabled) is not bool:
                raise TypeError('Gem autocast setting must be a bool')
        else:
            if not isinstance(command, BindGem) or command.gem_id is not None:
                text(command.gem_id, 'Gem ID')
            if isinstance(command, SelectGemShape):
                text(command.variant, 'Gem shape')
            if isinstance(command, PlaceGem) and any(type(n) is not int for n in (command.x, command.y, command.rotation)):
                raise TypeError('Gem cell and rotation must be integers')
            if isinstance(command, BindGem) and type(command.slot) is not int:
                raise TypeError('Gem quick binding must be an integer')
    elif isinstance(command, BUILD_COMMAND_TYPES):
        if isinstance(command, (LearnSkill, UpgradeSkill, EquipSkill)):
            text(command.skill_id, 'Skill ID')
        if isinstance(command, (EquipSkill, UnequipSkill)) and type(command.slot) is not int:
            raise TypeError('Skill slot must be an integer')
    elif isinstance(command, AllocateTalent):
        text(command.node_id, "Talent node ID")
    elif isinstance(command, CRAFT_COMMAND_TYPES):
        text(command.item_id, 'Item ID')
        if isinstance(command, RerollAffix):
            if any(type(v) is not int for v in (command.affix_index, command.choice, command.sequence)):
                raise TypeError('Affix index, choice and sequence must be integers')
        if isinstance(command, ApplyLegendaryPower):
            text(command.power_id, 'Power ID')
    elif isinstance(command, ITEM_COMMAND_TYPES):
        if isinstance(command, (PickupItem, DropItem, EquipItem)):
            text(command.item_id, 'Item ID')
        if isinstance(command, (EquipItem, UnequipItem)) and command.slot is not None:
            text(command.slot, 'Equipment slot')
    elif isinstance(command, ChooseDungeonEvent):
        text(command.entity_id, "Object ID")
        text(command.choice, "Event choice")
    elif isinstance(command, Interact):
        text(command.entity_id, 'Object ID')
    elif isinstance(command, EnterDungeon):
        text(command.theme, 'Dungeon theme')
    return command

_script_batches: ContextVar[tuple[list, ...]] = ContextVar('scriptfall_commands', default=())


@contextmanager
def command_batch():
    """Commit script intentions only after successful bounded execution."""
    batch = []
    ancestors = _script_batches.get()
    batches = (*ancestors, batch)
    token = _script_batches.set(batches)
    try:
        yield
    finally:
        _script_batches.reset(token)
    if not batch:
        return

    # A child can commit only if its destinations can hold both the already
    # queued work and all work staged by enclosing callbacks.
    counts = Counter(queue for queue, _ in batch)
    for parent in ancestors:
        for queue, _ in parent:
            if queue in counts:
                counts[queue] += 1
    if any(len(queue.pending()) + count > queue.capacity for queue, count in counts.items()):
        raise OverflowError('Command queue is full')
    if ancestors:
        staged_size = sum(len(parent) for parent in ancestors)
        if any(staged_size + index >= queue.capacity for index, (queue, _) in enumerate(batch)):
            raise OverflowError('Script command batch is full')
        ancestors[-1].extend(batch)
    else:
        for queue, command in batch:
            queue.submit(command)


class CommandQueue:
    def __init__(self, capacity: int = 128) -> None:
        self._pending: deque[Command] = deque()
        self.capacity = capacity

    def submit(self, command: Command) -> None:
        if not isinstance(command, (*SAFETY_COMMAND_TYPES, *STASH_COMMAND_TYPES, *MINION_COMMAND_TYPES, MoveTo, Move, Evade, Stop, Attack, CastSkill, UseConsumable, *ECONOMY_COMMAND_TYPES, *ITEM_COMMAND_TYPES, *CRAFT_COMMAND_TYPES, *WORLD_COMMAND_TYPES, *BUILD_COMMAND_TYPES, *GEM_COMMAND_TYPES, *ATTRIBUTE_COMMAND_TYPES, *PRESET_COMMAND_TYPES, *PARAGON_COMMAND_TYPES, *TALENT_COMMAND_TYPES)):
            raise TypeError('Unknown command')
        command = checked_command(command)
        batches = _script_batches.get()
        if batches:
            batch = batches[-1]
            if len(batch) >= self.capacity:
                raise OverflowError('Script command batch is full')
            batch.append((self, command))
            return
        if len(self._pending) >= self.capacity:
            raise OverflowError('Command queue is full')
        self._pending.append(command)

    def pending(self) -> tuple[Command, ...]:
        """Detached intentions for host debugging, with no queue mutation."""
        return tuple(self._pending)

    def pop(self) -> Command:
        """Remove the oldest intention immediately before simulation execution."""
        return self._pending.popleft()

    def drain(self) -> tuple[Command, ...]:
        result = tuple(self._pending)
        self._pending.clear()
        return result
