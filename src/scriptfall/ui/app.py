"""Desktop composition root: launch selection, host assembly and crash recovery."""
import sys
import pygame
import scriptfall
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.input import ManualCombat
from scriptfall.ui.bindings import KEYMAP, GameKeys
from scriptfall.ui.items import ItemPanel
from scriptfall.ui.services import TownServicePanel
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.dungeon_events import DungeonEventPanel
from scriptfall.application import Application
from scriptfall.persistence import PersistenceError
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.ui.programming_window import ProgrammingWindow
from scriptfall.ui.presentation import Presentation
from scriptfall.ui.display import game_window_size
from scriptfall.ui.character_workspace import CharacterWorkspace
from scriptfall.ui.game_screen import GameScreen
from scriptfall.ui.settings import SettingsPanel
from scriptfall.persistence.mappers import Preferences
from scriptfall.paths import UserPaths
from scriptfall.diagnostics import configure_logging, log_crash, diagnostics
from scriptfall.ui.release import title, recovery, Menu
from scriptfall.ui.exit_guard import ExitGuard
from scriptfall.ui.world_info import WorldInfoPanel
from scriptfall.ui.launch_options import bootstrap_parser, launch_parser, user_data_override, legacy_source_root, starts_directly
from scriptfall.ui.host_state import GameSession, HostView, InputState, FrameState, HostFactories, HostContext
from scriptfall.ui.lifecycle import HostLifecycle
from scriptfall.ui.host_input import route_event
from scriptfall.ui.host_frames import prepare_frame, advance_frame, render_frame, draw as draw
from scriptfall.ui.host_frames import (draw_keyboard_aim as draw_keyboard_aim,
    potion_hud as potion_hud, POTION_HUD_Y as POTION_HUD_Y)
from scriptfall.ui.host_input import (submit_player_command as submit_player_command,
    overlay_paused as overlay_paused, input_owner as input_owner,
    owns_decision as owns_decision, coding_event as coding_event)


def _create_host(session, lifecycle):
    pygame.display.init()
    pygame.font.init()
    if not session.args.no_audio:
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
        except pygame.error as error:
            session.simulation.logs.append(f'[Audio] Disabled: {error}')
    flags = pygame.FULLSCREEN if session.args.fullscreen else pygame.RESIZABLE
    initial_size = (0, 0) if session.args.fullscreen else game_window_size(session.preferences.ui_scale)
    window = pygame.display.set_mode(initial_size, flags)
    pygame.display.set_caption(f'Scriptfall {scriptfall.__version__}: Code Your Destiny')
    surface = pygame.Surface((480, 270))
    from scriptfall.ui.fonts import ui_font, programming_font
    font = ui_font(12)
    clock = pygame.time.Clock()
    scriptfall.bind(session.simulation)
    session.runtime = ScriptRuntime(session.args.script, session.simulation.logs.append, auto_start=session.automation)
    programming = ProgrammingUI(session.args.script,
        editor_visible=session.args.editor or bool(session.application and session.application.preferences.editor_visible),
        console_visible=session.args.console or bool(session.application and session.application.preferences.console_visible))
    if session.application and (programming.editor_visible != session.application.preferences.editor_visible
                        or programming.console_visible != session.application.preferences.console_visible):
        session.application.set_preferences(editor_visible=programming.editor_visible,
                                    console_visible=programming.console_visible)
    programming_window = ProgrammingWindow(programming, session.preferences)
    lifecycle.programming_window = programming_window
    if programming_window.fallback:
        session.simulation.logs.append('[Programming] Native window unavailable; using embedded editor.')
        programming.focused = programming.editor_visible
    elif programming.expanded:
        programming_window.open(session.simulation, session.application)
    code_font = programming_font(12)
    detached_font = programming_font(14)
    presentation = Presentation(session.preferences, audio=not session.args.no_audio)
    settings = SettingsPanel()
    pygame.key.set_repeat(400, 35)
    session.running = True
    session.return_to_title = False
    pause = None
    exit_guard = ExitGuard(programming.editor)
    previous_pause = None
    menu_settings = False
    pause_home = Menu('Game paused (simulation and Python)',
        ('Resume', 'Programming', 'API Reference', 'Settings', 'Controls', 'Learn to Play', 'Save', 'Return to Title', 'Quit'))
    accumulator, frames = 0.0, 0
    was_moving = False
    game_keys = GameKeys()
    combat = ManualCombat()
    panel = ItemPanel(open=session.args.inventory)
    selected_tier = 1
    selected_challenge = 0
    forge = TownServicePanel()
    builds = BuildPanel()
    builds.workspace_mode = True
    workspace = CharacterWorkspace()
    game_screen = GameScreen()
    event_panel = DungeonEventPanel()
    info = WorldInfoPanel()
    selected_theme = session.args.theme
    last_owner = None
    last_feedback = None
    aim_slot = None
    invalidation_shown = False
    invalid_menu = Menu('Character no longer exists', ('Programming', 'Return to Title', 'Quit'),
        ('This character was removed from the save.',
         'Play and Python have stopped. Your script files are kept.',
         'Unsaved Python changes can still be saved before leaving.'))
    return HostContext(
        session=session,
        view=HostView(
            window=window,
            surface=surface,
            font=font,
            clock=clock,
            programming=programming,
            programming_window=programming_window,
            code_font=code_font,
            detached_font=detached_font,
            presentation=presentation,
            settings=settings,
            panel=panel,
            forge=forge,
            builds=builds,
            workspace=workspace,
            game_screen=game_screen,
            event_panel=event_panel,
            info=info,
        ),
        input=InputState(
            pause=pause,
            exit_guard=exit_guard,
            previous_pause=previous_pause,
            menu_settings=menu_settings,
            pause_home=pause_home,
            was_moving=was_moving,
            game_keys=game_keys,
            combat=combat,
            selected_tier=selected_tier,
            selected_challenge=selected_challenge,
            selected_theme=selected_theme,
            last_owner=last_owner,
            aim_slot=aim_slot,
            invalidation_shown=invalidation_shown,
            invalid_menu=invalid_menu,
        ),
        frame=FrameState(
            accumulator=accumulator,
            frames=frames,
            last_feedback=last_feedback,
        ),
        factories=HostFactories(Simulation, ScriptRuntime, Presentation, ItemPanel,
                                TownServicePanel, game_window_size),
    )


