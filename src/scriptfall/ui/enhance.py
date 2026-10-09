"""Factual preview hosted by the existing Blacksmith panel."""
from dataclasses import dataclass
import pygame
from scriptfall.ui.navigation import reject_action_repeat
from scriptfall.ui.bindings import KEYMAP
from scriptfall.game.commands import EnhanceItem
from scriptfall.game.enhancement import enhancement_cost, enhanced_base_stats
from scriptfall.game.inventory import ItemError
from scriptfall.ui.items import modifier_label
from scriptfall.ui.navigation import (buttons, cycle_focus, draw_text_view, focus_step, hit, paint_controls, pointer)

@dataclass
class EnhancementPanel:
    index: int = 0
    confirmation: object = None
    focus: str = "items"
    action_index: int = 0
    detail_scroll: int = 0
    error: str = ""

    def controls(self):
        return buttons((("confirm", "Enter CONFIRM" if self.confirmation else "Enter Preview"), ("back", "Esc Cancel" if self.confirmation else "Esc Close")))

    def selectors(self):
        return buttons((("previous", "Previous item"), ("next", "Next item")), y=40, height=18)

    selected_id: str | None = None
    character_id: str | None = None

    def selected(self, state):
        rows = (*state.inventory, *(e.item for e in state.equipment if e.item))
        if self.character_id != state.character_id:
            self.character_id = state.character_id
            self.selected_id = None
            self.confirmation = None
        if self.selected_id is not None:
            for index, item in enumerate(rows):
                if item.id == self.selected_id:
                    self.index = index
                    return item
            self.confirmation = None
            return None
        self.index = max(0, min(self.index, len(rows) - 1))
        item = rows[self.index] if rows else None
        if item:
            self.selected_id = item.id
        return item

    def preview(self, state):
        item = self.selected(state)
        if item is None:
            raise ItemError('Selected item unavailable; use arrows to select again' if self.selected_id is not None else 'No owned equipment')
        cost = enhancement_cost(item)
        next_level = item.enhancement_level + 1
        lines = [f'{item.name} / +{item.enhancement_level} -> +{next_level}', 'Base only; affixes/Set/power unchanged']
        for old, new in zip(item.base_stats, enhanced_base_stats(item.base_id, next_level)):
            lines.append(modifier_label(old) + ' -> ' + modifier_label(new))
        lines += [f'Next step Gold: {cost.gold} / owned {state.gold}']
        for id, quantity in cost.materials:
            if quantity:
                lines.append(f'{id.replace("_", " ")}: {quantity} / owned {dict(state.materials).get(id, 0)}')
        ready = state.gold >= cost.gold and all(dict(state.materials).get(m, 0) >= q for m, q in cost.materials)
        lines.append('Requirements satisfied' if ready else 'Insufficient Gold/materials')
        return EnhanceItem(item.id, state.economy_sequence), lines

    def handle(self, event, state, submit, transform=None):
        if reject_action_repeat(event):
            return True
        if focus_step(event):
            self.focus = cycle_focus(self.focus, ('items', 'details', 'actions'), focus_step(event))
            return True
        point = pointer(event, transform)
        action = KEYMAP.action(event, 'enhance') if event.type == pygame.KEYDOWN else None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            control = hit((*self.controls(), *self.selectors()), point)
            if not control:
                return True
            action = control.action
            self.focus = 'actions' if control in self.controls() else 'items'
            if self.focus == 'actions': self.action_index = self.controls().index(control)
        if event.type == pygame.MOUSEWHEEL:
            if point is not None and pygame.Rect(10, 64, 460, 170).collidepoint(point):
                self.detail_scroll = max(0, self.detail_scroll-event.y)
            return True
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN) or self.focus == 'details' and event.key in (pygame.K_UP, pygame.K_DOWN):
                self.detail_scroll = max(0, self.detail_scroll+(-5 if event.key in (pygame.K_PAGEUP, pygame.K_UP) else 5))
                return True
            if self.focus == 'actions' and event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
                self.action_index = (self.action_index+1) % 2
                return True
            if self.focus == 'actions' and event.key == pygame.K_RETURN:
                action = self.controls()[self.action_index].action
            if KEYMAP.matches(event, 'back'):
                action = 'back'
        if action in ('previous', 'next'):
            self.selected(state)
            self.selected_id = None
            self.index += -1 if action == 'previous' else 1
            self.confirmation = None
            self.detail_scroll = 0
        elif action == 'back':
            self.confirmation = None
        elif action == 'confirm':
            try:
                command, _ = self.preview(state)
                if self.confirmation == command:
                    submit(command)
                    self.confirmation = None
                else:
                    self.confirmation = command
                self.error = ''
            except ItemError as error:
                self.confirmation = None
                self.error = str(error)
        return True

    def draw(self, surface, state, font):
        surface.fill((20, 22, 30))
        surface.blit(font.render(f'Enhance (+5) / {state.gold} Gold / Tab focus: {self.focus}', False, (231, 202, 145)), (12, 25))
        paint_controls(surface, font, self.selectors())
        try:
            _, lines = self.preview(state)
        except ItemError as error:
            item = self.selected(state)
            lines = [item.name if item else '', str(error)]
        if self.error:
            lines.append(self.error)
        if self.confirmation:
            lines.insert(0, 'CONFIRM listed Gold/material cost for one enhancement step.')
        self.detail_scroll = draw_text_view(surface, font, pygame.Rect(10, 64, 460, 170), lines, self.detail_scroll)
        paint_controls(surface, font, self.controls(), selected=self.controls()[self.action_index].action if self.focus == 'actions' else None)
