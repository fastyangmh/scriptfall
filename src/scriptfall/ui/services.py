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
    category: str = "equipment"
    enhancing: bool = False
    enhancement: object = None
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
                self.enhancing = False
                self.category = 'equipment'
                self.selling = False
            elif event.id > self.seen_event and event.type == 'economy_rejected':
                self.error = event.data['message']
            elif event.id > self.seen_event and event.type in ('item_bought', 'item_sold', 'item_enhanced'):
                self.error = ''
        if state.events:
            self.seen_event = state.events[-1].id
        self.forge.open = self.service == 'forge'

    def rows(self, state):
        return state.inventory if self.selling else tuple(o for o in OFFERS if o.category == self.category)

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
            from scriptfall.ui.enhance import EnhancementPanel
            if self.enhancement is None:
                self.enhancement = EnhancementPanel()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                point = transform.point(event.pos) if transform else event.pos
                if point and point[1] < 36:
                    if point[0] < 340:
                        return True
                    event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_v if self.enhancing else pygame.K_h)
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_h, pygame.K_v):
                self.enhancing = event.key == pygame.K_h
                self.enhancement.confirmation = None
                self.forge.confirmation = None
                return True
            if self.enhancing:
                self.enhancement.handle(event, state, submit, transform)
                return True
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
                key = pygame.K_c if x >= 360 else pygame.K_e if x >= 240 else pygame.K_s if x >= 120 else pygame.K_b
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
            if event.key in (pygame.K_c, pygame.K_e):
                self.category = 'consumables' if event.key == pygame.K_c else 'equipment'
                self.selling = False
                self.index = 0
                self.confirmation = None
            elif event.key in (pygame.K_b, pygame.K_s):
                self.selling = event.key == pygame.K_s
                self.index = 0
                self.confirmation = None
            elif event.key in (pygame.K_UP, pygame.K_DOWN):
                self.index += -1 if event.key == pygame.K_UP else 1
                self.confirmation = None
            elif event.key == pygame.K_RETURN:
                rows = self.rows(state)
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
            if self.enhancing:
                from scriptfall.ui.enhance import EnhancementPanel
                if self.enhancement is None:
                    self.enhancement = EnhancementPanel()
                self.enhancement.draw(surface, state, font)
            else:
                self.forge.draw(surface, state, font)
                surface.blit(font.render('H Enhance', False, (231, 202, 145)), (340, 16))
            if self.error:
                surface.blit(font.render(self.error[:68], False, (255, 150, 130)), (12, 228))
        elif self.service == 'merchant':
            from scriptfall.game.items.definitions import BASE_ITEMS
            from scriptfall.game.consumables import CONSUMABLES
            pygame.draw.rect(surface, (20, 22, 30), (0, 0, 480, 270))
            surface.blit(font.render(f'General Merchant / {state.gold} Gold', False, (231, 202, 145)), (12, 16))
            for x, label in ((12, 'B Buy'), (132, 'S Sell'), (252, 'E Equip'), (372, 'C Potions')):
                surface.blit(font.render(label, False, (210, 210, 210)), (x, 44))
            rows = self.rows(state)
            self.index = max(0, min(self.index, len(rows) - 1))
            start = max(0, self.index - 12)
            for index, row in enumerate(rows[start:start + 13], start):
                name = row.name if self.selling else CONSUMABLES[row.base_id].name if row.category == "consumables" else BASE_ITEMS[row.base_id].name
                price = sell_price(row) if self.selling else row.price
                label = f'{"> " if index == self.index else "  "}{name} / {price} Gold'
                surface.blit(font.render(label, False, (231, 202, 145)), (12, 64 + (index - start) * 12))
            if self.category == 'consumables' and not self.selling:
                view = state.consumables[0]
                definition = view.definition
                ready = state.gold >= definition.price and view.quantity < definition.max_stack
                label = (f'Heal {definition.heal_fraction * 100:g}% HP / {definition.cooldown_seconds:g}s CD / '
                         f'{view.quantity}/{definition.max_stack} / {"Ready" if ready else "Requirements unmet"}')
                surface.blit(font.render(label, False, (210, 210, 210)), (12, 204))
            if self.error:
                surface.blit(font.render(self.error[:68], False, (255, 150, 130)), (12, 228))
            footer = 'Enter CONFIRM / Esc close' if self.confirmation else 'Up/Down select / Enter preview / Esc close'
            surface.blit(font.render(footer, False, (210, 210, 210)), (12, 246))
