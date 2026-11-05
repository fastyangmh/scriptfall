"""Input ownership, modal decisions and gameplay command routing."""
import pygame
import scriptfall
from scriptfall.game.commands import Attack, Stop
from scriptfall.ui.input import click, movement, pickup_nearest, interact_nearest, gameplay_action, ManualCombat
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.dungeon_events import event_click
from scriptfall.ui.world import VIEWPORT
from scriptfall.persistence import PersistenceError
from scriptfall.game.difficulty import DUNGEON_TIERS
from scriptfall.game.dungeon.themes import DUNGEON_THEMES
from scriptfall.ui.release import Menu, learn_lines
from scriptfall.ui.hud import controls as hud_controls
from scriptfall.ui.navigation import hit
from scriptfall.ui.host_state import HostContext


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
        owners.append(workspace.gems.confirming)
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


def finish_exit(host: HostContext, action):
    session = host.session
    controls = host.input
    saved = not session.application or session.application.save()
    if saved or session.application.invalidated:
        session.runtime.stop()
        session.return_to_title = action == 'Return to Title'
        session.running = False
    else:
        controls.pause = Menu('Could not save. Previous save retained.', ('Back',))


def request_exit(host: HostContext, action):
    session = host.session
    view = host.view
    controls = host.input
    view.programming.cancel_drag()
    if controls.exit_guard.request(action):
        finish_exit(host, action)
    else:
        if controls.pause is not controls.exit_guard.menu:
            controls.previous_pause = controls.pause
        controls.pause = controls.exit_guard.menu
        controls.game_keys.clear()
        if controls.was_moving:
            session.simulation.commands.submit(Stop())
        controls.was_moving = False
        if view.programming_window.main:
            view.programming_window.main.focus()


def release_manual(host: HostContext):
    session = host.session
    controls = host.input
    active = controls.was_moving or bool(controls.game_keys.held)
    controls.game_keys.clear()
    controls.combat.update_movement(movement(False, False, False, False))
    if active and not session.simulation.halted:
        session.simulation.commands.submit(Stop())
    controls.was_moving = False


def sync_invalidation(host: HostContext):
    session = host.session
    view = host.view
    controls = host.input
    frame = host.frame
    if not session.application or not session.application.invalidated:
        return
    session.runtime.stop()
    release_manual(host)
    session.simulation.commands.drain()
    view.programming.step_requested = False
    frame.accumulator = 0.0
    if not controls.invalidation_shown:
        controls.invalidation_shown = True
        view.programming.cancel_drag()
        view.panel.open = view.builds.open = view.settings.open = view.event_panel.open = view.info.open = False
        view.workspace.overview = False
        view.forge.close()
        controls.menu_settings = False
        if controls.exit_guard.action is None:
            controls.pause = controls.invalid_menu


