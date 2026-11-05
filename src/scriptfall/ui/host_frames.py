"""Fixed-step simulation scheduling and post-command frame presentation."""
import pygame
from scriptfall.game.commands import Stop
from scriptfall.game.simulation import STEP, Simulation
from scriptfall.game.seeds import seed_for_run
from scriptfall.game.models import Snapshot
from scriptfall.ui.input import movement, nearby_object, interaction_prompt
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.items import ItemPanel
from scriptfall.ui.dungeon_events import draw_event_choices
from scriptfall.ui.world import VIEWPORT, draw_minimap, draw_world
from scriptfall.ui.display import DisplayTransform
from scriptfall.game.dungeon.themes import DEFAULT_THEME, DUNGEON_THEMES
from scriptfall.ui.hud import controls as hud_controls, slot_status, summary
from scriptfall.ui.navigation import paint_controls, wrapped_lines
from scriptfall.ui.host_state import HostContext
from scriptfall.ui.host_input import input_owner, overlay_paused, release_manual, sync_invalidation


POTION_HUD_Y = (184, 197)

def draw_keyboard_aim(surface, state, presentation, combat, slot, font):
    """Preview the exact keyboard ground point for a labelled equipped slot."""
    if combat.selected_id is not None:
        return
    ground = [skill for skill in state.skills if skill.slot is not None and skill.category == 'active'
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
        rolled = select(seed_for_run(simulation.seed, simulation.world.run), 7, selected_challenge)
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
            text('Bind in Skill gems', x+4, y+16, (150, 154, 163))
            continue
        pygame.draw.rect(surface, (38, 40, 51), (x, y, 112, 30))
        color = (206, 209, 194) if skill.unlocked else (115, 117, 130)
        if presentation and skill.category == 'active':
            surface.blit(presentation.assets.sprite('icon_' + skill.id), (x + 2, y + 3))
        slot_number = KEYMAP.label(f'skill_slot_{index+1}')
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


def prepare_frame(host: HostContext):
    session = host.session
    view = host.view
    controls = host.input
    frame = host.frame
    sync_invalidation(host)
    view.forge.sync_events(session.simulation.world.kind, session.simulation.events.views())
    if view.forge.open:
        view.panel.open = view.builds.open = False
    frame.accumulator += min(view.clock.tick(60) / 1000, 0.25)
    session.simulation.configure_loot(session.preferences)
    if session.application and session.preferences != session.application.preferences:
        session.preferences = session.application.preferences
        view.presentation.configure(session.preferences)
    transform = DisplayTransform(view.surface.get_size(), view.window.get_size())
    view.programming.sync_text_input(external_active=(view.builds.naming or (view.panel.open and view.panel.organization.searching) or view.forge.searching) and view.programming_window.game_focused and controls.pause is None and not view.settings.open and controls.exit_guard.action is None, suspended=(controls.pause is not None or view.settings.open or view.forge.open or view.builds.open or not view.programming_window.game_focused) if view.programming_window.fallback else not view.programming.focused)
    return transform


def advance_frame(host: HostContext):
    session = host.session
    view = host.view
    controls = host.input
    frame = host.frame
    owner = input_owner(view.panel, view.forge, view.builds, view.settings, controls.pause, view.programming, view.programming_window, view.event_panel, view.info, view.workspace)
    if owner != controls.last_owner:
        release_manual(host)
    controls.last_owner = owner
    command = controls.game_keys.movement()
    controls.combat.update_movement(command)
    if controls.pause is not None or view.panel.open or view.forge.open or view.builds.open or view.programming.captures_keyboard or view.settings.open or view.event_panel.open or view.info.open or not view.programming_window.game_focused:
        controls.game_keys.held.clear()
        command = movement(False, False, False, False)
    moving = bool(command.dx or command.dy)
    if pygame.key.get_mods() & (pygame.KMOD_CTRL | pygame.KMOD_GUI | pygame.KMOD_ALT):
        moving = False
    overlays_paused = overlay_paused(view.panel, view.forge, view.builds, view.settings, controls.pause, controls.menu_settings, view.info)
    if overlays_paused or not session.running or (session.application and session.application.invalidated):
        frame.accumulator = 0.0
        if session.running:
            if session.application:
                session.application.flush_management()
            else:
                session.simulation.flush_management()
        view.programming.step_requested = False
    elif view.programming.simulation_paused:
        frame.accumulator = STEP if view.programming.step_requested else 0.0
        view.programming.step_requested = False
    manual_tick = bool(session.simulation.commands.pending())
    while frame.accumulator >= STEP:
        # A manual edge owns this tick; held arrows keep control until release.
        # The runtime remains Running and resumes at its next scheduled callback.
        if not moving and not manual_tick and (session.simulation.ticks % 6 == 0 or view.programming.simulation_paused):
            session.runtime.update(session.simulation.ticks)
        # Held keys take precedence over automation for this tick.
        if moving:
            session.simulation.commands.submit(command)
        elif controls.was_moving:
            session.simulation.commands.submit(Stop())
        controls.was_moving = moving
        session.simulation.script_controls_combat = session.runtime.state.value in ('Running', 'Error')
        if session.application:
            session.application.tick()
        else:
            session.simulation.tick()
        frame.accumulator -= STEP
        manual_tick = False
        if session.application and session.application.invalidated:
            sync_invalidation(host)
            break
    sync_invalidation(host)
    overlays_paused = overlay_paused(view.panel, view.forge, view.builds, view.settings, controls.pause, controls.menu_settings, view.info)
    return overlays_paused


def render_frame(host: HostContext, overlays_paused):
    session = host.session
    view = host.view
    controls = host.input
    frame = host.frame
    if view.surface.get_size() != view.programming.size:
        view.surface = pygame.Surface(view.programming.size)
        # A page/editor transition must not resize the user's window.
        view.programming.sync_text_input(external_active=(view.builds.naming or (view.panel.open and view.panel.organization.searching) or view.forge.searching) and view.programming_window.game_focused and controls.pause is None and not view.settings.open, suspended=controls.pause is not None or view.settings.open or view.forge.open or view.builds.open, reset=True)
    session.automation = session.runtime.state.value == 'Running'
    # Share detached state only after this frame's commands and ticks finish.
    state = session.simulation.snapshot()
    view.presentation.update(state, overlays_paused or view.programming.simulation_paused)
    controls.combat.reconcile(state)
    view.presentation.select_target(state, controls.combat.selected_id)
    feedback = session.simulation.logs[-1] if session.simulation.logs else None
    if feedback != frame.last_feedback and feedback and (feedback.startswith(('[Input]', '[Controls]', '[Dungeon]', '[Trials]')) or 'rejected' in feedback.lower()):
        view.presentation.input_feedback = (state.tick, feedback)
    frame.last_feedback = feedback
    trial_rules = ()
    if state.map_kind == 'town' and controls.selected_challenge:
        from scriptfall.game.dungeon.mutators import select, views
        trial_rules = views(select(seed_for_run(session.simulation.seed, session.simulation.world.run), 7, controls.selected_challenge))
    if view.workspace.active(view.panel, view.builds) and not view.settings.open and controls.pause is None:
        visible = view.workspace.draw(state, view.panel, view.builds, view.font)
    elif not (overlays_paused or view.event_panel.open or (view.programming.expanded and not view.programming.detached)):
        visible = view.game_screen.draw(state, view.presentation, runtime_state=str(session.runtime.state),
            logs=session.simulation.logs, show_log=session.show_log, selected_tier=controls.selected_tier,
            selected_theme=controls.selected_theme, selected_challenge=controls.selected_challenge,
            trial_rules=trial_rules, combat=controls.combat, aim_slot=controls.aim_slot,
            pending_save=bool(session.application and session.application.pending_save),
            simulation_paused=view.programming.simulation_paused)
    else:
        draw(view.surface, session.simulation, view.font, session.automation, session.show_log, None, controls.selected_tier, controls.selected_theme, view.presentation, controls.selected_challenge, state=state)
        if not overlays_paused and not view.programming.captures_keyboard and not view.event_panel.open:
            draw_keyboard_aim(view.surface, state, view.presentation, controls.combat, controls.aim_slot, view.font)
        if session.application and session.application.pending_save:
            view.surface.blit(view.font.render('Save pending; retrying', False, (255, 220, 90)), (12, 28))
        if session.simulation.world.kind == 'town' and not view.panel.open and not view.forge.open and not view.builds.open:
            pygame.draw.rect(view.surface, (20, 22, 30), (8, 176, 350, 18))
            view.surface.blit(view.font.render(f'{KEYMAP.label("use_health_potion")} Potion {session.simulation.consumables.quantities["health_potion"]} / {session.simulation.economy.wallet.gold} Gold', False, (231, 202, 145)), (8, 180))
            result = session.simulation.training.view
            if result.duration:
                view.surface.blit(view.font.render(f'Dummy {result.damage:.1f} dmg {result.hits} hits {result.criticals} crit {result.duration:.1f}s {result.dps:.1f} DPS', False, (231, 202, 145)), (8, 164))
        if view.forge.open:
            view.forge.draw(view.surface, state, view.font)
        view.event_panel.draw(view.surface, state, view.font)
        # The host draws the shared HUD controls once; duplicate text beneath
        # the buttons leaks through gaps when the canvas is enlarged.
        view.programming.draw(view.surface, session.simulation, session.runtime, view.code_font, hud_font=view.font, gameplay_hud=False)
        if not overlays_paused and not view.programming.captures_keyboard:
            paint_controls(view.surface, view.font, tuple(control for control in hud_controls(state)
                if control.action in ('programming_window', 'settings', 'inventory', 'build_panel', 'world_info', 'previous_tier', 'next_tier', 'trials', 'theme')))
            view.surface.blit(view.font.render(KEYMAP.label('run_script') + ' Run / ' + str(session.runtime.state), False, (245, 205, 110)), (370, 107))
            if controls.combat.selected_id is None and not any(e.is_boss and e.alive for e in state.enemies):
                view.surface.blit(view.font.render(KEYMAP.hint('{target_next}: target / arrows: move'), False, (200, 218, 224)), (8, 70))
        if overlays_paused and controls.pause is None:
            paused_label = view.font.render('PAUSED', False, (245, 220, 160))
            view.surface.blit(paused_label, paused_label.get_rect(topright=(view.surface.get_width()-10, 3)))
        if view.info.open:
            view.info.draw(view.surface, state, view.font, controls.combat.selected_id,
                additional_lines=view.game_screen.information(state, view.presentation, session.simulation.logs, session.show_log,
                    selected_tier=controls.selected_tier, selected_theme=controls.selected_theme,
                    selected_challenge=controls.selected_challenge, trial_rules=trial_rules))
        if view.settings.open:
            view.settings.draw(view.surface, view.font, session.preferences)
        if controls.pause is not None:
            controls.pause.draw(view.surface, view.font)
        visible = view.surface
    gem_editor_visible = (view.builds.open and view.builds.tab_index == 0 and not view.workspace.gems.mastery
                          and not view.settings.open and controls.pause is None)
    DisplayTransform(visible.get_size(), view.window.get_size()).draw(visible, view.window, text_canvas=gem_editor_visible)
    pygame.display.flip()
    view.programming_window.draw(session.simulation, session.runtime, view.detached_font)


