"""pygame host: fixed simulation accumulator, input, scripts and rendering."""
import argparse
from pathlib import Path
import sys
import pygame
import scriptfall
from scriptfall.game.commands import Interact, Attack, Stop
from scriptfall.game.simulation import STEP, Simulation
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.input import click, movement, pickup_nearest, skill_slot, interact_nearest, gameplay_action, GAMEPLAY_ACTIONS
from scriptfall.ui.items import ItemPanel
from scriptfall.ui.services import TownServicePanel
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.world import VIEWPORT, draw_minimap, draw_world
from scriptfall.game.classes import CLASSES
from scriptfall.application import Application
from scriptfall.persistence import PersistenceError
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.ui.programming_window import ProgrammingWindow
from scriptfall.ui.presentation import Presentation
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.settings import SettingsPanel
from scriptfall.persistence.mappers import Preferences
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.difficulty import DUNGEON_TIERS
from scriptfall.game.dungeon.themes import DEFAULT_THEME, DUNGEON_THEMES
from math import dist
from scriptfall.paths import UserPaths
from scriptfall.diagnostics import configure_logging, log_crash, diagnostics
from scriptfall.ui.release import title, recovery, Menu, CONTROLS, LEARN


def draw(surface: pygame.Surface, simulation: Simulation, font: pygame.font.Font,
         automation: bool, show_log: bool, panel: ItemPanel | None = None, selected_tier: int = 1,
         selected_theme: str = DEFAULT_THEME, presentation=None, selected_challenge: int = 0) -> None:
    state = simulation.snapshot()
    surface.fill((15, 14, 23))
    draw_world(surface, state, font, presentation)

    def text(message: str, x: int, y: int, color: tuple[int, int, int] = (210, 207, 194)) -> None:
        surface.blit(font.render(message, False, color), (x, y))

    text('SCRIPTFALL', 370, 8, (230, 207, 161))
    text(state.map_name[:19], 370, 25)
    draw_minimap(surface, state)
    text('F4 code / F5 run', 370, 120)
    text('F3 comfort/audio', 370, 136)
    text('E loot / I pack', 370, 152)
    text((f'Trial {selected_challenge} / F use' if selected_challenge else f'Tier {selected_tier} / F use') if state.map_kind == 'town' else (f'Trial {state.current_challenge}' if state.current_challenge else f'Tier {state.dungeon_tier}'), 370, 168)
    text(f'Level {state.progression.level}', 370, 184)
    if state.map_kind == 'town':
        text('T: ' + DUNGEON_THEMES[selected_theme].name[:17], 370, 200)
    else:
        text('Tab loot labels', 370, 200)
    pygame.draw.rect(surface, (23, 26, 36), (0, 210, 480, 60))
    text(f'{state.class_name}  {state.player.hp:.0f}/{state.player.max_hp:.0f} HP', 8, 214)
    text(f'{state.resource_name} {state.resource:.0f}/{state.max_resource:.0f}' + (f' CP {state.combo_points}/{state.max_combo_points}' if state.max_combo_points else f' Flow {state.flow}/{state.max_flow}' if state.max_flow else ''), 246, 214, (151, 196, 227))
    pygame.draw.rect(surface, (70, 34, 43), (8, 225, 226, 4))
    pygame.draw.rect(surface, (184, 85, 93), (8, 225, round(226 * state.player.hp / state.player.max_hp), 4))
    pygame.draw.rect(surface, (33, 51, 72), (246, 225, 226, 4))
    pygame.draw.rect(surface, (86, 158, 196), (246, 225, round(226 * state.resource / max(1, state.max_resource)), 4))
    for index, skill in enumerate(state.skills):
        x, y = 8 + (skill.slot if skill.slot is not None else index) * 118, 233
        pygame.draw.rect(surface, (38, 40, 51), (x, y, 112, 30))
        color = (206, 209, 194) if skill.unlocked else (115, 117, 130)
        if presentation and skill.category == 'active':
            surface.blit(presentation.assets.sprite('icon_' + skill.id), (x + 2, y + 3))
        slot_number = (skill.slot if skill.slot is not None else index) + 1
        name = skill.name
        while len(name) > 3 and font.size(f'{slot_number} {name} R{skill.rank}')[0] > 88:
            name = name[:-1]
        text(f'{slot_number} {name} R{skill.rank}', x + 21, y + 3, color)
        label = f'Passive R{skill.rank}' if skill.category == 'passive' else f'Lv {skill.unlock_level}' if not skill.unlocked else f'{skill.remaining_cooldown:.1f}s' if skill.remaining_cooldown > 1e-9 else f'{skill.resource_cost:g} {state.resource_name}'
        text(label, x + 21, y + 16, color)
        if skill.remaining_cooldown > 1e-9:
            height = round(16 * min(1, skill.remaining_cooldown / skill.definition.cooldown))
            pygame.draw.rect(surface, (35, 36, 47), (x + 2, y + 19 - height, 16, height))
        pygame.draw.rect(surface, (108, 93, 72) if skill.unlocked else (65, 65, 76), (x, y, 112, 30), 1)
    progress = state.progression
    pygame.draw.rect(surface, (42, 43, 55), (8, 267, 464, 2))
    pygame.draw.rect(surface, (146, 134, 190), (8, 267, round(464 * progress.progress_to_next_level), 2))
    for index, effect in enumerate(state.player.effects[:4]):
        text(f'{effect.id.removeprefix("power:").replace("_", " ")[:21]} {effect.remaining:.1f}s',
             8, 164 + index * 10, (153, 217, 198))
    if state.level_notice:
        text(state.level_notice[:64], 12, 10, (255, 220, 90))
    nearby = min((obj for obj in state.objects if obj.state not in ('open', 'used')),
                 key=lambda obj: dist(state.player.position, obj.position), default=None)
    if nearby and dist(state.player.position, nearby.position) <= state.interaction_range:
        prompt = 'Boss defeat unlocks exit' if nearby.kind == 'exit' and nearby.state == 'locked' else f'F: {nearby.name}'
        text(prompt[:50], 12, 195, (200, 225, 150))
    if show_log:
        pygame.draw.rect(surface, (15, 14, 23), (8, 130, 343, 72))
        for index, message in enumerate(list(simulation.logs)[-5:]):
            text(message[:58], 12, 134 + index * 13)
    if state.player.hp <= 0:
        text('YOU DIED - R to restart', 95, 90, (240, 100, 95))
    elif not state.enemies and state.map_kind == 'training':
        text('ROOM CLEARED - collect loot!', 90, 90, (140, 220, 140))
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
    parser.add_argument('--scale', type=int, choices=(1, 2, 3), help='Integer window/UI scale')
    parser.add_argument('--fullscreen', action='store_true', help='Desktop fullscreen with integer letterboxing')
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
        try:
            application = Application.open(args.database, class_id=args.class_id, new=args.new, seed=args.seed,
                                           character_id=character_id, name=name, log=logger.info)
        except PersistenceError as error:
            raise
        simulation = application.simulation
        automation, show_log = application.preferences.automation, application.preferences.show_log
        if args.auto is not None or args.log is not None:
            application.set_preferences(automation=args.auto, show_log=args.log)
            automation, show_log = application.preferences.automation, application.preferences.show_log
    preferences = application.preferences if application else Preferences()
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
        initial_size = (0, 0) if args.fullscreen else (480 * preferences.ui_scale, 270 * preferences.ui_scale)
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
        menu_settings = False
        pause_home = Menu('Game paused (simulation and Python)',
            ('Resume', 'Programming', 'API Reference', 'Settings', 'Controls', 'Learn to Play', 'Save', 'Return to Title', 'Quit'))
        accumulator, frames = 0.0, 0
        was_moving = False
        panel = ItemPanel(open=args.inventory)
        selected_tier = 1
        selected_challenge = 0
        forge = TownServicePanel()
        builds = BuildPanel()
        selected_theme = args.theme
        show_python_hint = args.new
        while running:
            forge.sync(simulation.snapshot())
            accumulator += min(clock.tick(60) / 1000, 0.25)
            if application and preferences != application.preferences:
                preferences = application.preferences
                presentation.configure(preferences)
            transform = DisplayTransform(surface.get_size(), window.get_size())
            programming.sync_text_input(suspended=(pause is not None or settings.open or forge.open or builds.open or not programming_window.game_focused) if programming_window.fallback else not programming.focused)
            for event in pygame.event.get():
                destination = programming_window.route(event, runtime, simulation, application)
                if destination == 'quit':
                    running = False
                    continue
                if destination != 'game':
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_F4:
                        show_python_hint = False
                    continue
                if event.type == pygame.QUIT:
                    running = False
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
                            programming.handle(pygame.event.Event(pygame.KEYDOWN,
                                key=pygame.K_F4 if action == 'Programming' else pygame.K_F10, mod=0), runtime, simulation, application)
                        pause = None
                    elif action == 'Settings':
                        settings.open = True
                        menu_settings = True
                        pause = None
                    elif action in ('Controls', 'Learn to Play'):
                        pause = Menu(action, ('Skip Tutorial',) if action == 'Learn to Play' else ('Back',), CONTROLS if action == 'Controls' else LEARN)
                    elif action == 'Save' and application:
                        application.save()
                    elif action in ('Return to Title', 'Quit'):
                        if not application or application.save():
                            runtime.stop()
                            return_to_title = action == 'Return to Title'
                            running = False
                        else:
                            pause = Menu('Could not save. Previous save retained.', ('Back',))
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and not settings.open and not forge.open and not builds.open:
                    pause = pause_home
                    simulation.commands.drain()
                    simulation.commands.submit(Stop())
                elif settings.open or (event.type == pygame.KEYDOWN and event.key == pygame.K_F3):
                    was_open = settings.open
                    if application:
                        preferences = application.preferences
                    _, updated = settings.handle(event, preferences)
                    if updated != preferences:
                        old_scale = preferences.ui_scale
                        old_fullscreen = args.fullscreen
                        preferences = updated
                        args.fullscreen = preferences.fullscreen
                        flags = pygame.FULLSCREEN if args.fullscreen else pygame.RESIZABLE
                        presentation.configure(preferences)
                        if application:
                            application.set_preferences(presentation=preferences)
                        if args.fullscreen != old_fullscreen or (not args.fullscreen and preferences.ui_scale != old_scale):
                            window = pygame.display.set_mode((0, 0) if args.fullscreen else tuple(v * preferences.ui_scale for v in surface.get_size()), flags)
                            programming_window.refresh_main()
                            programming.sync_text_input(reset=True)
                    if settings.open != was_open:
                        presentation.audio.play('menu', 'ui')
                        simulation.commands.submit(Stop())
                        if not settings.open and menu_settings:
                            pause = pause_home
                            menu_settings = False
                elif (builds.open or not programming.captures_keyboard) and builds.handle(event, simulation.snapshot(), simulation.commands.submit, transform):
                    simulation.commands.submit(Stop())
                elif (forge.open or not programming.captures_keyboard) and forge.handle(event, simulation.snapshot(), simulation.commands.submit, transform):
                    simulation.commands.submit(Stop())
                elif programming.handle(event, runtime, simulation, application):
                    automation = runtime.state.value == 'Running'
                    if programming.detached and application and event.type == pygame.KEYDOWN and event.key in (pygame.K_F5, pygame.K_F6, pygame.K_F9):
                        application.set_preferences(automation=automation)
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_F4:
                        show_python_hint = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_s and event.mod & pygame.KMOD_CTRL:
                        if application:
                            application.save()
                        else:
                            simulation.logs.append('[Save] Training room is not persistent')
                    elif event.key == pygame.K_i:
                        panel.open = not panel.open
                        presentation.audio.play('menu', 'ui')
                        simulation.commands.submit(Stop())
                    elif panel.open and event.key == pygame.K_c:
                        panel.comparison_page = not panel.comparison_page
                    elif panel.open and event.key in (pygame.K_j, pygame.K_k):
                        panel.comparison_slot = EquipmentSlot.RING_1 if event.key == pygame.K_j else EquipmentSlot.RING_2
                    elif event.key == pygame.K_TAB:
                        presentation.show_loot = not presentation.show_loot
                    elif panel.open and event.key == pygame.K_b:
                        panel.stats_page = not panel.stats_page
                    elif event.key == pygame.K_n and simulation.world.kind == 'town':
                        available = scriptfall.world.available_challenges()
                        selected_challenge = 0 if selected_challenge else (available[-1] if available else 0)
                        simulation.logs.append(f'[Trials] Selected {selected_challenge}' if available else '[Trials] Requires level 20 and completed Tier 7')
                    elif event.key == pygame.K_y and simulation.world.kind == 'town':
                        simulation.commands.submit(Interact('town:dummy'))
                    elif event.key == pygame.K_t and simulation.world.kind == 'town':
                        themes = simulation.snapshot().available_themes
                        if len(themes) == 1:
                            simulation.logs.append('[Dungeon] Infernal Crypt unlocks at level 10')
                        selected_theme = themes[(themes.index(selected_theme) + 1) % len(themes)] if selected_theme in themes else themes[0]
                    elif event.key == pygame.K_f:
                        command = interact_nearest(simulation.snapshot(), selected_tier, selected_theme, selected_challenge)
                        if command:
                            simulation.commands.submit(command)
                    elif event.key == pygame.key.key_code(GAMEPLAY_ACTIONS['use_health_potion']):
                        simulation.commands.submit(gameplay_action('use_health_potion'))
                    elif event.key == pygame.K_e:
                        command = pickup_nearest(simulation.snapshot())
                        if command:
                            simulation.commands.submit(command)
                    elif panel.open and event.key in (pygame.K_UP, pygame.K_DOWN):
                        panel.navigate(simulation.snapshot(), -1 if event.key == pygame.K_UP else 1)
                        presentation.audio.play('select', 'ui')
                    elif panel.open and event.key in (pygame.K_RETURN, pygame.K_d, pygame.K_u, pygame.K_F1, pygame.K_F2):
                        action = {pygame.K_RETURN: 'equip', pygame.K_d: 'drop', pygame.K_u: 'unequip',
                                  pygame.K_F1: 'ring_1', pygame.K_F2: 'ring_2'}[event.key]
                        command = panel.action(simulation.snapshot(), action)
                        if command:
                            simulation.commands.submit(command)
                    elif event.key == pygame.K_l:
                        show_log = not show_log
                        if application:
                            application.set_preferences(show_log=show_log)
                    elif event.key == pygame.K_r:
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
                        accumulator = 0.0
                        panel = ItemPanel(open=panel.open)
                        forge = TownServicePanel()
                    elif event.key in (pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET) and simulation.world.kind == 'town':
                        if selected_challenge:
                            levels = scriptfall.world.available_challenges()
                            selected_challenge = levels[max(0, min(len(levels) - 1, levels.index(selected_challenge) + (-1 if event.key == pygame.K_LEFTBRACKET else 1)))]
                            continue
                        tiers = simulation.snapshot().available_tiers
                        index = tiers.index(selected_tier)
                        if event.key == pygame.K_RIGHTBRACKET and index == len(tiers) - 1 and selected_tier < max(DUNGEON_TIERS):
                            locked = selected_tier + 1
                            simulation.logs.append(f'[Dungeon] Tier {locked} locked until level {DUNGEON_TIERS[locked].unlock_level}')
                        selected_tier = tiers[max(0, min(len(tiers) - 1, index + (-1 if event.key == pygame.K_LEFTBRACKET else 1)))]
                    elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                        slot = event.key - pygame.K_1
                        equipped = simulation.snapshot().skills
                        selected = next((s for s in equipped if s.slot == slot), None)
                        if selected is None or selected.category == 'passive':
                            continue
                        aim = None
                        if event.mod & pygame.KMOD_SHIFT or selected.definition.targeting == 'position':
                            pointer = transform.point(pygame.mouse.get_pos())
                            if pointer is None or pointer[0] >= VIEWPORT[0] or pointer[1] >= VIEWPORT[1]:
                                continue
                            ox, oy = presentation.offset
                            aim = (pointer[0] + ox, pointer[1] + oy)
                        simulation.commands.submit(skill_slot(simulation.snapshot(),
                            slot, aim))
                    elif event.key == pygame.K_SPACE:
                        enemy = scriptfall.world.nearest_enemy()
                        if enemy:
                            simulation.commands.submit(Attack(enemy.id))
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    pointer = transform.point(event.pos)
                    if pointer is None:
                        continue
                    x, y = pointer
                    previously_focused = programming.captures_keyboard
                    if not programming.detached:
                        programming.focus_pointer(x, y)
                    if programming.captures_keyboard and not previously_focused:
                        simulation.commands.drain()
                        simulation.commands.submit(Stop())
                    if programming.captures_keyboard and y < 270:
                        continue
                    if programming.editor_visible and y >= 302 and x < (420 if programming.console_visible else 640):
                        programming.editor.click(x, y, pygame.Rect(0, 270, 420 if programming.console_visible else 640, surface.get_height() - 270), code_font,
                                                 bool(pygame.key.get_mods() & pygame.KMOD_SHIFT))
                    elif y >= 270:
                        pass
                    elif panel.open:
                        panel.click(simulation.snapshot(), x, y)
                        presentation.audio.play('select', 'ui')
                    elif x < VIEWPORT[0] and y < VIEWPORT[1]:
                        ox, oy = presentation.offset
                        simulation.commands.submit(click(simulation.snapshot(), x + ox, y + oy, selected_tier, selected_theme, selected_challenge))
            keys = pygame.key.get_pressed()
            command = movement(keys[pygame.K_a] or keys[pygame.K_LEFT],
                               keys[pygame.K_d] or keys[pygame.K_RIGHT],
                               keys[pygame.K_w] or keys[pygame.K_UP],
                               keys[pygame.K_s] or keys[pygame.K_DOWN])
            if panel.open or forge.open or builds.open or programming.captures_keyboard or settings.open or not programming_window.game_focused:
                command = movement(False, False, False, False)
            moving = bool(command.dx or command.dy)
            if keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL]:
                moving = False
            if pause is not None or menu_settings or not running:
                accumulator = 0.0
            elif programming.simulation_paused:
                accumulator = STEP if programming.step_requested else 0.0
                programming.step_requested = False
            while accumulator >= STEP:
                if simulation.ticks % 6 == 0 or programming.simulation_paused:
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
            if surface.get_size() != programming.size:
                surface = pygame.Surface(programming.size)
                if not args.fullscreen:
                    size = tuple(v * preferences.ui_scale for v in programming.size)
                    window = pygame.display.set_mode(size, flags)
                    programming_window.refresh_main()
                    programming.sync_text_input(suspended=pause is not None or settings.open or forge.open or builds.open, reset=True)
            automation = runtime.state.value == 'Running'
            presentation.update(simulation.snapshot(), programming.simulation_paused)
            draw(surface, simulation, font, automation, show_log, panel, selected_tier, selected_theme, presentation, selected_challenge)
            if simulation.world.kind == 'town' and not panel.open and not forge.open and not builds.open:
                pygame.draw.rect(surface, (20, 22, 30), (8, 179, 350, 30))
                surface.blit(font.render(f'F interact / G Smith / H Potion {simulation.consumables.quantities['health_potion']} / {simulation.economy.wallet.gold} Gold', False, (231, 202, 145)), (8, 196))
                result = simulation.training.view
                if result.duration:
                    surface.blit(font.render(f'Dummy {result.damage:.1f} dmg {result.hits} hits {result.criticals} crit {result.duration:.1f}s {result.dps:.1f} DPS', False, (231, 202, 145)), (8, 182))
            if forge.open:
                forge.draw(surface, simulation.snapshot(), font)
            if builds.open:
                builds.draw(surface, simulation.snapshot(), font)
            programming.draw(surface, simulation, runtime, code_font, hud_font=font, gameplay_hud=not panel.open and not forge.open and not builds.open and not settings.open)
            if settings.open:
                settings.draw(surface, font, preferences)
            if pause is not None:
                pause.draw(surface, font)
            elif show_python_hint and simulation.world.kind == 'town' and not programming.expanded and not panel.open and not forge.open and not builds.open:
                surface.blit(font.render('F4: try Python | Esc: learn / controls (optional)', False, (245, 220, 160)), (8, 150))
            DisplayTransform(surface.get_size(), window.get_size()).draw(surface, window)
            pygame.display.flip()
            programming_window.draw(simulation, runtime, detached_font)
            frames += 1
            if args.frames is not None and frames >= args.frames:
                running = False
    finally:
        try:
            if 'runtime' in locals():
                runtime.stop()
            if 'programming_window' in locals():
                programming_window.shutdown(application)
            if application and not application.close():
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
