"""Explicit mouse decisions; inspecting a nearby event never spends resources."""
import pygame
from dataclasses import dataclass
from scriptfall.game.commands import ChooseDungeonEvent
from scriptfall.ui.input import nearby_object
from scriptfall.ui.navigation import buttons, focus_step, hit, paint_controls, pointer

PANEL = pygame.Rect(8, 30, 344, 108)
ACCEPT = pygame.Rect(16, 94, 205, 20)
LEAVE = pygame.Rect(230, 94, 110, 20)


def choice_label(choice, label):
    return 'Decline this run' if choice == 'leave' else label


def nearby_event(state, *, include_status=False):
    obj = nearby_object(state)
    return obj if obj and obj.kind == 'event' and (obj.choices or
        include_status and obj.effect in ('elite_hunt', 'trial_chamber')) else None


def draw_event_choices(surface, state, font):
    obj = nearby_event(state, include_status=True)
    if obj is None:
        return
    pygame.draw.rect(surface, (29, 20, 36), PANEL)
    pygame.draw.rect(surface, (200, 130, 190), PANEL, 1)
    lines = [obj.name]
    if not obj.choices:
        lines += [f'State: {obj.state}' + (f' / wave {obj.wave} of 2' if obj.effect == 'trial_chamber' and obj.wave else ''),
                  'Reward released on ground.' if obj.state == 'completed' else
                  'No completion reward.' if obj.state in ('failed', 'expired') else 'Defeat required enemies to finish.']
        for index, line in enumerate(lines):
            surface.blit(font.render(line, False, (235, 218, 233)), (16, 37 + index * 16))
        return
    if obj.effect == 'gold_wager':
        lines += [f'Pay {20 * state.dungeon_tier} Gold. 50% win chance.',
                  f'Win: receive {60 * state.dungeon_tier} Gold. Lose: no payout.']
    elif obj.effect == 'blood_altar':
        from math import ceil
        lines += [f'Pay {ceil(state.player.max_hp * .25)} HP; must survive.',
                  '+20% attack for 20s; 2 chest loot rolls.']
    elif obj.effect == 'elite_hunt':
        lines += ['Optional: armored frontline + ranged pressure.',
                  'Clear both: 10 Gold/tier + 2 elite rolls.']
    elif obj.effect == 'trial_chamber':
        lines += ['Optional: 2 waves of 2; leaving room fails.',
                  'Clear all: 10 Gold/tier + 3 elite rolls.']
    else:
        lines += ['Spawn 3 guardians at this tier / Trial.',
                  'Defeat all: 3 elite loot rolls.']
    for index, line in enumerate(lines):
        surface.blit(font.render(line, False, (235, 218, 233)), (16, 37 + index * 16))
    for rect, (choice, label) in zip((ACCEPT, LEAVE), obj.choices):
        pygame.draw.rect(surface, (81, 49, 77), rect)
        surface.blit(font.render(choice_label(choice, label), False, (255, 237, 221)), (rect.x + 5, rect.y + 4))
    surface.blit(font.render('Decline spends this event; Close keeps it.', False, (255, 221, 166)), (16, 118))


def event_click(state, x, y):
    obj = nearby_event(state, include_status=True)
    if obj is None or not PANEL.collidepoint(x, y):
        return False, None
    if not obj.choices:
        return True, None
    choice = 'accept' if ACCEPT.collidepoint(x, y) else 'leave' if LEAVE.collidepoint(x, y) else None
    return True, ChooseDungeonEvent(obj.id, choice) if choice else None


@dataclass
class DungeonEventPanel:
    """Live, explicit event decisions opened by the ordinary Interact action.

    The host routes this owner before gameplay and clears held manual movement
    on open/close. Simulation and Python retain their existing live contract.
    """
    open: bool = False
    object_id: str | None = None
    selected: int = 0

    def open_nearby(self, state):
        obj = nearby_event(state)
        if obj is None:
            return False
        self.open, self.object_id, self.selected = True, obj.id, 0
        return True

    def current(self, state):
        obj = nearby_event(state)
        if obj is None or obj.id != self.object_id:
            self.open = False
            self.object_id = None
            return None
        return obj

    def controls(self, obj):
        return buttons(tuple((choice, choice_label(choice, label)) for choice, label in obj.choices)+(('back', 'Esc Close'),),
                       y=137, left=8, width=344, height=20)

    def handle(self, event, state, submit, transform=None):
        if not self.open:
            return False
        obj = self.current(state)
        if obj is None:
            return True
        if event.type == pygame.KEYDOWN and getattr(event, 'repeat', False):
            return True
        controls = self.controls(obj)
        action = None
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                action = 'back'
            elif event.key in (pygame.K_UP, pygame.K_LEFT, pygame.K_DOWN, pygame.K_RIGHT) or focus_step(event):
                step = focus_step(event) or (-1 if event.key in (pygame.K_UP, pygame.K_LEFT) else 1)
                self.selected = (self.selected+step) % len(controls)
            elif event.key == pygame.K_RETURN:
                action = controls[self.selected].action
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            point = pointer(event, transform)
            control = hit(controls, point)
            if control:
                self.selected = controls.index(control)
                action = control.action
        if action:
            if action != 'back':
                submit(ChooseDungeonEvent(obj.id, action))
            self.open = False
            self.object_id = None
        return True

    def draw(self, surface, state, font):
        if not self.open:
            return
        obj = self.current(state)
        if obj is None:
            return
        draw_event_choices(surface, state, font)
        pygame.draw.rect(surface, (29, 20, 36), (8, 94, 344, 64))
        surface.blit(font.render('LIVE / arrows or Tab select / Enter choose', False, (255, 221, 166)), (16, 98))
        surface.blit(font.render('Close keeps this event; decline spends it.', False, (255, 221, 166)), (16, 116))
        controls = self.controls(obj)
        self.selected %= len(controls)
        paint_controls(surface, font, controls, selected=controls[self.selected].action)