def _launch(paths, logger, force_title=False) -> bool:
    parser = launch_parser()
    args = parser.parse_args()
    if force_title:
        args.training = False
    if args.diagnostics:
        print(diagnostics(paths, database_path=args.database))
        return False
    explicit_database = args.database is not None
    args.database = args.database or paths.database
    character_id, name = None, 'Player'
    direct = starts_directly(args)
    legacy_root = legacy_source_root(args)
    if not args.training and not explicit_database and legacy_root:
        paths.import_save(legacy_root / 'saves' / 'scriptfall.db', logger.info)
    if force_title or not direct:
        selection = title(paths, args.database, logger, frames=args.frames)
        if selection is None:
            pygame.quit()
            return False
        args.new = selection['new']
        character_id, name = selection['character_id'], selection['name']
        args.class_id = selection.get('class_id')
    if args.training and args.new:
        parser.error('--training does not create persistent characters; omit --new')
    application = None
    if args.training:
        simulation = Simulation(args.class_id or 'warrior', args.seed or 0, gem_autocast=True)
        automation, show_log = bool(args.auto), bool(args.log)
    else:
        from scriptfall.persistence import MissingCharacterError
        while True:
            try:
                application = Application.open(args.database, class_id=args.class_id, new=args.new, seed=args.seed,
                                               character_id=character_id, name=name, log=logger.info)
                break
            except MissingCharacterError as error:
                logger.info('Selected character is no longer available: %s', error)
                selection = title(paths, args.database, logger, frames=args.frames,
                    notice='This character is no longer in this save. Choose another character or create a new one.')
                if selection is None:
                    pygame.quit()
                    return False
                args.new = selection['new']
                character_id, name = selection['character_id'], selection['name']
                args.class_id = selection.get('class_id')
        simulation = application.simulation
        automation, show_log = application.preferences.automation, application.preferences.show_log
        if args.auto is not None or args.log is not None:
            application.set_preferences(automation=args.auto, show_log=args.log)
            automation, show_log = application.preferences.automation, application.preferences.show_log
    preferences = application.preferences if application else Preferences()
    KEYMAP.configure(preferences.control_bindings)
    for notice in preferences.control_notices:
        simulation.logs.append('[Controls] ' + notice)
    args.fullscreen = args.fullscreen or preferences.fullscreen
    if args.fullscreen != preferences.fullscreen:
        from dataclasses import replace
        preferences = replace(preferences, fullscreen=args.fullscreen)
        if application:
            application.set_preferences(presentation=preferences, preference_fields=('fullscreen',))
    try:
        args.script = args.script or (paths.prepare_script(application.state.character_id,
            legacy=legacy_root / 'scripts' / 'player.py' if legacy_root and not args.new else None) if application else paths.root / 'scripts' / 'training.py')
    except Exception:
        if application:
            application.database.close()
        raise
    if args.scale is not None:
        from dataclasses import replace
        preferences = replace(preferences, ui_scale=args.scale)
        if application:
            application.set_preferences(presentation=preferences, preference_fields=('ui_scale',))
    session = GameSession(args, application, simulation, preferences, automation, show_log)
    with HostLifecycle(session, logger) as lifecycle:
        host = _create_host(session, lifecycle)
        lifecycle.bind(host)
        while session.running:
            transform = prepare_frame(host)
            for event in pygame.event.get():
                route_event(host, event, transform)
            overlays_paused = advance_frame(host)
            render_frame(host, overlays_paused)
            host.frame.frames += 1
            if args.frames is not None and host.frame.frames >= args.frames:
                session.running = False
    return session.return_to_title


def main() -> None:
    # Resolve the optional data override before logging or opening a database.
    options, _ = bootstrap_parser().parse_known_args()
    paths = UserPaths.resolve(user_data_override(options, frozen=getattr(sys, 'frozen', False)))
    logger = configure_logging(paths)
    force_title = False
    while True:
        try:
            if not _launch(paths, logger, force_title):
                break
            force_title = True
        except PersistenceError as error:
            logger.error('Save load failed: %s', error)
            if not recovery(paths, frames=options.frames):
                break
        except Exception as error:
            log_crash(logger, error)
            if not recovery(paths, 'Scriptfall encountered an application error.', frames=options.frames):
                break
        finally:
            pygame.quit()
