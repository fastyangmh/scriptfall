"""Complete HUD facts extracted without drawing, commands or state mutation.

The game screen places these immutable sections outside the world viewport.
Long names and messages are returned in full; wrapping/scrolling belongs to the
screen. Presentation is only read, including transient input/run feedback.
"""
from dataclasses import dataclass

from scriptfall.game.classes import CLASSES
from scriptfall.game.dungeon.themes import DUNGEON_THEMES
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.input import interaction_prompt, nearby_object, target_candidates
from scriptfall.ui.hud import slot_status


@dataclass(frozen=True)
class InfoSection:
    id: str
    title: str
    lines: tuple[str, ...]


def _recent(state, tick, duration):
    return 0 <= state.tick-tick < duration


def class_status_lines(state, keymap=KEYMAP):
    """Nine-class factual state; no inferred damage or hidden target identity."""
    lines = [f'{state.class_name} / {state.resource_name} {state.resource:g}/{state.max_resource:g}',
             f'{state.primary_stat.title()} primary / resource regeneration {state.stats.resource_regeneration:g}/s']
    if state.max_combo_points:
        lines.append(f'Combo Points {state.combo_points}/{state.max_combo_points}')
    if state.max_flow:
        lines.append(f'Flow {state.flow}/{state.max_flow} / {state.flow_remaining:.1f}s remaining')
    if state.class_id == 'summoner':
        guards = sum(minion.type == 'guard' for minion in state.minions)
        spirits = sum(minion.type == 'spirit' for minion in state.minions)
        lines += [f'Minions {len(state.minions)}/{state.minion_cap} / Guards {guards}/{state.minion_type_cap} / Spirits {spirits}/{state.minion_type_cap}',
                  'Order: '+state.minion_order,
                  keymap.hint('{focus_minions}: focus selected target / {regroup_minions}: regroup')]
        focus = next((e for e in state.enemies if e.id == state.minion_focus and e.alive), None)
        if focus: lines.append('Minion focus: '+focus.name)
    elif state.class_id == 'assassin':
        mark = state.mark
        if mark:
            lines.append(f'Mark ready {mark.ready_remaining:.1f}s / bonus +{mark.bonus:.0%}' if mark.ready else f'Mark preparing {mark.preparation_remaining:.1f}s')
            target = next((enemy for enemy in state.enemies if enemy.id == mark.target_id and enemy.alive), None)
            lines.append('Marked target: '+target.name if target else 'Marked target is not currently visible')
        else:
            lines.append('Mark: none')
    elif state.class_id == 'barbarian':
        burst = next((skill for skill in state.skill_catalog if skill.id == 'berserk'), None)
        if burst and burst.active_remaining:
            lines.append(f'Berserk active {burst.active_remaining:.1f}s / attack power +25% / incoming damage +20%')
        elif burst and burst.recovery_remaining:
            lines.append(f'Berserk recovery {burst.recovery_remaining:.1f}s')
        elif burst and burst.learned and burst.equipped and burst.unlocked and burst.effective_resource_cost is not None and state.resource >= burst.effective_resource_cost:
            lines.append('Berserk ready' if burst.remaining_cooldown <= 0 else f'Berserk cooldown {burst.remaining_cooldown:.1f}s')
        else:
            lines.append('Berserk: inspect Skills requirements')
    elif state.class_id == 'knight':
        guard = next((effect for effect in state.player.effects if effect.id == 'shield_guard'), None)
        zone = next((effect for effect in state.player.effects if effect.id == 'sanctuary'), None)
        cooldown = next((skill.remaining_cooldown for skill in state.skill_catalog if skill.id == 'shield_guard'), 0)
        lines.append(f'Guard active {guard.remaining:.1f}s / physical / frontal 120 degrees' if guard else f'Guard physical / frontal 120 degrees / cooldown {cooldown:.1f}s')
        if zone: lines.append(f'Sanctuary {zone.remaining:.1f}s / radius {zone.radius:g}')
    if state.traps:
        lines.append(f'Placed traps: {len(state.traps)}')
    definition = CLASSES.get(state.class_id)
    if definition and definition.description:
        lines.append(definition.description)
    return tuple(lines)