def route_event(host: HostContext, event, transform):
    session = host.session
    view = host.view
    controls = host.input
    sync_invalidation(host)
    owner = input_owner(view.panel, view.forge, view.builds, view.settings, controls.pause, view.programming, view.programming_window, view.event_panel, view.info, view.workspace)
    if controls.last_owner is not None and owner != controls.last_owner:
        release_manual(host)
    controls.last_owner = owner
    controls.game_keys.observe(event)
    # Releases always reach physical bookkeeping, even when a panel
    # owns the event and no Programming command handler is entered.
    view.programming.release_input(event)
    if event.type == pygame.KEYUP:
        view.programming_window.command_keys.discard(event.key)
    if event.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWFOCUSGAINED, pygame.WINDOWMINIMIZED):
        release_manual(host)
    controls.game_keys.release(event)
    if controls.exit_guard.action is not None:
        # Modal owns input across both windows. Keep focus bookkeeping
        # but never route editor/game commands while the decision is open.
        return route_exit_guard(host, event, transform)
    # Search owns main-window text and shortcuts before Programming Window routing.
    search_target = getattr(getattr(event, 'window', None), 'id', getattr(event, 'window', None))
    main_target = view.programming_window.main.id if view.programming_window.main else None
    if view.programming_window.game_focused and search_target in (None, main_target) and controls.pause is None and not view.settings.open and ((view.panel.open and view.panel.organization.searching) or view.forge.searching) and event.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT, pygame.TEXTEDITING):
        (view.panel if view.panel.open else view.forge).handle(event, session.simulation.snapshot(), session.simulation.commands.submit,
            view.workspace.content_transform(view.window.get_size()) if view.panel.open else transform)
        controls.game_keys.clear()
        return
    previously_game_focused = view.programming_window.game_focused
    main_modal_input = (search_target in (None, main_target) and view.programming_window.game_focused
        and not view.programming.captures_keyboard and
        (view.panel.open or view.forge.open or view.builds.open or view.settings.open or controls.pause is not None or view.event_panel.open or view.info.open)
        and event.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT,
                           pygame.TEXTEDITING, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL))
    destination = 'game' if main_modal_input else view.programming_window.route(event, session.runtime, session.simulation, session.application)
    if destination == 'quit':
        request_exit(host, 'Quit')
        return
    if destination != 'game':
        if previously_game_focused and not view.programming_window.game_focused:
            release_manual(host)
        return
    if session.application and session.application.invalidated:
        # Editor routing above remains available; the dead session
        # never reaches gameplay, management or runtime commands.
        return route_invalidated(host, event, transform)
    if view.builds.naming and event.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT, pygame.TEXTEDITING):
        view.builds.handle(event, session.simulation.snapshot(), session.simulation.commands.submit, view.workspace.content_transform(view.window.get_size()))
        controls.game_keys.clear()
        return
    modal = bool(view.panel.open or view.forge.open or view.builds.open or view.settings.open or controls.pause or view.programming.captures_keyboard or view.event_panel.open or view.info.open)
    if not view.programming.captures_keyboard and not controls.game_keys.press(event, movement_enabled=not modal):
        return
    action_name = KEYMAP.action(event)
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not modal:
        if view.programming.expanded and not view.programming.detached:
            control = hit(hud_controls(session.simulation.snapshot()), transform.point(event.pos))
            if control:
                action_name = control.action
        else:
            action_name = view.game_screen.action_at(session.simulation.snapshot(), event.pos, view.window.get_size())
    if event.type == pygame.QUIT:
        request_exit(host, 'Quit')
    elif view.info.open:
        view.info.handle(event, session.simulation.snapshot(), transform)
    elif view.event_panel.open:
        view.event_panel.handle(event, session.simulation.snapshot(), session.simulation.commands.submit, transform)
    elif view.programming_window.fallback and (view.programming.captures_keyboard or (not modal and action_name == 'programming_window')) and view.programming.handle(coding_event(event, transform, view.programming), session.runtime, session.simulation, session.application):
        view.panel.open = view.builds.open = view.settings.open = False
        view.forge.close()
        controls.game_keys.clear()
    elif view.builds.open and view.builds.tab_index == 0 and view.workspace.gems.confirming:
        view.workspace.handle(event, session.simulation.snapshot(), session.simulation.commands.submit,
                              view.panel, view.builds, view.window.get_size())
    elif view.builds.open and owns_decision(view.builds):
        view.builds.handle(event, session.simulation.snapshot(), session.simulation.commands.submit, view.workspace.content_transform(view.window.get_size()))
    elif view.forge.open and owns_decision(view.forge):
        view.forge.handle(event, session.simulation.snapshot(), session.simulation.commands.submit, transform)
    elif action_name == 'world_info' and not modal:
        view.info.open = True
        view.info.page = view.info.scroll = 0
        view.info.focus = 'details'
        release_manual(host)
    elif action_name == 'programming_window' and event.type == pygame.MOUSEBUTTONDOWN:
        if not view.programming_window.fallback:
            view.programming_window.open(session.simulation, session.application)
        else:
            view.programming.editor_visible = view.programming.focused = True
            view.programming.editor.refresh()
        release_manual(host)
    elif not view.settings.open and controls.pause is None and KEYMAP.save_shortcut(event):
        if session.application:
            session.application.save()
        else:
            session.simulation.logs.append('[Save] Training room is not persistent')
    elif controls.pause is None and not view.settings.open and not view.programming.captures_keyboard and action_name in ('inventory', 'build_panel'):
        # Major panels switch directly; services never remain underneath.
        view.builds.cancel_pending()
        requested_page = 1 if action_name == 'inventory' else 2
        opened = not (view.workspace.active(view.panel, view.builds)
                      and view.workspace.page(view.panel, view.builds) == requested_page)
        view.panel.open = view.builds.open = False
        view.forge.close()
        view.workspace.overview = False
        if opened:
            view.workspace.select(requested_page, view.panel, view.builds)
        release_manual(host)
        view.presentation.audio.play('menu', 'ui')
    elif controls.pause is not None:
        return route_pause(host, event, transform)
    elif (action_name == 'back' and not modal and view.game_screen.loot.selected_id is not None
          and not (view.programming.expanded and not view.programming.detached)):
        view.game_screen.loot.selected_id = None
    elif action_name == 'back' and not view.settings.open and not view.forge.open and not view.builds.open and not view.panel.open and not view.programming.captures_keyboard:
        controls.pause = controls.pause_home
        release_manual(host)
    elif view.settings.open or action_name == 'settings':
        return route_settings(host, event, transform)
    elif view.workspace.active(view.panel, view.builds) and view.workspace.handle(event, session.simulation.snapshot(), session.simulation.commands.submit, view.panel, view.builds, view.window.get_size()):
        pass
    elif (view.forge.open or not view.programming.captures_keyboard) and view.forge.handle(event, session.simulation.snapshot(), session.simulation.commands.submit, transform):
        pass
    elif view.panel.open:
        view.panel.handle(event, session.simulation.snapshot(), session.simulation.commands.submit, transform)
    elif not (view.programming.expanded and not view.programming.detached) and view.game_screen.handle(
            event, session.simulation.snapshot(), view.window.get_size(), view.presentation,
            lambda command: submit_player_command(session.simulation, view.presentation, command)):
        pass
    # Detached pointer/text input is handled exclusively by its
    # window router; main-window pixels are not editor chrome.
    elif (not view.programming.detached or event.type in (pygame.KEYDOWN, pygame.KEYUP)) and view.programming.handle(coding_event(event, transform, view.programming), session.runtime, session.simulation, session.application):
        session.automation = session.runtime.state.value == 'Running'
        if view.programming.detached and session.application and event.type == pygame.KEYDOWN and event.key in (KEYMAP.key('run_script'), KEYMAP.key('pause_script'), KEYMAP.key('stop_script')):
            session.application.set_preferences(automation=session.automation)
    elif event.type == pygame.KEYDOWN or (event.type == pygame.MOUSEBUTTONDOWN and action_name not in (None, 'pointer_primary')):
        return route_game_action(host, event, action_name, transform)
    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        return route_pointer(host, event, transform)


