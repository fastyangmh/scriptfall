"""One modal town-service host; Forge retains its existing presentation."""
from dataclasses import dataclass, field
import pygame
from scriptfall.game.commands import BuyItem, SellItem
from scriptfall.game.economy import OFFERS, sell_price
from scriptfall.ui.forge import ForgePanel
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.stash import StashPanel

@dataclass
class TownServicePanel:
    forge: ForgePanel = field(default_factory=ForgePanel)
    stash: StashPanel = field(default_factory=StashPanel)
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

    def close(self):
        self.service = None
        self.stash.panes[0].organization.searching = self.stash.panes[1].organization.searching = False
        self.confirmation = self.forge.confirmation = None
        self.forge.open = False
        if self.enhancement:
            self.enhancement.confirmation = None

    def sync(self, state):
        if state.map_kind != 'town':
            self.service = None
        for event in state.events:
            if event.id > self.seen_event and event.type == 'service_opened':
                self.service = event.data['service'] if event.data['service'] in ('forge', 'merchant', 'stash') else None
                self.index = 0
                self.confirmation = self.forge.confirmation = None
                if self.enhancement:
                    self.enhancement.confirmation = None
                self.error = ''
                self.enhancing = False
                self.category = 'equipment'
                self.selling = False
            elif event.id > self.seen_event and event.type == 'stash_rejected':
                self.stash.error = event.data['message']
            elif event.id > self.seen_event and event.type in ('item_deposited', 'item_withdrawn'):
                self.stash.error = ''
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
        if not self.open:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            point = transform.point(event.pos) if transform else event.pos
            if point and 300 <= point[0] < 480 and 240 <= point[1] < 270:
                event = pygame.event.Event(pygame.KEYDOWN, key=KEYMAP.key('back'))
        if self.service == 'stash' and self.stash.searching:
            return self.stash.handle(event, state, submit, transform)
        if KEYMAP.matches(event, 'back'):
            current = self.enhancement if self.enhancing else self.forge if self.service == 'forge' else self
            if current and current.confirmation:
                current.confirmation = None
            else:
                self.close()
            return True
        if self.service == 'stash':
            return self.stash.handle(event, state, submit, transform)
        if self.service == 'forge':
            from scriptfall.ui.enhance import EnhancementPanel
            if self.enhancement is None:
                self.enhancement = EnhancementPanel()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                point = transform.point(event.pos) if transform else event.pos
                if point and point[1] < 36:
                    if point[0] < 340:
                        return True
                    event = pygame.event.Event(pygame.KEYDOWN, key=KEYMAP.key('forge', 'blacksmith') if self.enhancing else KEYMAP.key('enhance', 'blacksmith'))
            if event.type == pygame.KEYDOWN and event.key in (KEYMAP.key('enhance', 'blacksmith'), KEYMAP.key('forge', 'blacksmith')):
                self.enhancing = event.key == KEYMAP.key('enhance', 'blacksmith')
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
                key = KEYMAP.key('consumables', 'merchant') if x >= 360 else KEYMAP.key('equipment', 'merchant') if x >= 240 else KEYMAP.key('sell', 'merchant') if x >= 120 else KEYMAP.key('buy', 'merchant')
            elif 64 <= y < 220:
                self.index = max(0, self.index - 12) + max(0, int((y - 64) // 12))
                self.confirmation = None
                return True
            elif y >= 240:
                key = KEYMAP.key('confirm', 'merchant') if x < 300 else KEYMAP.key('back')
            else:
                return True
            return self.handle(pygame.event.Event(pygame.KEYDOWN, key=key), state, submit, transform)
        if event.type == pygame.KEYDOWN:
            if event.key in (KEYMAP.key('consumables', 'merchant'), KEYMAP.key('equipment', 'merchant')):
                self.category = 'consumables' if event.key == KEYMAP.key('consumables', 'merchant') else 'equipment'
                self.selling = False
                self.index = 0
                self.confirmation = None
            elif KEYMAP.action(event, 'merchant') in ('buy', 'sell'):
                self.selling = KEYMAP.matches(event, 'sell', 'merchant')
                self.index = 0
                self.confirmation = None
            elif event.key in (KEYMAP.key('previous', 'merchant'), KEYMAP.key('next', 'merchant')):
                self.index += -1 if event.key == KEYMAP.key('previous', 'merchant') else 1
                self.confirmation = None
            elif event.key == KEYMAP.key('confirm', 'merchant'):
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
        if self.service == 'stash':
            self.stash.draw(surface, state, font)
        elif self.service == 'forge':
            if self.enhancing:
                from scriptfall.ui.enhance import EnhancementPanel
                if self.enhancement is None:
                    self.enhancement = EnhancementPanel()
                self.enhancement.draw(surface, state, font)
            else:
                self.forge.draw(surface, state, font)
                surface.blit(font.render(KEYMAP.hint('{enhance} Enhance', 'blacksmith'), False, (231, 202, 145)), (340, 16))
            if self.error:
                surface.blit(font.render(self.error[:68], False, (255, 150, 130)), (12, 228))
        elif self.service == 'merchant':
            from scriptfall.game.items.definitions import BASE_ITEMS
            from scriptfall.game.consumables import CONSUMABLES
            pygame.draw.rect(surface, (20, 22, 30), (0, 0, 480, 270))
            surface.blit(font.render(f'Merchant / {"SELL Gear" if self.selling else "BUY Potions" if self.category == "consumables" else "BUY Gear"} / {state.gold} Gold', False, (231, 202, 145)), (12, 16))
            tabs = ((12, 'buy', 'Buy', not self.selling), (132, 'sell', 'Sell', self.selling),
                    (252, 'equipment', 'Gear', not self.selling and self.category == 'equipment'),
                    (372, 'consumables', 'Potions', not self.selling and self.category == 'consumables'))
            for x, action, label, active in tabs:
                color = (244, 219, 140) if active else (150, 155, 165)
                surface.blit(font.render(KEYMAP.label(action, 'merchant') + ' ' + label, False, color), (x, 44))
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
                         f'{view.quantity}/{definition.max_stack} / {"Ready" if ready else "Stack full" if view.quantity >= definition.max_stack else "Need Gold"}')
                surface.blit(font.render(label, False, (210, 210, 210)), (12, 204))
            if self.confirmation and rows:
                row = rows[self.index]
                price = sell_price(row) if self.selling else row.price
                verb = 'Sell for' if self.selling else 'Buy for'
                surface.blit(font.render(f'{verb} {price} Gold? ' + KEYMAP.hint('{confirm} confirms; {back} cancels', 'merchant'), False, (244, 219, 140)), (12, 216))
            if self.error:
                surface.blit(font.render(self.error[:68], False, (255, 150, 130)), (12, 228))
            footer = KEYMAP.hint('{confirm} CONFIRM ' + ('SELL' if self.selling else 'BUY') + ' / {back} cancel', 'merchant') if self.confirmation else KEYMAP.hint('{previous}/{next} select / {confirm} preview / {back} close', 'merchant')
            surface.blit(font.render(footer, False, (210, 210, 210)), (12, 246))
