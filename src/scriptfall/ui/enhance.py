"""Factual preview hosted by the existing Blacksmith panel."""
from dataclasses import dataclass
import pygame
from scriptfall.ui.bindings import KEYMAP
from scriptfall.game.commands import EnhanceItem
from scriptfall.game.enhancement import enhancement_cost, enhanced_base_stats
from scriptfall.game.inventory import ItemError
from scriptfall.ui.items import modifier_label

@dataclass
class EnhancementPanel:
    index: int = 0
    confirmation: object = None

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
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            point = transform.point(event.pos) if transform else event.pos
            if point is None:
                return
            x, y = point
            key = KEYMAP.key('previous', 'enhance') if y < 64 and x < 240 else KEYMAP.key('next', 'enhance') if y < 64 else KEYMAP.key('confirm', 'enhance') if y >= 240 else None
            if key is None:
                return
            event = pygame.event.Event(pygame.KEYDOWN, key=key)
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (KEYMAP.key('previous', 'enhance'), KEYMAP.key('next', 'enhance')):
            self.selected(state)
            self.selected_id = None
            self.index += -1 if event.key == KEYMAP.key('previous', 'enhance') else 1
            self.confirmation = None
        elif event.key == KEYMAP.key('confirm', 'enhance'):
            try:
                command, _ = self.preview(state)
                if self.confirmation == command:
                    submit(command)
                    self.confirmation = None
                else:
                    self.confirmation = command
            except ItemError:
                self.confirmation = None

    def draw(self, surface, state, font):
        pygame.draw.rect(surface, (20, 22, 30), (0, 0, 480, 270))
        lines = []
        surface.blit(font.render(f'Blacksmith / Enhance (+5) / {state.gold} Gold', False, (231, 202, 145)), (12, 16))
        for x, label in ((12, KEYMAP.hint('{previous} previous', 'enhance')), (252, KEYMAP.hint('{next} next', 'enhance'))):
            surface.blit(font.render(label, False, (231, 202, 145)), (x, 42))
        try:
            _, preview = self.preview(state)
            lines += preview
        except ItemError as error:
            item = self.selected(state)
            lines += [item.name if item else '', str(error)]
        for index, line in enumerate(lines):
            surface.blit(font.render(line, False, (231, 202, 145)), (12, 64 + index * 19))
        surface.blit(font.render(KEYMAP.hint('{forge} Forge', 'blacksmith'), False, (231, 202, 145)), (340, 16))
        pygame.draw.rect(surface, (39, 45, 54), (10, 240, 280, 20))
        pygame.draw.rect(surface, (39, 45, 54), (310, 240, 155, 20))
        footer = KEYMAP.hint('{confirm} CONFIRM', 'enhance') if self.confirmation else KEYMAP.hint('{confirm} preview', 'enhance')
        back = KEYMAP.hint('{back} cancel' if self.confirmation else '{back} close')
        surface.blit(font.render(footer, False, (210, 210, 210)), (16, 246))
        surface.blit(font.render(back, False, (210, 210, 210)), (316, 246))
