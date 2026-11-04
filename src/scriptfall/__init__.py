"""Stable public scripting facades, bound to the active game by its host."""
from typing import TYPE_CHECKING
from weakref import ref
from scriptfall.version import __version__ as __version__
from scriptfall.scripting.api import PlayerAPI, WorldAPI, EventsAPI
from scriptfall.scripting.observations import observed_read

if TYPE_CHECKING:
    from scriptfall.game.simulation import Simulation
from scriptfall.game.models import Snapshot
from scriptfall.game.items.slots import EquipmentSlot as EquipmentSlot
from scriptfall.game.dungeon.world import ObjectView as ObjectView
from scriptfall.game.dungeon.objectives import ObjectiveView as ObjectiveView
from scriptfall.game.commands import Command


def _unbound_read() -> Snapshot:
    raise RuntimeError('No active Scriptfall game')


def _unbound_submit(command: Command) -> None:
    raise RuntimeError('No active Scriptfall game')


player = PlayerAPI(_unbound_read, _unbound_submit)
world = WorldAPI(_unbound_read, _unbound_submit)
events = EventsAPI(_unbound_read)
api_version = '1.0'
_bound_simulation = None


def bind(simulation: "Simulation") -> None:
    """Host-only wiring; never returned through the gameplay API."""
    global _bound_simulation
    previous = _bound_simulation() if _bound_simulation else None
    if previous is not None and previous is not simulation:
        previous.evade.clear_window()
    _bound_simulation = ref(simulation)
    read = observed_read(simulation.snapshot)
    player._read = read
    player._submit = simulation.commands.submit
    world._read = read
    world._submit = simulation.commands.submit
    events._read = read
