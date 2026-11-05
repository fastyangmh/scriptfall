"""Shared HUD action geometry and manual gem shortcut readiness."""
import pygame
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.navigation import Control


def controls(state):
    rows = [('programming_window', 'Code'), ('settings', 'Settings')]
    result = [Control(action, KEYMAP.label(action) + ' ' + label,
                      pygame.Rect(367, 120 + i * 16, 110, 15))
              for i, (action, label) in enumerate(rows)]
    result += [Control('inventory', KEYMAP.label('inventory') + ' Pack', pygame.Rect(367, 152, 50, 15)),
               Control('build_panel', KEYMAP.label('build_panel') + ' Gems', pygame.Rect(419, 152, 58, 15)),
               Control('use_health_potion', KEYMAP.label('use_health_potion') + ' Potion',
                       pygame.Rect(8, 176, 140, 18) if state.map_kind == 'town' else pygame.Rect(367, 184, 110, 25))]
    result += [Control(f'skill_slot_{i+1}', KEYMAP.label(f'skill_slot_{i+1}'),
                       pygame.Rect(8+i*118, 233, 112, 30)) for i in range(4)]
    result.append(Control('world_info', KEYMAP.label('world_info') + ' World details', pygame.Rect(367, 29, 110, 15)))
    if state.map_kind == 'town':
        result += [Control('previous_tier', KEYMAP.label('previous_tier'), pygame.Rect(367, 168, 23, 15)),
                   Control('next_tier', KEYMAP.label('next_tier'), pygame.Rect(392, 168, 23, 15)),
                   Control('trials', KEYMAP.label('trials') + ' Trial', pygame.Rect(417, 168, 60, 15)),
                   Control('theme', KEYMAP.label('theme') + ' Theme', pygame.Rect(367, 196, 110, 14))]
    return tuple(result)


def slot_status(skill, state):
    if skill is None:
        return 'Empty - bind in Skill gems'
    if skill.category == 'passive':
        return f'Passive R{skill.rank}'
    if not state.player.alive:
        return 'Dead'
    if not skill.unlocked:
        return f'Locked: level {skill.unlock_level}'
    if skill.remaining_cooldown > 1e-9:
        return f'Cooldown {skill.remaining_cooldown:.1f}s'
    if skill.effective_resource_cost is None:
        return skill.preview_reason or 'Unavailable; inspect Skills'
    cost = skill.effective_resource_cost
    return f'Need {cost:g} {state.resource_name}' if state.resource < cost else f'Ready / {cost:g} {state.resource_name}'


def summary(text, font, width):
    """Only summaries elide; Skills exposes the full skill name and description."""
    if font.size(text)[0] <= width:
        return text
    while text and font.size(text + '…')[0] > width:
        text = text[:-1]
    return text + '…'
