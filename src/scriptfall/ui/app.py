"""pygame host: fixed simulation accumulator, input, scripts and rendering."""
import argparse
from pathlib import Path
import sys
import pygame
import scriptfall
from scriptfall.game.commands import Attack, Stop
from scriptfall.game.simulation import STEP, Simulation
from scriptfall.game.models import Snapshot
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.input import click, movement, pickup_nearest, interact_nearest, gameplay_action, nearby_object, interaction_prompt, ManualCombat
from scriptfall.ui.bindings import KEYMAP, GameKeys, controls_lines
from scriptfall.ui.items import ItemPanel
from scriptfall.ui.services import TownServicePanel
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.dungeon_events import draw_event_choices, event_click, DungeonEventPanel
from scriptfall.ui.world import VIEWPORT, draw_minimap, draw_world
from scriptfall.game.classes import CLASSES
from scriptfall.application import Application
from scriptfall.persistence import PersistenceError
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.ui.programming_window import ProgrammingWindow
from scriptfall.ui.presentation import Presentation
from scriptfall.ui.display import DisplayTransform, game_window_size
from scriptfall.ui.character_workspace import CharacterWorkspace
from scriptfall.ui.game_screen import GameScreen
from scriptfall.ui.settings import SettingsPanel
from scriptfall.persistence.mappers import Preferences
from scriptfall.game.difficulty import DUNGEON_TIERS
from scriptfall.game.dungeon.themes import DEFAULT_THEME, DUNGEON_THEMES
from scriptfall.paths import UserPaths
from scriptfall.diagnostics import configure_logging, log_crash, diagnostics
from scriptfall.ui.release import title, recovery, Menu, learn_lines
from scriptfall.ui.exit_guard import ExitGuard
from scriptfall.ui.hud import controls as hud_controls, slot_status, summary
from scriptfall.ui.world_info import WorldInfoPanel
from scriptfall.ui.navigation import hit, paint_controls, wrapped_lines


POTION_HUD_Y = (184, 197)

def submit_player_command(simulation, presentation, command):
    if command is None:
        return
    simulation.commands.submit(command)
    if isinstance(command, Attack) or getattr(command, 'target_id', None) is not None:
        presentation.select_target(simulation.snapshot(), command.target_id)

def overlay_paused(panel, forge, builds, settings, pause, menu_settings, info=None):
    return bool(panel.open or forge.open or builds.open or settings.open or pause is not None or menu_settings or (info and info.open))


def input_owner(panel, forge, builds, settings, pause, programming, shell, event_panel=None, info=None, workspace=None):
    """Identity of the current input boundary, including nested decisions."""
    owners = [shell.focused_id, id(pause) if pause else None,
              programming.captures_keyboard, settings.open, panel.open,
              builds.open, forge.open, bool(event_panel and event_panel.open), bool(info and info.open)]
    if workspace and workspace.active(panel, builds):
        owners.append(workspace.page(panel, builds))
    for controller in (panel, builds, forge, settings,
                       getattr(settings, 'controls', None),
                       getattr(forge, 'forge', None), getattr(forge, 'enhancement', None),
                       getattr(forge, 'bulk', None), getattr(getattr(forge, 'forge', None), 'bulk', None)):
        for name in ('confirmation', 'pending', 'capture', 'capturing', 'naming', 'mode',
                     'pending_skill', 'pending_attribute', 'pending_paragon', 'pending_talent',
                     'pending_preset', 'name_action', 'controls_open'):
            value = getattr(controller, name, None)
            owners.append(id(value) if value else None)
    return tuple(owners)


def owns_decision(controller):
    """Nested transactions own shortcuts until explicitly confirmed or cancelled."""
    if controller is None:
        return False
    if any(getattr(controller, name, None) for name in (
            'confirmation', 'pending_skill', 'pending_attribute', 'pending_paragon',
            'pending_talent', 'pending_preset', 'name_action')):
        return True
    return any(owns_decision(getattr(controller, name, None)) for name in ('forge', 'bulk', 'enhancement'))


def coding_event(event, transform, programming):
    """Embedded coding takes logical coordinates; detached events are already native."""
    if not programming.detached and event.type == pygame.MOUSEWHEEL and not hasattr(event, 'pos'):
        event = pygame.event.Event(event.type, {**event.dict, 'pos': pygame.mouse.get_pos()})
    if not programming.detached and hasattr(event, 'pos'):
        point = transform.point(event.pos)
        return pygame.event.Event(event.type, {**event.dict, 'pos': point or (-1, -1)})
    return event


def draw_keyboard_aim(surface, state, presentation, combat, slot, font):
    """Preview the exact keyboard ground point for a labelled equipped slot."""
    if combat.selected_id is not None:
        return
    ground = [skill for skill in state.skills if skill.category == 'active'
              and skill.definition.targeting == 'position']
    skill = next((skill for skill in ground if skill.slot == slot), next(iter(ground), None))
    if skill is None:
        return
    aim = combat.aim_point(state, skill.definition.range)
    ox, oy = presentation.offset
    x, y = round(aim[0]-ox), round(aim[1]-oy)
    old = surface.get_clip()
    surface.set_clip(pygame.Rect(0, 0, *VIEWPORT))
    pygame.draw.line(surface, (160, 224, 220), (x-4, y), (x+4, y))
    pygame.draw.line(surface, (160, 224, 220), (x, y-4), (x, y+4))
    surface.blit(font.render(KEYMAP.label(f'skill_slot_{skill.slot+1}') + ' aim', False, (160, 224, 220)),
                 (max(0, min(315, x+6)), max(0, min(197, y))))
    surface.set_clip(old)


def potion_hud(view):
    """Snapshot eligibility; the submitted command still revalidates."""
    reason = {'consumable not owned': 'Empty', 'player is dead': 'Dead',
              'health is full': 'Full'}.get(view.rejection_reason, view.rejection_reason)
    status = 'Ready' if view.ready else 'Unavailable: ' + reason
    if view.remaining_cooldown > 1e-9:
        status = f'Cooling {view.remaining_cooldown:.1f}s'
        if view.rejection_reason != 'consumable on cooldown':
            status = f'CD {view.remaining_cooldown:.1f}s / {reason}'
    return f'{KEYMAP.label("use_health_potion")} Potion x{view.quantity}', status