def route_pointer(host: HostContext, event, transform):
    session = host.session
    view = host.view
    controls = host.input
    embedded = view.programming.expanded and not view.programming.detached
    world_transform = transform if embedded else view.game_screen.world_transform(view.window.get_size())
    pointer = world_transform.point(event.pos)
    if pointer is None:
        return
    x, y = pointer
    previously_focused = view.programming.captures_keyboard
    if not view.programming.detached:
        view.programming.focus_pointer(x, y)
    if view.programming.captures_keyboard and not previously_focused:
        release_manual(host)
    if view.programming.captures_keyboard and y < 270:
        return
    if embedded and view.programming.editor_visible and view.programming.editor_rect(view.surface.get_size()).collidepoint(x, y):
        view.programming.editor.click(x, y, view.programming.editor_rect(view.surface.get_size()), view.code_font,
                                 bool(pygame.key.get_mods() & pygame.KMOD_SHIFT))
    elif y >= 270:
        pass
    elif view.panel.open:
        view.panel.click(session.simulation.snapshot(), x, y)
        view.presentation.audio.play('select', 'ui')
    elif x < VIEWPORT[0] and y < VIEWPORT[1]:
        # Legacy inline decisions exist only in the embedded view.
        # The clean game screen opens decisions explicitly via E.
        consumed, decision = event_click(session.simulation.snapshot(), x, y) if embedded else (False, None)
        if consumed:
            if decision:
                session.simulation.commands.submit(decision)
            return
        ox, oy = view.presentation.offset
        command = click(session.simulation.snapshot(), x + ox, y + oy, controls.selected_tier, controls.selected_theme, controls.selected_challenge)
        if isinstance(command, Attack):
            controls.combat.selected_id = command.target_id
        elif command is None:
            session.simulation.logs.append('[Input] Use arrow keys to move. Click selects targets or uses nearby objects.')
        submit_player_command(session.simulation, view.presentation, command)


