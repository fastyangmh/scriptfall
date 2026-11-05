"""Explicit state shared by desktop input, simulation scheduling and rendering."""
from __future__ import annotations

from argparse import Namespace
from collections.abc import Callable
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame
    from scriptfall.application import Application
    from scriptfall.game.simulation import Simulation
    from scriptfall.persistence.mappers import Preferences
    from scriptfall.scripting.runtime import ScriptRuntime
    from scriptfall.ui.bindings import GameKeys
    from scriptfall.ui.builds import BuildPanel
    from scriptfall.ui.character_workspace import CharacterWorkspace
    from scriptfall.ui.dungeon_events import DungeonEventPanel
    from scriptfall.ui.exit_guard import ExitGuard
    from scriptfall.ui.game_screen import GameScreen
    from scriptfall.ui.input import ManualCombat
    from scriptfall.ui.items import ItemPanel
    from scriptfall.ui.presentation import Presentation
    from scriptfall.ui.programming import ProgrammingUI
    from scriptfall.ui.programming_window import ProgrammingWindow
    from scriptfall.ui.release import Menu
    from scriptfall.ui.services import TownServicePanel
    from scriptfall.ui.settings import SettingsPanel
    from scriptfall.ui.world_info import WorldInfoPanel


@dataclass
class GameSession:
    args: Namespace
    application: Application | None
    simulation: Simulation
    preferences: Preferences
    automation: bool
    show_log: bool
    runtime: ScriptRuntime | None = None
    running: bool = True
    return_to_title: bool = False


@dataclass
class HostView:
    window: pygame.Surface
    surface: pygame.Surface
    font: pygame.font.Font
    clock: pygame.time.Clock
    programming: ProgrammingUI
    programming_window: ProgrammingWindow
    code_font: pygame.font.Font
    detached_font: pygame.font.Font
    presentation: Presentation
    settings: SettingsPanel
    panel: ItemPanel
    forge: TownServicePanel
    builds: BuildPanel
    workspace: CharacterWorkspace
    game_screen: GameScreen
    event_panel: DungeonEventPanel
    info: WorldInfoPanel


@dataclass
class InputState:
    pause: Menu | None
    exit_guard: ExitGuard
    previous_pause: Menu | None
    menu_settings: bool
    pause_home: Menu
    was_moving: bool
    game_keys: GameKeys
    combat: ManualCombat
    selected_tier: int
    selected_challenge: int
    selected_theme: str
    last_owner: tuple | None
    aim_slot: int | None
    invalidation_shown: bool
    invalid_menu: Menu


@dataclass
class FrameState:
    accumulator: float
    frames: int
    last_feedback: str | None


@dataclass(frozen=True)
class HostFactories:
    """Construction dependencies supplied by the launch root for session restarts."""
    simulation: Callable[..., Simulation]
    runtime: Callable[..., ScriptRuntime]
    presentation: Callable[..., Presentation]
    items: Callable[..., ItemPanel]
    forge: Callable[..., TownServicePanel]
    window_size: Callable[[int], tuple[int, int]]


@dataclass
class HostContext:
    session: GameSession
    view: HostView
    input: InputState
    frame: FrameState
    factories: HostFactories


_ACTIVE_HOST: ContextVar[HostContext | None] = ContextVar('scriptfall_desktop_host', default=None)


def active_host() -> HostContext | None:
    """Return the bound desktop, or None before assembly and after release."""
    return _ACTIVE_HOST.get()


def current_host() -> HostContext:
    """Return the active desktop for trusted host diagnostics and native drivers."""
    host = active_host()
    if host is None:
        raise RuntimeError('No active desktop host')
    return host


@contextmanager
def host_scope(host: HostContext):
    """Retain no host after shutdown; nested hosts restore their caller's scope."""
    token = _ACTIVE_HOST.set(host)
    try:
        yield host
    finally:
        _ACTIVE_HOST.reset(token)