def draw(surface: pygame.Surface, simulation: Simulation, font: pygame.font.Font,
         automation: bool, show_log: bool, panel: ItemPanel | None = None, selected_tier: int = 1,
         selected_theme: str = DEFAULT_THEME, presentation=None, selected_challenge: int = 0,
         *, state: Snapshot | None = None) -> None:
    state = simulation.snapshot() if state is None else state
    surface.fill((15, 14, 23))
    draw_world(surface, state, font, presentation)

    def text(message: str, x: int, y: int, color: tuple[int, int, int] = (210, 207, 194)) -> None:
        surface.blit(font.render(message, False, color), (x, y))

    from scriptfall.game.dungeon.mutators import select, views, challenge_value, reward_percent
    if state.map_kind == 'town' and selected_challenge:
        rolled = select(simulation.seed + simulation.world.run, 7, selected_challenge)
        pygame.draw.rect(surface, (23, 26, 36), (4, 4, 354, 202))
        text(f'Trial rules / Challenge {challenge_value(rolled)}', 8, 8)
        text(f'Completion combat XP x{reward_percent(rolled)/100:.2f}', 8, 22)
        y = 38
        for rule in views(rolled):
            text(f'{rule.name} [{rule.challenge}]', 8, y, (230, 207, 161))
            # Measured wrapping keeps all major magnitudes visible before entry.
            line = ''
            y += 12
            for word in rule.description.split():
                candidate = (line + ' ' + word).strip()
                if font.size(candidate)[0] > 342:
                    text(line, 8, y); y += 12; line = word
                else:
                    line = candidate
            text(line, 8, y); y += 16
        if not rolled:
            text('No mutators on this Trial roll.', 8, y)
    elif state.mutators:
        text(summary(f'Challenge {state.mutator_challenge} / XP x{state.mutator_reward_percent/100:.2f} / {KEYMAP.label("world_info")} details', font, 344), 8, 134, (230, 207, 161))

    text('SCRIPTFALL', 370, 8, (230, 207, 161))
    draw_minimap(surface, state, presentation)
    text((f'Trial {selected_challenge} / {KEYMAP.label("interact")} use' if selected_challenge else f'Tier {selected_tier} / {KEYMAP.label("interact")} use') if state.map_kind == 'town' else (f'Trial {state.current_challenge}' if state.current_challenge else 'Training' if state.map_kind == 'training' else f'Tier {state.dungeon_tier}') + f' / Lv {state.progression.level}', 370, 168)
    progression = state.progression
    if state.map_kind == 'town':
        text((f'Trial {selected_challenge}' if selected_challenge else f'Tier {selected_tier}') + f' / Lv {progression.level}' + (f' / P{state.paragon.level}' + (' MAX' if state.paragon.capped else '') if not progression.xp_required else ''), 370, 184)
        text(KEYMAP.label('theme') + ': ' + DUNGEON_THEMES[selected_theme].name[:17], 370, 200)
    else:
        potion = state.consumables[0]
        hint, status = potion_hud(potion)
        text(hint, 370, POTION_HUD_Y[0], (231, 202, 145))
        text(status, 370, POTION_HUD_Y[1], (151, 217, 198) if potion.ready else (231, 202, 145))
    pygame.draw.rect(surface, (23, 26, 36), (0, 210, 480, 60))
    text(f'{state.class_name}  {state.player.hp:.0f}/{state.player.max_hp:.0f} HP', 8, 214)
    text(f'{state.resource_name} {state.resource:.0f}/{state.max_resource:.0f}' + (f' CP {state.combo_points}/{state.max_combo_points}' if state.max_combo_points else f' Flow {state.flow}/{state.max_flow}' if state.max_flow else ''), 246, 214, (151, 196, 227))
    pygame.draw.rect(surface, (70, 34, 43), (8, 225, 226, 4))
    pygame.draw.rect(surface, (184, 85, 93), (8, 225, round(226 * state.player.hp / state.player.max_hp), 4))
    pygame.draw.rect(surface, (33, 51, 72), (246, 225, 226, 4))
    pygame.draw.rect(surface, (86, 158, 196), (246, 225, round(226 * state.resource / max(1, state.max_resource)), 4))
    for index in range(4):
        skill = next((s for s in state.skills if s.slot == index), None)
        x, y = 8 + index * 118, 233
        if skill is None:
            pygame.draw.rect(surface, (38, 40, 51), (x, y, 112, 30))
            pygame.draw.rect(surface, (65, 65, 76), (x, y, 112, 30), 1)
            text(KEYMAP.label(f'skill_slot_{index+1}') + ' Empty', x+4, y+3)
            text('Equip in Skills', x+4, y+16, (150, 154, 163))
            continue
        pygame.draw.rect(surface, (38, 40, 51), (x, y, 112, 30))
        color = (206, 209, 194) if skill.unlocked else (115, 117, 130)
        if presentation and skill.category == 'active':
            surface.blit(presentation.assets.sprite('icon_' + skill.id), (x + 2, y + 3))
        slot_number = KEYMAP.label(f'skill_slot_{(skill.slot if skill.slot is not None else index) + 1}')
        name = summary(f'{slot_number} {skill.name} R{skill.rank}', font, 88)
        text(name, x + 21, y + 3, color)
        text(summary(slot_status(skill, state), font, 88), x + 21, y + 16, color)
        if skill.remaining_cooldown > 1e-9:
            height = round(16 * min(1, skill.remaining_cooldown / skill.definition.cooldown))
            pygame.draw.rect(surface, (35, 36, 47), (x + 2, y + 19 - height, 16, height))
        pygame.draw.rect(surface, (108, 93, 72) if skill.unlocked else (65, 65, 76), (x, y, 112, 30), 1)
    progress = state.progression
    pygame.draw.rect(surface, (42, 43, 55), (8, 267, 464, 2))
    pygame.draw.rect(surface, (146, 134, 190), (8, 267, round(464 * progress.progress_to_next_level), 2))
    for index, effect in enumerate(state.player.effects[:4]):
        name = effect.id.removeprefix('power:').replace('_', ' ')
        x = 8 + index * 86
        pygame.draw.rect(surface, (23, 35, 37), (x, 146, 84, 14))
        text(summary(f'{effect.remaining:.0f}s {name}', font, 80), x+2, 148, (153, 217, 198))
    if state.level_notice:
        text(summary(state.level_notice, font, 338), 12, 98, (255, 220, 90))
    prompt = interaction_prompt(state)
    if prompt and not state.objective:
        text(prompt[:58], 12, 195, (200, 225, 150))
    nearby = nearby_object(state)
    if nearby and nearby.id == 'town:dummy':
        text('Immortal / no XP, loot or Gold / attack to measure', 8, 150, (200, 225, 150))
    if show_log:
        pygame.draw.rect(surface, (15, 14, 23), (8, 100, 344, 28))
        for index, message in enumerate(list(simulation.logs)[-2:]):
            text(summary(message, font, 334), 12, 102 + index * 12)
    if presentation and getattr(presentation, 'input_feedback', None):
        tick, message = presentation.input_feedback
        if state.tick - tick < 240:
            lines = wrapped_lines((message,), font, 334)
            pygame.draw.rect(surface, (23, 26, 36), (8, 100, 344, min(2, len(lines)) * 12 + 2))
            for index, line in enumerate(lines[:2]):
                text(line, 12, 102 + index * 12, (238, 214, 148))
    draw_event_choices(surface, state, font)
    if state.player.hp <= 0:
        text(KEYMAP.hint('YOU DIED - {restart} to restart'), 95, 90, (240, 100, 95))
    elif not state.enemies and state.map_kind == 'training':
        text('ROOM CLEARED - collect loot!', 90, 90, (140, 220, 140))
    if presentation and presentation.failure:
        pygame.draw.rect(surface, (23, 26, 36), (8, 96, 344, 40))
        for index, line in enumerate(presentation.failure[1]):
            text(line, 12, 102 + index * 12, (238, 214, 148))
    if panel and panel.open:
        panel.draw(surface, state, font)