def route_game_action(host: HostContext, event, action_name, transform):
    session = host.session
    view = host.view
    controls = host.input
    frame = host.frame
    factories = host.factories
    if (event.type == pygame.MOUSEBUTTONDOWN and event.button != 1
            and not (action_name or '').startswith('skill_slot_')):
        # Every mouse-bound gameplay action belongs to the scene,
        # including pickup, interaction, potions and target/aim
        # controls. The HUD/editor/letterbox never supplies one.
        # Skills validate the same scene below with aim feedback.
        world_transform = transform if view.programming.expanded and not view.programming.detached else view.game_screen.world_transform(view.window.get_size())
        point = world_transform.point(event.pos)
        if point is None or not (0 <= point[0] < VIEWPORT[0] and 0 <= point[1] < VIEWPORT[1]):
            return
    if action_name == 'loot_labels':
        view.presentation.show_loot = not view.presentation.show_loot
    elif action_name == 'trials' and session.simulation.world.kind == 'town':
        available = scriptfall.world.available_challenges()
        controls.selected_challenge = 0 if controls.selected_challenge else (available[-1] if available else 0)
        session.simulation.logs.append(f'[Trials] Selected {controls.selected_challenge}' if available else '[Trials] Requires level 20 and completed Tier 7')
    elif action_name == 'theme' and session.simulation.world.kind == 'town':
        themes = session.simulation.snapshot().available_themes
        if len(themes) == 1:
            session.simulation.logs.append('[Dungeon] Infernal Crypt unlocks at level 10')
        controls.selected_theme = themes[(themes.index(controls.selected_theme) + 1) % len(themes)] if controls.selected_theme in themes else themes[0]
        session.simulation.logs.append('[Input] Dungeon theme: ' + DUNGEON_THEMES[controls.selected_theme].name)
    elif action_name == 'interact':
        if view.event_panel.open_nearby(session.simulation.snapshot()):
            release_manual(host)
            return
        command = interact_nearest(session.simulation.snapshot(), controls.selected_tier, controls.selected_theme, controls.selected_challenge)
        if command:
            session.simulation.commands.submit(command)
        else:
            session.simulation.logs.append('[Input] No nearby object. Approach with the arrow keys.')
    elif action_name in ('target_next', 'target_previous'):
        enemy = controls.combat.cycle(session.simulation.snapshot(), reverse=action_name == 'target_previous' or bool(getattr(event, 'mod', 0) & pygame.KMOD_SHIFT))
        view.presentation.select_target(session.simulation.snapshot(), enemy.id if enemy else None)
        if enemy is None:
            session.simulation.logs.append('[Input] No visible target.')
    elif action_name == 'clear_target':
        controls.combat.selected_id = None
        session.simulation.logs.append('[Input] Target cleared. Ground skills aim along movement / last facing.')
    elif action_name in ('aim_nearer', 'aim_farther'):
        controls.combat.adjust_aim(-1 if action_name == 'aim_nearer' else 1)
        controls.combat.selected_id = None
        session.simulation.logs.append(f'[Input] Facing ground aim: {controls.combat.aim_distance:g} units, limited by skill range. Target cleared.')
    elif action_name in ('focus_minions', 'regroup_minions'):
        submit_player_command(session.simulation, view.presentation, controls.combat.order(session.simulation.snapshot(), action_name))
    elif action_name == 'evade':
        controls.combat.update_movement(controls.game_keys.movement())
        submit_player_command(session.simulation, view.presentation, controls.combat.evade())
    elif action_name == 'use_health_potion':
        session.simulation.commands.submit(gameplay_action('use_health_potion'))
    elif action_name == 'pickup':
        command = pickup_nearest(session.simulation.snapshot())
        if command:
            session.simulation.commands.submit(command)
        else:
            session.simulation.logs.append('[Input] No eligible nearby loot: check range, filters and capacity.')
    elif action_name == 'toggle_log':
        session.show_log = not session.show_log
        if session.application:
            session.application.set_preferences(show_log=session.show_log)
    elif action_name == 'restart':
        if session.simulation.player.hp > 0:
            if session.simulation.world.kind == 'dungeon':
                release_manual(host)
                if session.runtime.state.value == 'Running':
                    session.runtime.pause()
                    session.simulation.logs.append(KEYMAP.hint('[Input] Python paused for town return; {pause_script} to resume.'))
                session.simulation.commands.submit(gameplay_action('return_to_town'))
            else:
                session.simulation.logs.append('[Input] Return to Town is available in a dungeon; restart is available after death.')
            return
        if session.application:
            try:
                session.application.restart()
            except PersistenceError as error:
                session.simulation.logs.append(f'[Load] {error}')
                return
            session.simulation = session.application.simulation
        else:
            session.simulation = factories.simulation(session.args.class_id or 'warrior', session.args.seed or 0, gem_autocast=True)
        scriptfall.bind(session.simulation)
        session.runtime = factories.runtime(session.args.script, session.simulation.logs.append, auto_start=session.automation)
        view.presentation = factories.presentation(session.preferences, audio=not session.args.no_audio)
        controls.combat = ManualCombat()
        release_manual(host)
        frame.accumulator = 0.0
        view.panel = factories.items(open=view.panel.open)
        view.forge = factories.forge()
    elif action_name in ('previous_tier', 'next_tier') and session.simulation.world.kind == 'town':
        if controls.selected_challenge:
            levels = scriptfall.world.available_challenges()
            controls.selected_challenge = levels[max(0, min(len(levels) - 1, levels.index(controls.selected_challenge) + (-1 if action_name == 'previous_tier' else 1)))]
            return
        tiers = session.simulation.snapshot().available_tiers
        index = tiers.index(controls.selected_tier)
        if action_name == 'next_tier' and index == len(tiers) - 1 and controls.selected_tier < max(DUNGEON_TIERS):
            locked = controls.selected_tier + 1
            session.simulation.logs.append(f'[Dungeon] Tier {locked} locked until level {DUNGEON_TIERS[locked].unlock_level}')
        controls.selected_tier = tiers[max(0, min(len(tiers) - 1, index + (-1 if action_name == 'previous_tier' else 1)))]
    elif action_name and action_name.startswith('skill_slot_'):
        slot = int(action_name.rsplit('_', 1)[1]) - 1
        controls.aim_slot = slot
        controls.combat.update_movement(controls.game_keys.movement())
        pointer_aim = None
        if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT or (event.type == pygame.MOUSEBUTTONDOWN and event.button != 1):
            world_transform = transform if view.programming.expanded and not view.programming.detached else view.game_screen.world_transform(view.window.get_size())
            pointer = world_transform.point(getattr(event, 'pos', pygame.mouse.get_pos()))
            if pointer is None or pointer[0] >= VIEWPORT[0] or pointer[1] >= VIEWPORT[1]:
                session.simulation.logs.append('[Input] Aim inside the world, or release Shift for keyboard aim.')
                return
            ox, oy = view.presentation.offset
            pointer_aim = (pointer[0] + ox, pointer[1] + oy)
        command = controls.combat.skill(session.simulation.snapshot(), slot, pointer=pointer_aim)
        if command is None:
            session.simulation.logs.append('[Input] This slot is empty or passive. Open Skills to equip an active skill.')
        submit_player_command(session.simulation, view.presentation, command)
    elif action_name == 'basic_attack':
        command = controls.combat.attack(session.simulation.snapshot())
        if command is None:
            session.simulation.logs.append('[Input] No visible target. Use arrows to approach.')
        submit_player_command(session.simulation, view.presentation, command)