def combat_status_lines(state):
    """At most three short live facts; extended explanations stay scrollable."""
    if state.class_id == 'assassin':
        mark = state.mark
        return ((f'Mark ready {mark.ready_remaining:.1f}s / +{mark.bonus:.0%}' if mark.ready else
                 f'Mark preparing {mark.preparation_remaining:.1f}s'),) if mark else ('Mark: none',)
    if state.class_id == 'summoner':
        guards = sum(minion.type == 'guard' for minion in state.minions)
        spirits = sum(minion.type == 'spirit' for minion in state.minions)
        return (f'Minions {len(state.minions)}/{state.minion_cap} / G {guards} / S {spirits}',
                'Order: '+state.minion_order)
    if state.class_id == 'barbarian':
        burst = next((skill for skill in state.skill_catalog if skill.id == 'berserk'), None)
        if burst and burst.active_remaining:
            return (f'Berserk active {burst.active_remaining:.1f}s', 'AP +25% / incoming +20%')
        if burst and burst.recovery_remaining:
            return (f'Berserk recovery {burst.recovery_remaining:.1f}s',)
        return (class_status_lines(state)[2],)
    if state.class_id == 'knight':
        guard = next((effect for effect in state.player.effects if effect.id == 'shield_guard'), None)
        zone = next((effect for effect in state.player.effects if effect.id == 'sanctuary'), None)
        cooldown = next((skill.remaining_cooldown for skill in state.skill_catalog if skill.id == 'shield_guard'), 0)
        return (f'Guard active {guard.remaining:.1f}s' if guard else f'Guard cooldown {cooldown:.1f}s',
                'Physical / frontal 120 degrees') + ((f'Sanctuary {zone.remaining:.1f}s',) if zone else ())
    if state.max_flow:
        return (f'Flow {state.flow}/{state.max_flow} / {state.flow_remaining:.1f}s',)
    if state.max_combo_points:
        return (f'Combo Points {state.combo_points}/{state.max_combo_points}',)
    return (state.class_name,)


def evade_lines(state, keymap=KEYMAP):
    evade = state.evade
    lines = [f'[{keymap.label("evade")}] Evade {evade.charges}/{evade.max_charges} / {evade.status}']
    if evade.next_charge_seconds:
        lines.append(f'Next charge in {evade.next_charge_seconds:.1f}s')
    if evade.active:
        lines.append('Evade window active')
    return tuple(lines)


def interaction_line(state, keymap=KEYMAP):
    return interaction_prompt(state, keymap)


def target_lines(state, target_id=None, keymap=KEYMAP):
    target = next((enemy for enemy in target_candidates(state) if enemy.id == target_id), None)
    if target is None:
        return (keymap.hint('No target / {target_next} selects a visible target'),)
    lines = [target.name, f'Level {target.level} / HP {target.hp:g}/{target.max_hp:g}']
    modifiers = target.elite_modifiers or ((target.elite,) if target.elite else ())
    if modifiers: lines.append('Elite: '+', '.join(modifiers))
    lines.extend(effect.id.replace('_', ' ')+f' {effect.remaining:.1f}s' for effect in target.effects)
    from scriptfall.ui.encounter_briefing import enemy_advice
    lines.extend(enemy_advice(target.monster_id))
    return tuple(lines)


def objective_lines(state):
    objective = state.objective
    if objective is None:
        return ()
    return (f'{objective.name} {objective.progress}/{objective.required}'+(' / Complete' if objective.completed else ''),
            objective.requirement, objective.next_action)