def _launch(paths, logger, force_title=False) -> bool:
    parser = argparse.ArgumentParser(description='Scriptfall')
    parser.add_argument('--theme', choices=tuple(DUNGEON_THEMES), default=DEFAULT_THEME, help='Manual town entry selection; normal level locks apply')
    parser.add_argument('--class', dest='class_id', choices=tuple(CLASSES), help='New character class; existing saves retain their class')
    parser.add_argument('--seed', type=int, help='Override the saved dungeon seed (new characters default to 0)')
    parser.add_argument('--database', type=Path, help='Explicit developer SQLite save path')
    parser.add_argument('--user-data', type=Path, help='Override platform user-data directory')
    parser.add_argument('--legacy-root', type=Path, help='Safely import saves/scriptfall.db and the active legacy script from this folder')
    parser.add_argument('--play', action='store_true', help='Developer shortcut: continue without title')
    parser.add_argument('--diagnostics', action='store_true', help='Print factual local diagnostics and exit')
    parser.add_argument('--new', action='store_true', help='Create and activate a separate character, retaining previous saves')
    parser.add_argument('--script', type=Path, help='Explicit trusted developer script')
    parser.add_argument('--auto', action=argparse.BooleanOptionalAction, default=None, help='Override saved automation preference')
    parser.add_argument('--log', action=argparse.BooleanOptionalAction, default=None, help='Override saved log visibility')
    parser.add_argument('--training', action='store_true', help='Play the original combat room')
    parser.add_argument('--inventory', action='store_true', help='Start with inventory panel open')
    parser.add_argument('--frames', type=int, help='Exit after N frames (smoke testing)')
    parser.add_argument('--editor', action='store_true', help='Open the programming editor')
    parser.add_argument('--console', action='store_true', help='Open the Python console')
    parser.add_argument('--no-audio', action='store_true', help='Disable mixer initialization and sound')
    parser.add_argument('--scale', type=int, choices=(1, 2, 3), help='Window size: 1=640x360, 2=1280x720 (default), 3=1920x1080')
    parser.add_argument('--fullscreen', action='store_true', help='Desktop fullscreen with fitted aspect-preserving scaling')
    args = parser.parse_args()
    if force_title:
        args.training = False
    if args.diagnostics:
        print(diagnostics(paths, database_path=args.database))
        return False
    explicit_database = args.database is not None
    args.database = args.database or paths.database
    character_id, name = None, 'Player'
    direct = args.play or args.training or args.new or args.auto is not None or args.script is not None or args.editor or args.inventory
    legacy_root = args.legacy_root or (Path.cwd() if not args.user_data and not __import__('os').environ.get('SCRIPTFALL_USER_DATA') else None)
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
        simulation = Simulation(args.class_id or 'warrior', args.seed or 0)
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
            application.set_preferences(presentation=preferences)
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
            application.set_preferences(presentation=preferences)
    try:
        # Graphics host only: domain/headless runner never initialize SDL.
        pygame.display.init()
        pygame.font.init()
        if not args.no_audio:
            try:
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            except pygame.error as error:
                simulation.logs.append(f'[Audio] Disabled: {error}')
        flags = pygame.FULLSCREEN if args.fullscreen else pygame.RESIZABLE
        initial_size = (0, 0) if args.fullscreen else game_window_size(preferences.ui_scale)
        window = pygame.display.set_mode(initial_size, flags)
        pygame.display.set_caption(f'Scriptfall {scriptfall.__version__}: Code Your Destiny')
        surface = pygame.Surface((480, 270))
        from scriptfall.ui.fonts import ui_font, programming_font
        font = ui_font(12)
        clock = pygame.time.Clock()
        scriptfall.bind(simulation)
        runtime = ScriptRuntime(args.script, simulation.logs.append, auto_start=automation)
        programming = ProgrammingUI(args.script,
            editor_visible=args.editor or bool(application and application.preferences.editor_visible),
            console_visible=args.console or bool(application and application.preferences.console_visible))
        if application and (programming.editor_visible != application.preferences.editor_visible
                            or programming.console_visible != application.preferences.console_visible):
            application.set_preferences(editor_visible=programming.editor_visible,
                                        console_visible=programming.console_visible)
        programming_window = ProgrammingWindow(programming, preferences)
        if programming_window.fallback:
            simulation.logs.append('[Programming] Native window unavailable; using embedded editor.')
            programming.focused = programming.editor_visible
        elif programming.expanded:
            programming_window.open(simulation, application)
        code_font = programming_font(12)
        detached_font = programming_font(14)
        presentation = Presentation(preferences, audio=not args.no_audio)
        settings = SettingsPanel()
        pygame.key.set_repeat(400, 35)
        running = True
        return_to_title = False
        pause = None
        exit_guard = ExitGuard(programming.editor)
        previous_pause = None

        def finish_exit(action):
            nonlocal running, return_to_title, pause
            saved = not application or application.save()
            if saved or application.invalidated:
                runtime.stop()
                return_to_title = action == 'Return to Title'
                running = False
            else:
                pause = Menu('Could not save. Previous save retained.', ('Back',))

        def request_exit(action):
            nonlocal pause, previous_pause, was_moving
            programming.cancel_drag()
            if exit_guard.request(action):
                finish_exit(action)
            else:
                if pause is not exit_guard.menu:
                    previous_pause = pause
                pause = exit_guard.menu
                game_keys.clear()
                if was_moving:
                    simulation.commands.submit(Stop())
                was_moving = False
                if programming_window.main:
                    programming_window.main.focus()

        menu_settings = False
        pause_home = Menu('Game paused (simulation and Python)',
            ('Resume', 'Programming', 'API Reference', 'Settings', 'Controls', 'Learn to Play', 'Save', 'Return to Title', 'Quit'))
        accumulator, frames = 0.0, 0
        was_moving = False
        game_keys = GameKeys()
        combat = ManualCombat()
        panel = ItemPanel(open=args.inventory)
        selected_tier = 1
        selected_challenge = 0
        forge = TownServicePanel()
        builds = BuildPanel()
        builds.workspace_mode = True
        workspace = CharacterWorkspace()
        game_screen = GameScreen()
        event_panel = DungeonEventPanel()
        info = WorldInfoPanel()
        selected_theme = args.theme
        last_owner = None
        last_feedback = None
        aim_slot = None

        def release_manual():
            nonlocal was_moving
            active = was_moving or bool(game_keys.held)
            game_keys.clear()
            combat.update_movement(movement(False, False, False, False))
            if active and not simulation.halted:
                simulation.commands.submit(Stop())
            was_moving = False

        invalidation_shown = False
        invalid_menu = Menu('Character no longer exists', ('Programming', 'Return to Title', 'Quit'),
            ('This character was removed from the save.',
             'Play and Python have stopped. Your script files are kept.',
             'Unsaved Python changes can still be saved before leaving.'))

        def sync_invalidation():
            nonlocal invalidation_shown, pause, accumulator, menu_settings
            if not application or not application.invalidated:
                return
            runtime.stop()
            release_manual()
            simulation.commands.drain()
            programming.step_requested = False
            accumulator = 0.0
            if not invalidation_shown:
                invalidation_shown = True
                programming.cancel_drag()
                panel.open = builds.open = settings.open = event_panel.open = info.open = False
                workspace.overview = False
                forge.close()
                menu_settings = False
                if exit_guard.action is None:
                    pause = invalid_menu

        while running:
            sync_invalidation()
            forge.sync_events(simulation.world.kind, simulation.events.views())
            if forge.open:
                panel.open = builds.open = False
            accumulator += min(clock.tick(60) / 1000, 0.25)
            simulation.configure_loot(preferences)
            if application and preferences != application.preferences:
                preferences = application.preferences
                presentation.configure(preferences)
            transform = DisplayTransform(surface.get_size(), window.get_size())
            programming.sync_text_input(external_active=(builds.naming or (panel.open and panel.organization.searching) or forge.searching) and programming_window.game_focused and pause is None and not settings.open and exit_guard.action is None, suspended=(pause is not None or settings.open or forge.open or builds.open or not programming_window.game_focused) if programming_window.fallback else not programming.focused)
            for event in pygame.event.get():
                sync_invalidation()
                owner = input_owner(panel, forge, builds, settings, pause, programming, programming_window, event_panel, info, workspace)
                if last_owner is not None and owner != last_owner:
                    release_manual()
                last_owner = owner
                game_keys.observe(event)
                # Releases always reach physical bookkeeping, even when a panel
                # owns the event and no Programming command handler is entered.
                programming.release_input(event)
                if event.type == pygame.KEYUP:
                    programming_window.command_keys.discard(event.key)
                if event.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWFOCUSGAINED, pygame.WINDOWMINIMIZED):
                    release_manual()
                game_keys.release(event)
                if exit_guard.action is not None:
                    # Modal owns input across both windows. Keep focus bookkeeping
                    # but never route editor/game commands while the decision is open.
                    if event.type in (pygame.WINDOWFOCUSGAINED, pygame.WINDOWFOCUSLOST):
                        identity = getattr(event, 'window', None)
                        identity = getattr(identity, 'id', identity)
                        programming_window.focused_id = identity if event.type == pygame.WINDOWFOCUSGAINED else None
                    identity = getattr(event, 'window', None)
                    identity = getattr(identity, 'id', identity)
                    if identity is None or (programming_window.main and identity == programming_window.main.id):
                        if not game_keys.press(event, movement_enabled=False):
                            continue
                        choice = exit_guard.menu.handle(event, transform)
                        action = exit_guard.choose(choice)
                        if action:
                            finish_exit(action)
                        elif exit_guard.action is None:
                            pause = previous_pause
                        else:
                            pause = exit_guard.menu
                    continue
                # Search owns main-window text and shortcuts before Programming Window routing.
                search_target = getattr(getattr(event, 'window', None), 'id', getattr(event, 'window', None))
                main_target = programming_window.main.id if programming_window.main else None
                if programming_window.game_focused and search_target in (None, main_target) and pause is None and not settings.open and ((panel.open and panel.organization.searching) or forge.searching) and event.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT, pygame.TEXTEDITING):
                    (panel if panel.open else forge).handle(event, simulation.snapshot(), simulation.commands.submit,
                        workspace.content_transform(window.get_size()) if panel.open else transform)
                    game_keys.clear()
                    continue
                previously_game_focused = programming_window.game_focused
                main_modal_input = (search_target in (None, main_target) and programming_window.game_focused
                    and not programming.captures_keyboard and
                    (panel.open or forge.open or builds.open or settings.open or pause is not None or event_panel.open or info.open)
                    and event.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT,
                                       pygame.TEXTEDITING, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL))
                destination = 'game' if main_modal_input else programming_window.route(event, runtime, simulation, application)
                if destination == 'quit':
                    request_exit('Quit')
                    continue
                if destination != 'game':
                    if previously_game_focused and not programming_window.game_focused:
                        release_manual()
                    continue
                if application and application.invalidated:
                    # Editor routing above remains available; the dead session
                    # never reaches gameplay, management or runtime commands.
                    if (programming_window.fallback and pause is None and programming.captures_keyboard
                            and programming.handle(coding_event(event, transform, programming), runtime, simulation, application)):
                        continue
                    if not game_keys.press(event, movement_enabled=False):
                        continue
                    if event.type == pygame.QUIT:
                        request_exit('Quit')
                    elif KEYMAP.action(event) == 'programming_window':
                        if programming_window.fallback:
                            programming.activate('programming_window', runtime, simulation, application)
                        else:
                            programming_window.open(simulation, application)
                        pause = None
                    elif pause is not None:
                        action = pause.handle(event, transform)
                        if action in ('Return to Title', 'Quit'):
                            request_exit(action)
                        elif action == 'Programming':
                            if programming_window.fallback:
                                programming.editor_visible = programming.focused = True
                            else:
                                programming_window.open(simulation, application)
                            pause = None
                        elif action == 'Back':
                            pause = invalid_menu
                    elif KEYMAP.action(event) == 'back':
                        pause = invalid_menu
                    continue
                if builds.naming and event.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT, pygame.TEXTEDITING):
                    builds.handle(event, simulation.snapshot(), simulation.commands.submit, workspace.content_transform(window.get_size()))
                    game_keys.clear()
                    continue
                modal = bool(panel.open or forge.open or builds.open or settings.open or pause or programming.captures_keyboard or event_panel.open or info.open)
                if not programming.captures_keyboard and not game_keys.press(event, movement_enabled=not modal):
                    continue
                action_name = KEYMAP.action(event)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not modal:
                    if programming.expanded and not programming.detached:
                        control = hit(hud_controls(simulation.snapshot()), transform.point(event.pos))
                        if control:
                            action_name = control.action
                    else:
                        action_name = game_screen.action_at(simulation.snapshot(), event.pos, window.get_size())
                if event.type == pygame.QUIT:
                    request_exit('Quit')
                elif info.open:
                    info.handle(event, simulation.snapshot(), transform)
                elif event_panel.open:
                    event_panel.handle(event, simulation.snapshot(), simulation.commands.submit, transform)
                elif programming_window.fallback and (programming.captures_keyboard or (not modal and action_name == 'programming_window')) and programming.handle(coding_event(event, transform, programming), runtime, simulation, application):
                    panel.open = builds.open = settings.open = False
                    forge.close()
                    game_keys.clear()
                elif builds.open and owns_decision(builds):
                    builds.handle(event, simulation.snapshot(), simulation.commands.submit, workspace.content_transform(window.get_size()))
                elif forge.open and owns_decision(forge):
                    forge.handle(event, simulation.snapshot(), simulation.commands.submit, transform)
                elif action_name == 'world_info' and not modal:
                    info.open = True
                    info.page = info.scroll = 0
                    info.focus = 'details'
                    release_manual()
                elif action_name == 'programming_window' and event.type == pygame.MOUSEBUTTONDOWN:
                    if not programming_window.fallback:
                        programming_window.open(simulation, application)
                    else:
                        programming.editor_visible = programming.focused = True
                        programming.editor.refresh()
                    release_manual()
                elif not settings.open and pause is None and KEYMAP.save_shortcut(event):
                    if application:
                        application.save()
                    else:
                        simulation.logs.append('[Save] Training room is not persistent')
                elif pause is None and not settings.open and not programming.captures_keyboard and action_name in ('inventory', 'build_panel'):
                    # Major panels switch directly; services never remain underneath.
                    builds.cancel_pending()
                    target = panel if action_name == 'inventory' else builds
                    opened = not target.open
                    panel.open = builds.open = False
                    forge.close()
                    target.open = opened
                    workspace.overview = False
                    if target is builds and opened:
                        builds.select_tab(0)
                    release_manual()
                    presentation.audio.play('menu', 'ui')
                elif pause is not None:
                    action = pause.handle(event, transform)
                    if action in ('Resume', 'Back', 'Skip Tutorial'):
                        if pause is pause_home:
                            pause = None
                        else:
                            pause = pause_home
                    elif action in ('Programming', 'API Reference'):
                        if not programming_window.fallback:
                            programming_window.open(simulation, application, 'Editor' if action == 'Programming' else 'API')
                        else:
                            programming.activate('programming_window' if action == 'Programming' else 'api_reference', runtime, simulation, application)
                        pause = None
                    elif action == 'Settings':
                        settings.open = True
                        menu_settings = True
                        pause = None
                    elif action == 'Controls':
                        settings.show_controls(preferences)
                        menu_settings = True
                        pause = None
                    elif action == 'Learn to Play':
                        pause = Menu(action, ('Skip Tutorial',) if action == 'Learn to Play' else ('Back',), controls_lines() if action == 'Controls' else learn_lines())
                    elif action == 'Save' and application:
                        application.save()
                    elif action in ('Return to Title', 'Quit'):
                        request_exit(action)
                elif (action_name == 'back' and not modal and game_screen.loot.selected_id is not None
                      and not (programming.expanded and not programming.detached)):
                    game_screen.loot.selected_id = None
                elif action_name == 'back' and not settings.open and not forge.open and not builds.open and not panel.open and not programming.captures_keyboard:
                    pause = pause_home
                    release_manual()
                elif settings.open or action_name == 'settings':
                    was_open = settings.open
                    if application:
                        preferences = application.preferences
                    if not was_open and event.type == pygame.MOUSEBUTTONDOWN:
                        settings.open = True
                        updated = preferences
                    else:
                        _, updated = settings.handle(event, preferences, transform)
                    if updated != preferences:
                        old_scale = preferences.ui_scale
                        old_fullscreen = args.fullscreen
                        preferences = updated
                        KEYMAP.configure(preferences.control_bindings)
                        game_keys.clear()
                        args.fullscreen = preferences.fullscreen
                        flags = pygame.FULLSCREEN if args.fullscreen else pygame.RESIZABLE
                        presentation.configure(preferences)
                        if application:
                            application.set_preferences(presentation=preferences)
                        if args.fullscreen != old_fullscreen or (not args.fullscreen and preferences.ui_scale != old_scale):
                            window = pygame.display.set_mode((0, 0) if args.fullscreen else game_window_size(preferences.ui_scale), flags)
                            programming_window.refresh_main()
                            programming.sync_text_input(reset=True)
                    if settings.open != was_open:
                        presentation.audio.play('menu', 'ui')
                        release_manual()
                        if not settings.open and menu_settings:
                            pause = pause_home
                            menu_settings = False
                elif workspace.active(panel, builds) and workspace.handle(event, simulation.snapshot(), simulation.commands.submit, panel, builds, window.get_size()):
                    pass
                elif (forge.open or not programming.captures_keyboard) and forge.handle(event, simulation.snapshot(), simulation.commands.submit, transform):
                    pass
                elif panel.open:
                    panel.handle(event, simulation.snapshot(), simulation.commands.submit, transform)
                elif not (programming.expanded and not programming.detached) and game_screen.handle(
                        event, simulation.snapshot(), window.get_size(), presentation,
                        lambda command: submit_player_command(simulation, presentation, command)):
                    pass
                # Detached pointer/text input is handled exclusively by its
                # window router; main-window pixels are not editor chrome.
                elif (not programming.detached or event.type in (pygame.KEYDOWN, pygame.KEYUP)) and programming.handle(coding_event(event, transform, programming), runtime, simulation, application):
                    automation = runtime.state.value == 'Running'
                    if programming.detached and application and event.type == pygame.KEYDOWN and event.key in (KEYMAP.key('run_script'), KEYMAP.key('pause_script'), KEYMAP.key('stop_script')):
                        application.set_preferences(automation=automation)
                elif event.type == pygame.KEYDOWN or (event.type == pygame.MOUSEBUTTONDOWN and action_name not in (None, 'pointer_primary')):
                    if (event.type == pygame.MOUSEBUTTONDOWN and event.button != 1
                            and action_name in ('basic_attack', 'evade', 'focus_minions', 'regroup_minions')):
                        world_transform = transform if programming.expanded and not programming.detached else game_screen.world_transform(window.get_size())
                        point = world_transform.point(event.pos)
                        if point is None or not (0 <= point[0] < VIEWPORT[0] and 0 <= point[1] < VIEWPORT[1]):
                            continue
                    if action_name == 'loot_labels':
                        presentation.show_loot = not presentation.show_loot
                    elif action_name == 'trials' and simulation.world.kind == 'town':
                        available = scriptfall.world.available_challenges()
                        selected_challenge = 0 if selected_challenge else (available[-1] if available else 0)
                        simulation.logs.append(f'[Trials] Selected {selected_challenge}' if available else '[Trials] Requires level 20 and completed Tier 7')
                    elif action_name == 'theme' and simulation.world.kind == 'town':
                        themes = simulation.snapshot().available_themes
                        if len(themes) == 1:
                            simulation.logs.append('[Dungeon] Infernal Crypt unlocks at level 10')
                        selected_theme = themes[(themes.index(selected_theme) + 1) % len(themes)] if selected_theme in themes else themes[0]
                        simulation.logs.append('[Input] Dungeon theme: ' + DUNGEON_THEMES[selected_theme].name)
                    elif action_name == 'interact':
                        if event_panel.open_nearby(simulation.snapshot()):
                            release_manual()
                            continue
                        command = interact_nearest(simulation.snapshot(), selected_tier, selected_theme, selected_challenge)
                        if command:
                            simulation.commands.submit(command)
                        else:
                            simulation.logs.append('[Input] No nearby object. Approach with the arrow keys.')
                    elif action_name in ('target_next', 'target_previous'):
                        enemy = combat.cycle(simulation.snapshot(), reverse=action_name == 'target_previous' or bool(getattr(event, 'mod', 0) & pygame.KMOD_SHIFT))
                        presentation.select_target(simulation.snapshot(), enemy.id if enemy else None)
                        if enemy is None:
                            simulation.logs.append('[Input] No visible target.')
                    elif action_name == 'clear_target':
                        combat.selected_id = None
                        simulation.logs.append('[Input] Target cleared. Ground skills aim along movement / last facing.')
                    elif action_name in ('aim_nearer', 'aim_farther'):
                        combat.adjust_aim(-1 if action_name == 'aim_nearer' else 1)
                        combat.selected_id = None
                        simulation.logs.append(f'[Input] Facing ground aim: {combat.aim_distance:g} units, limited by skill range. Target cleared.')
                    elif action_name in ('focus_minions', 'regroup_minions'):
                        submit_player_command(simulation, presentation, combat.order(simulation.snapshot(), action_name))
                    elif action_name == 'evade':
                        combat.update_movement(game_keys.movement())
                        submit_player_command(simulation, presentation, combat.evade())
                    elif action_name == 'use_health_potion':
                        simulation.commands.submit(gameplay_action('use_health_potion'))
                    elif action_name == 'pickup':
                        command = pickup_nearest(simulation.snapshot())
                        if command:
                            simulation.commands.submit(command)
                        else:
                            simulation.logs.append('[Input] No eligible nearby loot: check range, filters and capacity.')
                    elif action_name == 'toggle_log':
                        show_log = not show_log
                        if application:
                            application.set_preferences(show_log=show_log)
                    elif action_name == 'restart':
                        if simulation.player.hp > 0:
                            if simulation.world.kind == 'dungeon':
                                release_manual()
                                if runtime.state.value == 'Running':
                                    runtime.pause()
                                    simulation.logs.append(KEYMAP.hint('[Input] Python paused for town return; {pause_script} to resume.'))
                                simulation.commands.submit(gameplay_action('return_to_town'))
                            else:
                                simulation.logs.append('[Input] Return to Town is available in a dungeon; restart is available after death.')
                            continue
                        if application:
                            try:
                                application.restart()
                            except PersistenceError as error:
                                simulation.logs.append(f'[Load] {error}')
                                continue
                            simulation = application.simulation
                        else:
                            simulation = Simulation(args.class_id or 'warrior', args.seed or 0)
                        scriptfall.bind(simulation)
                        runtime = ScriptRuntime(args.script, simulation.logs.append, auto_start=automation)
                        presentation = Presentation(preferences, audio=not args.no_audio)
                        combat = ManualCombat()
                        release_manual()
                        accumulator = 0.0
                        panel = ItemPanel(open=panel.open)
                        forge = TownServicePanel()
                    elif action_name in ('previous_tier', 'next_tier') and simulation.world.kind == 'town':
                        if selected_challenge:
                            levels = scriptfall.world.available_challenges()
                            selected_challenge = levels[max(0, min(len(levels) - 1, levels.index(selected_challenge) + (-1 if action_name == 'previous_tier' else 1)))]
                            continue
                        tiers = simulation.snapshot().available_tiers
                        index = tiers.index(selected_tier)
                        if action_name == 'next_tier' and index == len(tiers) - 1 and selected_tier < max(DUNGEON_TIERS):
                            locked = selected_tier + 1
                            simulation.logs.append(f'[Dungeon] Tier {locked} locked until level {DUNGEON_TIERS[locked].unlock_level}')
                        selected_tier = tiers[max(0, min(len(tiers) - 1, index + (-1 if action_name == 'previous_tier' else 1)))]
                    elif action_name and action_name.startswith('skill_slot_'):
                        slot = int(action_name.rsplit('_', 1)[1]) - 1
                        aim_slot = slot
                        combat.update_movement(game_keys.movement())
                        pointer_aim = None
                        if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT or (event.type == pygame.MOUSEBUTTONDOWN and event.button != 1):
                            world_transform = transform if programming.expanded and not programming.detached else game_screen.world_transform(window.get_size())
                            pointer = world_transform.point(getattr(event, 'pos', pygame.mouse.get_pos()))
                            if pointer is None or pointer[0] >= VIEWPORT[0] or pointer[1] >= VIEWPORT[1]:
                                simulation.logs.append('[Input] Aim inside the world, or release Shift for keyboard aim.')
                                continue
                            ox, oy = presentation.offset
                            pointer_aim = (pointer[0] + ox, pointer[1] + oy)
                        command = combat.skill(simulation.snapshot(), slot, pointer=pointer_aim)
                        if command is None:
                            simulation.logs.append('[Input] This slot is empty or passive. Open Skills to equip an active skill.')
                        submit_player_command(simulation, presentation, command)
                    elif action_name == 'basic_attack':
                        command = combat.attack(simulation.snapshot())
                        if command is None:
                            simulation.logs.append('[Input] No visible target. Use arrows to approach.')
                        submit_player_command(simulation, presentation, command)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    embedded = programming.expanded and not programming.detached
                    world_transform = transform if embedded else game_screen.world_transform(window.get_size())
                    pointer = world_transform.point(event.pos)
                    if pointer is None:
                        continue
                    x, y = pointer
                    previously_focused = programming.captures_keyboard
                    if not programming.detached:
                        programming.focus_pointer(x, y)
                    if programming.captures_keyboard and not previously_focused:
                        release_manual()
                    if programming.captures_keyboard and y < 270:
                        continue
                    if embedded and programming.editor_visible and programming.editor_rect(surface.get_size()).collidepoint(x, y):
                        programming.editor.click(x, y, programming.editor_rect(surface.get_size()), code_font,
                                                 bool(pygame.key.get_mods() & pygame.KMOD_SHIFT))
                    elif y >= 270:
                        pass
                    elif panel.open:
                        panel.click(simulation.snapshot(), x, y)
                        presentation.audio.play('select', 'ui')
                    elif x < VIEWPORT[0] and y < VIEWPORT[1]:
                        # Legacy inline decisions exist only in the embedded view.
                        # The clean game screen opens decisions explicitly via E.
                        consumed, decision = event_click(simulation.snapshot(), x, y) if embedded else (False, None)
                        if consumed:
                            if decision:
                                simulation.commands.submit(decision)
                            continue
                        ox, oy = presentation.offset
                        command = click(simulation.snapshot(), x + ox, y + oy, selected_tier, selected_theme, selected_challenge)
                        if isinstance(command, Attack):
                            combat.selected_id = command.target_id
                        elif command is None:
                            simulation.logs.append('[Input] Use arrow keys to move. Click selects targets or uses nearby objects.')
                        submit_player_command(simulation, presentation, command)
            owner = input_owner(panel, forge, builds, settings, pause, programming, programming_window, event_panel, info, workspace)
            if owner != last_owner:
                release_manual()
            last_owner = owner
            command = game_keys.movement()
            combat.update_movement(command)
            if pause is not None or panel.open or forge.open or builds.open or programming.captures_keyboard or settings.open or event_panel.open or info.open or not programming_window.game_focused:
                game_keys.held.clear()
                command = movement(False, False, False, False)
            moving = bool(command.dx or command.dy)
            if pygame.key.get_mods() & (pygame.KMOD_CTRL | pygame.KMOD_GUI | pygame.KMOD_ALT):
                moving = False
            overlays_paused = overlay_paused(panel, forge, builds, settings, pause, menu_settings, info)
            if overlays_paused or not running or (application and application.invalidated):
                accumulator = 0.0
                if running:
                    if application:
                        application.flush_management()
                    else:
                        simulation.flush_management()
                programming.step_requested = False
            elif programming.simulation_paused:
                accumulator = STEP if programming.step_requested else 0.0
                programming.step_requested = False
            manual_tick = bool(simulation.commands.pending())
            while accumulator >= STEP:
                # A manual edge owns this tick; held arrows keep control until release.
                # The runtime remains Running and resumes at its next scheduled callback.
                if not moving and not manual_tick and (simulation.ticks % 6 == 0 or programming.simulation_paused):
                    runtime.update(simulation.ticks)
                # Held keys take precedence over automation for this tick.
                if moving:
                    simulation.commands.submit(command)
                elif was_moving:
                    simulation.commands.submit(Stop())
                was_moving = moving
                if application:
                    application.tick()
                else:
                    simulation.tick()
                accumulator -= STEP
                manual_tick = False
                if application and application.invalidated:
                    sync_invalidation()
                    break
            sync_invalidation()
            overlays_paused = overlay_paused(panel, forge, builds, settings, pause, menu_settings, info)
            if surface.get_size() != programming.size:
                surface = pygame.Surface(programming.size)
                # A page/editor transition must not resize the user's window.
                programming.sync_text_input(external_active=(builds.naming or (panel.open and panel.organization.searching) or forge.searching) and programming_window.game_focused and pause is None and not settings.open, suspended=pause is not None or settings.open or forge.open or builds.open, reset=True)
            automation = runtime.state.value == 'Running'
            # Share detached state only after this frame's commands and ticks finish.
            state = simulation.snapshot()
            presentation.update(state, overlays_paused or programming.simulation_paused)
            combat.reconcile(state)
            presentation.select_target(state, combat.selected_id)
            feedback = simulation.logs[-1] if simulation.logs else None
            if feedback != last_feedback and feedback and (feedback.startswith(('[Input]', '[Controls]', '[Dungeon]', '[Trials]')) or 'rejected' in feedback.lower()):
                presentation.input_feedback = (state.tick, feedback)
            last_feedback = feedback
            trial_rules = ()
            if state.map_kind == 'town' and selected_challenge:
                from scriptfall.game.dungeon.mutators import select, views
                trial_rules = views(select(simulation.seed + simulation.world.run, 7, selected_challenge))
            if workspace.active(panel, builds) and not settings.open and pause is None:
                visible = workspace.draw(state, panel, builds, font)
            elif not (overlays_paused or event_panel.open or (programming.expanded and not programming.detached)):
                visible = game_screen.draw(state, presentation, runtime_state=str(runtime.state),
                    logs=simulation.logs, show_log=show_log, selected_tier=selected_tier,
                    selected_theme=selected_theme, selected_challenge=selected_challenge,
                    trial_rules=trial_rules, combat=combat, aim_slot=aim_slot,
                    pending_save=bool(application and application.pending_save),
                    simulation_paused=programming.simulation_paused)
            else:
                draw(surface, simulation, font, automation, show_log, None, selected_tier, selected_theme, presentation, selected_challenge, state=state)
                if not overlays_paused and not programming.captures_keyboard and not event_panel.open:
                    draw_keyboard_aim(surface, state, presentation, combat, aim_slot, font)
                if application and application.pending_save:
                    surface.blit(font.render('Save pending; retrying', False, (255, 220, 90)), (12, 28))
                if simulation.world.kind == 'town' and not panel.open and not forge.open and not builds.open:
                    pygame.draw.rect(surface, (20, 22, 30), (8, 176, 350, 18))
                    surface.blit(font.render(f'{KEYMAP.label("use_health_potion")} Potion {simulation.consumables.quantities["health_potion"]} / {simulation.economy.wallet.gold} Gold', False, (231, 202, 145)), (8, 180))
                    result = simulation.training.view
                    if result.duration:
                        surface.blit(font.render(f'Dummy {result.damage:.1f} dmg {result.hits} hits {result.criticals} crit {result.duration:.1f}s {result.dps:.1f} DPS', False, (231, 202, 145)), (8, 164))
                if forge.open:
                    forge.draw(surface, state, font)
                event_panel.draw(surface, state, font)
                # The host draws the shared HUD controls once; duplicate text beneath
                # the buttons leaks through gaps when the canvas is enlarged.
                programming.draw(surface, simulation, runtime, code_font, hud_font=font, gameplay_hud=False)
                if not overlays_paused and not programming.captures_keyboard:
                    paint_controls(surface, font, tuple(control for control in hud_controls(state)
                        if control.action in ('programming_window', 'settings', 'inventory', 'build_panel', 'world_info', 'previous_tier', 'next_tier', 'trials', 'theme')))
                    surface.blit(font.render(KEYMAP.label('run_script') + ' Run / ' + str(runtime.state), False, (245, 205, 110)), (370, 107))
                    if combat.selected_id is None and not any(e.is_boss and e.alive for e in state.enemies):
                        surface.blit(font.render(KEYMAP.hint('{target_next}: target / arrows: move'), False, (200, 218, 224)), (8, 70))
                if overlays_paused and pause is None:
                    paused_label = font.render('PAUSED', False, (245, 220, 160))
                    surface.blit(paused_label, paused_label.get_rect(topright=(surface.get_width()-10, 3)))
                if info.open:
                    info.draw(surface, state, font, combat.selected_id,
                        additional_lines=game_screen.information(state, presentation, simulation.logs, show_log,
                            selected_tier=selected_tier, selected_theme=selected_theme,
                            selected_challenge=selected_challenge, trial_rules=trial_rules))
                if settings.open:
                    settings.draw(surface, font, preferences)
                if pause is not None:
                    pause.draw(surface, font)
                visible = surface
            DisplayTransform(visible.get_size(), window.get_size()).draw(visible, window)
            pygame.display.flip()
            programming_window.draw(simulation, runtime, detached_font)
            frames += 1
            if args.frames is not None and frames >= args.frames:
                running = False
    finally:
        try:
            if 'simulation' in locals():
                simulation.evade.clear_window()
            if 'runtime' in locals():
                runtime.stop()
            if 'programming_window' in locals():
                programming_window.shutdown(application)
            if application and not application.close():
                if application.invalidated:
                    logger.info('Removed character session closed without recreating its save')
                else:
                    logger.error('Shutdown save failed; previous committed save retained')
        finally:
            pygame.quit()
    return return_to_title


def main() -> None:
    # Resolve the optional data override before logging or opening a database.
    preliminary = argparse.ArgumentParser(add_help=False)
    preliminary.add_argument('--user-data', type=Path)
    preliminary.add_argument('--database', type=Path)
    preliminary.add_argument('--script', type=Path)
    preliminary.add_argument('--frames', type=int)
    options, _ = preliminary.parse_known_args()
    developer_root = None
    if not getattr(sys, 'frozen', False) and not options.user_data and not __import__('os').environ.get('SCRIPTFALL_USER_DATA'):
        explicit = options.database or options.script
        developer_root = explicit.resolve().parent if explicit else Path('saves').resolve()
    paths = UserPaths.resolve(options.user_data or developer_root)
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
