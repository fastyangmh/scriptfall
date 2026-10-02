"""Stable public scripting facades, bound to the active game by its host."""
from typing import TYPE_CHECKING
from scriptfall.version import __version__
from scriptfall.scripting.api import PlayerAPI, WorldAPI, EventsAPI
from scriptfall.scripting.observations import observed_read

if TYPE_CHECKING:
    from scriptfall.game.simulation import Simulation
from scriptfall.game.models import Snapshot
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.dungeon.world import ObjectView
from scriptfall.game.dungeon.objectives import ObjectiveView
from scriptfall.game.commands import Command


def _unbound_read() -> Snapshot:
    raise RuntimeError('No active Scriptfall game')


def _unbound_submit(command: Command) -> None:
    raise RuntimeError('No active Scriptfall game')


player = PlayerAPI(_unbound_read, _unbound_submit)
world = WorldAPI(_unbound_read, _unbound_submit)
events = EventsAPI(_unbound_read)
api_version = '1.0'


def bind(simulation: "Simulation") -> None:
    """Host-only wiring; never returned through the gameplay API."""
    read = observed_read(simulation.snapshot)
    player._read = read
    player._submit = simulation.commands.submit
    world._read = read
    world._submit = simulation.commands.submit
    events._read = read