def feedback_lines(state, presentation=None, logs=(), show_log=False):
    """Full recent errors and input feedback, newest first, without consuming it."""
    result = []
    if presentation is not None:
        failure = getattr(presentation, 'failure', None)
        if failure and _recent(state, failure[0], 600): result.extend(failure[1])
        feedback = getattr(presentation, 'input_feedback', None)
        if feedback and _recent(state, feedback[0], 240): result.append(str(feedback[1]))
    if state.level_notice:
        result.append(state.level_notice)
    for event in reversed(state.events):
        if _recent(state, event.tick, 180) and (event.type.endswith('_rejected') or event.type in ('evade_dodged', 'mark_expired', 'mark_consumed')):
            result.append(str(event.data.get('message', 'Dodged' if event.type == 'evade_dodged' else event.type.replace('_', ' '))))
    if presentation is not None:
        for tick, message in reversed(tuple(getattr(presentation, 'notices', ()))):
            if _recent(state, tick, 120): result.append(str(message))
    if show_log:
        result.extend(str(message) for message in reversed(tuple(logs)[-12:]))
    # Deduplicate repeated event/log copies without truncating any message.
    return tuple(dict.fromkeys(result))


def info_sections(state, presentation=None, logs=(), show_log=False, *, selected_tier=1,
                  selected_theme=None, selected_challenge=0, trial_rules=(), keymap=KEYMAP):
    """Read every former world-overlay fact into independently scrollable groups.

    Trial preview rules must be supplied by the caller; this helper never rolls
    rules or consumes any random stream. ``logs`` is a detached iterable of
    strings from the host, since logs are deliberately absent from Snapshot.
    """
    sections = []
    feedback = feedback_lines(state, presentation, logs, show_log)
    if feedback: sections.append(InfoSection('feedback', 'Feedback', feedback))
    if not state.player.alive:
        sections.append(InfoSection('death', 'Death', (keymap.hint('YOU DIED / {restart} restarts'),)))
    elif state.map_kind == 'dungeon':
        sections.append(InfoSection('return_to_town', 'Return to Town',
            (keymap.hint('{restart} returns to town from anywhere in the dungeon.'),
             'Retreat keeps earned XP and items; it does not complete the dungeon.',
             'Uncollected loot is lost. Use the active exit to claim completion rewards.')))
    elif not state.enemies and state.map_kind == 'training':
        sections.append(InfoSection('training_clear', 'Room cleared', ('Collect the remaining loot.',)))
    target_id = getattr(presentation, 'target_id', None) if presentation is not None else None
    sections.append(InfoSection('target', 'Selected target', target_lines(state, target_id, keymap)))
    bosses = tuple(enemy for enemy in state.enemies if enemy.is_boss and enemy.alive)
    if bosses:
        lines = []
        for boss in bosses:
            lines += [boss.name+(' / PHASE 2' if any(effect.id == 'boss_phase_2' for effect in boss.effects) else ' / ENGAGED'),
                      f'HP {boss.hp:g}/{boss.max_hp:g}']
        sections.append(InfoSection('boss', 'Boss', tuple(lines)))
    if state.hazards:
        sections.append(InfoSection('hazards', 'Active hazards', tuple(f'{hazard.label} / {hazard.remaining:.1f}s / radius {hazard.radius:g} / {hazard.damage_type}' for hazard in state.hazards)))
    objectives = objective_lines(state)
    if objectives: sections.append(InfoSection('objective', 'Objective', objectives))
    interaction = interaction_line(state, keymap)
    obj = nearby_object(state)
    if interaction or obj:
        lines = [interaction] if interaction else []
        if obj and obj.description: lines.append(obj.description)
        if obj and obj.kind == 'event':
            lines += [f'Event state: {obj.state}'+(f' / wave {obj.wave}' if obj.wave else ''),
                      ' / '.join(label for _, label in obj.choices) if obj.choices else 'No pending choice.']
        if obj and obj.id == 'town:dummy': lines.append('Immortal / no XP, loot or Gold / attack to measure')
        sections.append(InfoSection('interaction', 'Nearby interaction', tuple(lines)))
    sections.append(InfoSection('class', 'Class status', class_status_lines(state, keymap)))
    sections.append(InfoSection('evade', 'Evade', evade_lines(state, keymap)))
    if state.player.effects:
        sections.append(InfoSection('effects', 'Active effects', tuple(effect.id.removeprefix('power:').replace('_', ' ')+f' / {effect.remaining:.1f}s' for effect in state.player.effects)))
    sections.append(InfoSection('inventory', 'Gold and supplies',
        (f'Gold {state.gold}', f'Inventory {len(state.inventory)}/{state.inventory_capacity}',
         'Show ground labels: '+('on' if presentation is None or getattr(presentation, 'show_loot', True) else 'off'),
         'Auto-Loot: '+('on' if state.auto_loot_enabled else 'off'))+
        ((state.auto_loot_status,) if state.auto_loot_status else ())))
    context = [state.map_name, f'Level {state.progression.level} / XP {state.progression.xp}/{state.progression.xp_required}']
    if state.paragon.level or not state.progression.xp_required:
        context.append(f'Paragon {state.paragon.level}/20'+(' / MAX' if state.paragon.capped else f' / XP {state.paragon.xp}/{state.paragon.xp_required}'))
    if state.map_kind == 'town':
        context.append(f'Selected Trial {selected_challenge}' if selected_challenge else f'Selected tier {selected_tier}')
        theme = DUNGEON_THEMES.get(selected_theme)
        if theme: context.append('Selected theme: '+theme.name)
    elif state.current_challenge:
        context.append(f'Trial {state.current_challenge}')
    elif state.dungeon_tier:
        context.append(f'Tier {state.dungeon_tier}')
    sections.append(InfoSection('location', 'Location and progression', tuple(context)))
    if state.map_kind == 'town':
        sections.insert(0, InfoSection('journey', 'Journey',
            (state.journey.next_action,
             f'{state.journey.completed_chapters}/{len(state.journey.chapters)} chapters complete',
             keymap.hint('{world_info} > Journey: chapter goals and story.'))))
        from scriptfall.ui.encounter_briefing import expedition_briefing
        briefing = expedition_briefing(selected_theme)
        if briefing:
            sections.append(InfoSection('briefing', 'Expedition briefing', briefing))
    rules = tuple(trial_rules) if state.map_kind == 'town' and selected_challenge else state.mutators
    if rules:
        lines = [f'Challenge {state.mutator_challenge} / combat XP x{state.mutator_reward_percent/100:g}'] if state.map_kind != 'town' else ['Selected Trial rule preview']
        for rule in rules:
            if hasattr(rule, 'description'):
                lines.extend((str(getattr(rule, 'name', rule)), str(rule.description)))
            else:
                lines.append(str(rule))
        sections.append(InfoSection('rules', 'Dungeon rules', tuple(lines)))
    if state.training.duration or state.training.active:
        measurement = state.training
        sections.append(InfoSection('training', 'Training measurement',
            (f'{measurement.damage:g} damage / {measurement.hits} hits / {measurement.criticals} criticals',
             f'{measurement.duration:.2f}s / {measurement.dps:.2f} DPS / '+('active' if measurement.active else 'complete'))))
    catalog = {skill.id: skill for skill in state.skill_catalog}
    lines = []
    for index, id in enumerate(state.skill_slots):
        skill = catalog.get(id)
        lines.append(f'Slot {index+1} [{keymap.label(f"skill_slot_{index+1}")}] / '+
                     (f'{skill.name} / rank {skill.rank}' if skill else 'Empty'))
        lines.append(slot_status(skill, state))
    sections.append(InfoSection('skills', 'Manual skill shortcuts', tuple(lines)))
    return tuple(sections)
