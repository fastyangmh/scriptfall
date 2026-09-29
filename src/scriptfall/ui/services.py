"""One modal town-service host; Forge retains its existing presentation."""
from dataclasses import dataclass, field
import pygame
from scriptfall.game.commands import BuyItem, SellItem, Interact
from scriptfall.game.economy import OFFERS, sell_price
from scriptfall.ui.forge import ForgePanel

@dataclass
class TownServicePanel:
    forge: ForgePanel = field(default_factory=ForgePanel)
    service: str | None = None
    seen_event: int = 0
    index: int = 0
    selling: bool = False
    confirmation: object = None
    error: str = ''

    @property
    def open(self):
        return self.service is not None

    def sync(self, state):
        if state.map_kind != 'town':
            self.service = None
        for event in state.events:
            if event.id > self.seen_event and event.type == 'service_opened':
                self.service = event.data['service'] if event.data['service'] in ('forge', 'merchant') else None
                self.index = 0
                self.confirmation = None
                self.error = ''
            elif event.id > self.seen_event and event.type == 'economy_rejected':
                self.error = event.data['message']
            elif event.id > self.seen_event and event.type in ('item_bought', 'item_sold'):
                self.error = ''
        if state.events:
            self.seen_event = state.events[-1].id
        self.forge.open = self.service == 'forge'

    def handle(self, event, state, submit, transform=None):
        self.sync(state)
        if event.type == pygame.KEYDOWN and event.key == pygame.K_g and not self.open:
            submit(Interact('town:blacksmith'))
            return True
        if not self.open:
            return False
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_g):
            self.service = None
            self.forge.open = False
            self.confirmation = None
            return True
        if self.service == 'forge':
            self.forge.handle(event, state, submit, transform)
            if not self.forge.open:
                self.service = None
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            point = transform.point(event.pos) if transform else event.pos
            if point is None:
                return True
            x, y = point
            if 40 <= y < 60:
                key = pygame.K_s if x >= 240 else pygame.K_b
            elif 64 <= y < 220:
                self.index = max(0, self.index - 12) + max(0, int((y - 64) // 12))
                self.confirmation = None
                return True
            elif y >= 240:
                key = pygame.K_RETURN if x < 300 else pygame.K_ESCAPE
            else:
                return True
            return self.handle(pygame.event.Event(pygame.KEYDOWN, key=key), state, submit, transform)
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_b, pygame.K_s):
                self.selling = event.key == pygame.K_s
                self.index = 0
                self.confirmation = None
            elif event.key in (pygame.K_UP, pygame.K_DOWN):
                self.index += -1 if event.key == pygame.K_UP else 1
                self.confirmation = None
            elif event.key == pygame.K_RETURN:
                rows = state.inventory if self.selling else OFFERS
                if rows:
                    self.index = max(0, min(self.index, len(rows) - 1))
                    row = rows[self.index]
                    command = SellItem(row.id, state.economy_sequence) if self.selling else BuyItem(row.id, state.economy_sequence)
                    if self.confirmation == command:
                        submit(command)
                        self.confirmation = None
                    else:
                        self.confirmation = command
        return True

    def draw(self, surface, state, font):
        self.sync(state)
        if self.service == 'forge':
            self.forge.draw(surface, state, font)
        elif self.service == 'merchant':
            from scriptfall.game.items.definitions import BASE_ITEMS
            pygame.draw.rect(surface, (20, 22, 30), (0, 0, 480, 270))
            surface.blit(font.render(f'General Merchant / {state.gold} Gold', False, (231, 202, 145)), (12, 16))
            surface.blit(font.render('B Buy                         S Sell', False, (210, 210, 210)), (12, 44))
            rows = state.inventory if self.selling else OFFERS
            self.index = max(0, min(self.index, len(rows) - 1))
            start = max(0, self.index - 12)
            for index, row in enumerate(rows[start:start + 13], start):
                name = row.name if self.selling else BASE_ITEMS[row.base_id].name
                price = sell_price(row) if self.selling else row.price
                label = f'{"> " if index == self.index else "  "}{name} / {price} Gold'
                surface.blit(font.render(label, False, (231, 202, 145)), (12, 64 + (index - start) * 12))
            if self.error:
                surface.blit(font.render(self.error[:68], False, (255, 150, 130)), (12, 228))
            footer = 'Enter CONFIRM / Esc close' if self.confirmation else 'Up/Down select / Enter preview / Esc close'
            surface.blit(font.render(footer, False, (210, 210, 210)), (12, 246))
