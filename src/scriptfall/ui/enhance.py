"""Factual preview hosted by the existing Blacksmith panel."""
from dataclasses import dataclass
import pygame
from scriptfall.game.commands import EnhanceItem
from scriptfall.game.enhancement import enhancement_cost, enhanced_base_stats
from scriptfall.game.inventory import ItemError
from scriptfall.ui.items import modifier_label

@dataclass
class EnhancementPanel:
    index: int = 0
    confirmation: object = None

    def selected(self, state):
        rows = (*state.inventory, *(e.item for e in state.equipment if e.item))
        self.index = max(0, min(self.index, len(rows) - 1))
        return rows[self.index] if rows else None

    def preview(self, state):
        item = self.selected(state)
        if item is None:
            raise ItemError('No owned equipment')
        cost = enhancement_cost(item)
        next_level = item.enhancement_level + 1
        lines = [f'{item.name} / +{item.enhancement_level} -> +{next_level}', 'Guaranteed enhancement; base stats only']
        for old, new in zip(item.base_stats, enhanced_base_stats(item.base_id, next_level)):
            lines.append(modifier_label(old) + ' -> ' + modifier_label(new))
        lines += [f'Gold: {cost.gold} / owned {state.gold}']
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
            key = pygame.K_UP if y < 64 and x < 240 else pygame.K_DOWN if y < 64 else pygame.K_RETURN if y >= 240 else None
            if key is None:
                return
            event = pygame.event.Event(pygame.KEYDOWN, key=key)
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_UP, pygame.K_DOWN):
            self.index += -1 if event.key == pygame.K_UP else 1
            self.confirmation = None
        elif event.key == pygame.K_RETURN:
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
        surface.blit(font.render('Blacksmith / Enhance (+5 cap)', False, (231, 202, 145)), (12, 16))
        for x, label in ((12, 'Up previous'), (252, 'Down next')):
            surface.blit(font.render(label, False, (231, 202, 145)), (x, 42))
        try:
            _, preview = self.preview(state)
            lines += preview
        except ItemError as error:
            item = self.selected(state)
            lines += [item.name if item else '', str(error)]
        for index, line in enumerate(lines):
            surface.blit(font.render(line, False, (231, 202, 145)), (12, 64 + index * 19))
        surface.blit(font.render('V Forge', False, (231, 202, 145)), (340, 16))
        footer = 'Enter CONFIRM / Esc close' if self.confirmation else 'Enter preview / Esc close'
        surface.blit(font.render(footer, False, (210, 210, 210)), (12, 246))
