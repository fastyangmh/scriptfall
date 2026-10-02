"""Explicit mouse decisions; inspecting a nearby event never spends resources."""
import pygame
from scriptfall.game.commands import ChooseDungeonEvent
from scriptfall.ui.input import nearby_object

PANEL = pygame.Rect(8, 30, 344, 90)
ACCEPT = pygame.Rect(16, 94, 205, 20)
LEAVE = pygame.Rect(230, 94, 110, 20)


def nearby_event(state):
    obj = nearby_object(state)
    return obj if obj and obj.kind == 'event' and obj.choices else None


def draw_event_choices(surface, state, font):
    obj = nearby_event(state)
    if obj is None:
        return
    pygame.draw.rect(surface, (29, 20, 36), PANEL)
    pygame.draw.rect(surface, (200, 130, 190), PANEL, 1)
    lines = [obj.name]
    if obj.effect == 'gold_wager':
        lines += [f'Pay {20 * state.dungeon_tier} Gold. 50% win chance.',
                  f'Win: receive {60 * state.dungeon_tier} Gold. Lose: no payout.']
    elif obj.effect == 'blood_altar':
        from math import ceil
        lines += [f'Pay {ceil(state.player.max_hp * .25)} HP; must survive.',
                  '+20% attack for 20s; 2 chest loot rolls.']
    else:
        lines += ['Spawn 3 guardians at this tier / Trial.',
                  'Defeat all: 3 elite loot rolls.']
    for index, line in enumerate(lines):
        surface.blit(font.render(line, False, (235, 218, 233)), (16, 37 + index * 16))
    for rect, (_, label) in zip((ACCEPT, LEAVE), obj.choices):
        pygame.draw.rect(surface, (81, 49, 77), rect)
        surface.blit(font.render(label, False, (255, 237, 221)), (rect.x + 5, rect.y + 4))


def event_click(state, x, y):
    obj = nearby_event(state)
    if obj is None or not PANEL.collidepoint(x, y):
        return False, None
    choice = 'accept' if ACCEPT.collidepoint(x, y) else 'leave' if LEAVE.collidepoint(x, y) else None
    return True, ChooseDungeonEvent(obj.id, choice) if choice else None