def route_settings(host: HostContext, event, transform):
    session = host.session
    view = host.view
    controls = host.input
    factories = host.factories
    was_open = view.settings.open
    preference_fields = ()
    if session.application:
        session.preferences = session.application.preferences
    if not was_open and event.type == pygame.MOUSEBUTTONDOWN:
        view.settings.open = True
        updated = session.preferences
    else:
        _, updated = view.settings.handle(event, session.preferences, transform)
        preference_fields = view.settings.preference_fields
    if updated != session.preferences or preference_fields:
        old_scale = session.preferences.ui_scale
        old_fullscreen = session.args.fullscreen
        session.preferences = updated
        KEYMAP.configure(session.preferences.control_bindings)
        controls.game_keys.clear()
        session.args.fullscreen = session.preferences.fullscreen
        flags = pygame.FULLSCREEN if session.args.fullscreen else pygame.RESIZABLE
        view.presentation.configure(session.preferences)
        if session.application:
            session.application.set_preferences(presentation=session.preferences, preference_fields=preference_fields)
        if session.args.fullscreen != old_fullscreen or (not session.args.fullscreen and session.preferences.ui_scale != old_scale):
            view.window = pygame.display.set_mode((0, 0) if session.args.fullscreen else factories.window_size(session.preferences.ui_scale), flags)
            view.programming_window.refresh_main()
            view.programming.sync_text_input(reset=True)
    if view.settings.open != was_open:
        view.presentation.audio.play('menu', 'ui')
        release_manual(host)
        if not view.settings.open and controls.menu_settings:
            controls.pause = controls.pause_home
            controls.menu_settings = False


def route_pause(host: HostContext, event, transform):
    session = host.session
    view = host.view
    controls = host.input
    action = controls.pause.handle(event, transform)
    if action in ('Resume', 'Back', 'Skip Tutorial'):
        if controls.pause is controls.pause_home:
            controls.pause = None
        else:
            controls.pause = controls.pause_home
    elif action in ('Programming', 'API Reference'):
        if not view.programming_window.fallback:
            view.programming_window.open(session.simulation, session.application, 'Editor' if action == 'Programming' else 'API')
        else:
            view.programming.activate('programming_window' if action == 'Programming' else 'api_reference', session.runtime, session.simulation, session.application)
        controls.pause = None
    elif action == 'Settings':
        view.settings.open = True
        controls.menu_settings = True
        controls.pause = None
    elif action == 'Controls':
        view.settings.show_controls(session.preferences)
        controls.menu_settings = True
        controls.pause = None
    elif action == 'Learn to Play':
        controls.pause = Menu(action, ('Skip Tutorial',), learn_lines())
    elif action == 'Save' and session.application:
        session.application.save()
    elif action in ('Return to Title', 'Quit'):
        request_exit(host, action)


def route_invalidated(host: HostContext, event, transform):
    session = host.session
    view = host.view
    controls = host.input
    if (view.programming_window.fallback and controls.pause is None and view.programming.captures_keyboard
            and view.programming.handle(coding_event(event, transform, view.programming), session.runtime, session.simulation, session.application)):
        return
    if not controls.game_keys.press(event, movement_enabled=False):
        return
    if event.type == pygame.QUIT:
        request_exit(host, 'Quit')
    elif KEYMAP.action(event) == 'programming_window':
        if view.programming_window.fallback:
            view.programming.activate('programming_window', session.runtime, session.simulation, session.application)
        else:
            view.programming_window.open(session.simulation, session.application)
        controls.pause = None
    elif controls.pause is not None:
        action = controls.pause.handle(event, transform)
        if action in ('Return to Title', 'Quit'):
            request_exit(host, action)
        elif action == 'Programming':
            if view.programming_window.fallback:
                view.programming.editor_visible = view.programming.focused = True
            else:
                view.programming_window.open(session.simulation, session.application)
            controls.pause = None
        elif action == 'Back':
            controls.pause = controls.invalid_menu
    elif KEYMAP.action(event) == 'back':
        controls.pause = controls.invalid_menu
    return


def route_exit_guard(host: HostContext, event, transform):
    view = host.view
    controls = host.input
    if event.type in (pygame.WINDOWFOCUSGAINED, pygame.WINDOWFOCUSLOST):
        identity = getattr(event, 'window', None)
        identity = getattr(identity, 'id', identity)
        view.programming_window.focused_id = identity if event.type == pygame.WINDOWFOCUSGAINED else None
    identity = getattr(event, 'window', None)
    identity = getattr(identity, 'id', identity)
    if identity is None or (view.programming_window.main and identity == view.programming_window.main.id):
        if not controls.game_keys.press(event, movement_enabled=False):
            return
        choice = controls.exit_guard.menu.handle(event, transform)
        action = controls.exit_guard.choose(choice)
        if action:
            finish_exit(host, action)
        elif controls.exit_guard.action is None:
            controls.pause = controls.previous_pause
        else:
            controls.pause = controls.exit_guard.menu
    return


