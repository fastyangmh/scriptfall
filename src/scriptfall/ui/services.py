"""One modal town-service host; Forge retains its existing presentation."""
from dataclasses import dataclass, field
import pygame
from scriptfall.game.commands import BuyItem, SellItem
from scriptfall.game.economy import OFFERS, sell_price, merchant_equipment
from scriptfall.ui.forge import ForgePanel
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.navigation import reject_action_repeat
from scriptfall.ui.stash import StashPanel
from scriptfall.ui.item_safety import SafeBatchPanel
from scriptfall.ui.navigation import (buttons, cycle_focus, draw_text_view, focus_step, hit,
                                     paint_controls, pointer, tab_step)

@dataclass
class TownServicePanel:
    bulk: SafeBatchPanel = field(default_factory=SafeBatchPanel)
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
    focus: str = 'offers'
    action_index: int = 0
    detail_scroll: int = 0
    character_id: str | None = None
    hover_point: tuple | None = None

    def controls(self):
        return buttons((('confirm', 'Enter CONFIRM' if self.confirmation else 'Enter Preview'), ('back', 'Esc Cancel' if self.confirmation else 'Esc Close')))

    def tabs(self):
        names = ('Buy gear', 'Buy potions', 'Sell gear') if self.service == 'merchant' else ('Salvage', 'Reroll', 'Legendary', 'Enhance')
        # Leave room for the host's complete, right-aligned PAUSED status.
        return buttons(tuple((f'tab_{i}', name) for i, name in enumerate(names)), y=3, width=400, height=18)

    def current_panel(self):
        if self.service == 'stash': return self.stash
        if self.service == 'forge':
            if self.enhancing:
                from scriptfall.ui.enhance import EnhancementPanel
                if self.enhancement is None: self.enhancement = EnhancementPanel()
                return self.enhancement
            return self.forge.bulk if self.forge.tab == 0 else self.forge
        return self.bulk if self.selling else self

    def select_tab(self, index):
        self.confirmation = self.forge.confirmation = None
        if self.enhancement: self.enhancement.confirmation = None
        self.bulk.reset()
        self.forge.bulk.reset()
        if self.service == 'merchant':
            self.selling = index == 2
            self.category = 'consumables' if index == 1 else 'equipment'
            self.index = self.detail_scroll = 0
        else:
            self.enhancing = index == 3
            if not self.enhancing: self.forge.select_tab(index)
        self.focus = 'offers'

    @property
    def searching(self):
        return (self.service == 'stash' and self.stash.searching) or (self.service == 'merchant' and self.selling and self.bulk.searching) or (self.service == 'forge' and not self.enhancing and self.forge.tab == 0 and self.forge.bulk.searching)

    @property
    def open(self):
        return self.service is not None

    def close(self):
        self.service = None
        self.bulk.reset()
        self.forge.bulk.reset()
        self.stash.panes[0].organization.searching = self.stash.panes[1].organization.searching = False
        self.confirmation = self.forge.confirmation = None
        self.forge.open = False
        if self.enhancement:
            self.enhancement.confirmation = None

    def sync(self, state):
        self.sync_events(state.map_kind, state.events)

    def sync_events(self, map_kind, events):
        """Consume service events without requiring a full gameplay snapshot."""
        if map_kind != 'town':
            self.service = None
        for event in events:
            if event.id > self.seen_event and event.type == 'service_opened':
                self.service = event.data['service'] if event.data['service'] in ('forge', 'merchant', 'stash') else None
                self.index = 0
                self.bulk.reset()
                self.forge.bulk.reset()
                self.confirmation = self.forge.confirmation = None
                if self.enhancement:
                    self.enhancement.confirmation = None
                self.error = ''
                self.forge.error = ''
                self.enhancing = False
                self.category = 'equipment'
                self.selling = False
                self.focus, self.action_index, self.detail_scroll = 'offers', 0, 0
                self.forge.focus, self.forge.action_index, self.forge.detail_scroll = 'items', 0, 0
                self.stash.storing, self.stash.focus, self.stash.action_index = True, 'inventory', 0
                if self.enhancement:
                    self.enhancement.focus, self.enhancement.action_index, self.enhancement.detail_scroll = 'items', 0, 0
            elif event.id > self.seen_event and event.type == 'stash_rejected':
                self.stash.error = event.data['message']
            elif event.id > self.seen_event and event.type in ('item_deposited', 'item_withdrawn'):
                self.stash.error = ''
            elif event.id > self.seen_event and event.type in ('item_batch_rejected', 'item_protection_rejected'):
                self.bulk.error = self.forge.bulk.error = self.error = event.data['message']
            elif event.id > self.seen_event and event.type == 'economy_rejected':
                self.error = event.data['message']
            elif event.id > self.seen_event and event.type == 'crafting_rejected':
                self.forge.error = event.data['message']
                self.forge.detail_scroll = 0
                self.forge.confirmation = None
            elif event.id > self.seen_event and event.type in ('affix_rerolled', 'legendary_power_applied', 'item_salvaged'):
                self.forge.error = ''
            elif event.id > self.seen_event and event.type in ('item_bought', 'item_sold', 'item_enhanced'):
                self.error = ''
        if events:
            self.seen_event = events[-1].id
        self.forge.open = self.service == 'forge'

    def rows(self, state):
        return state.inventory if self.selling else tuple(o for o in OFFERS if o.category == self.category)

    def offer_details(self, state, row):
        from scriptfall.game.items.views import item_view
        from scriptfall.ui.items import comparison_data, modifier_label
        item = item_view(merchant_equipment(row))
        lines = [f'{item.rarity} / Item level {item.item_level}',
                 *[modifier_label(modifier) for modifier in item.base_stats]]
        slot, current, deltas = comparison_data(state, item)
        lines += [f'Compared with {slot}: {current.name if current else "empty"}',
                  *[f'{name.replace("_", " ")}: {value:+.3g}' for name, value in deltas.items()],
                  'Factual stat differences; powers are not scored.']
        return lines

    def handle(self, event, state, submit, transform=None):
        self.sync(state)
        if not self.open:
            return False
        if self.character_id is None:
            self.character_id = state.character_id
        elif self.character_id != state.character_id:
            self.close()
            self.character_id = state.character_id
            return True
        if reject_action_repeat(event):
            return True
        current = self.current_panel()
        if self.searching:
            return current.handle(event, state, submit, transform)
        point = pointer(event, transform)
        if event.type == pygame.MOUSEMOTION:
            self.hover_point = point
        control = hit(current.controls(), point) if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 else None
        back = KEYMAP.matches(event, 'back') or control and control.action == 'back'
        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN and getattr(current, 'focus', '') == 'actions':
            controls = current.controls()
            back = back or controls[getattr(current, 'action_index', 0) % len(controls)].action == 'back'
        if back:
            if getattr(current, 'confirmation', None):
                current.confirmation = None
            else:
                self.close()
            return True
        if self.service == 'stash':
            return self.stash.handle(event, state, submit, transform)
        control = hit(self.tabs(), point) if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 else None
        pending = getattr(current, 'confirmation', None) is not None
        index = 2 if self.selling else 1 if self.category == 'consumables' else 0
        if self.service == 'forge': index = 3 if self.enhancing else self.forge.tab
        if control or tab_step(event):
            if pending:
                return True
            self.select_tab(int(control.action[-1]) if control else (index+tab_step(event)) % len(self.tabs()))
            return True
        if self.service == 'forge':
            if event.type == pygame.KEYDOWN:
                action = KEYMAP.action(event, 'blacksmith')
                if action == 'enhance' and (self.enhancing or self.forge.tab != 0 or getattr(event, 'mod', 0) & pygame.KMOD_SHIFT):
                    if pending:
                        return True
                    self.select_tab(3)
                    return True
                if action == 'forge':
                    if pending:
                        return True
                    self.select_tab(0)
                    return True
            if self.enhancing:
                return current.handle(event, state, submit, transform)
            self.forge.handle(event, state, submit, transform)
            if not self.forge.open: self.close()
            return True
        action = KEYMAP.action(event, 'merchant') if event.type == pygame.KEYDOWN else None
        if action in ('buy', 'sell', 'equipment', 'consumables') and (getattr(current, 'focus', '') != 'actions' or action not in ('buy', 'sell')):
            if pending:
                return True
            self.select_tab(2 if action == 'sell' else 1 if action == 'consumables' else 0)
            return True
        if self.selling:
            return self.bulk.handle(event, state, submit, transform)
        if focus_step(event):
            self.focus = cycle_focus(self.focus, ('offers', 'details', 'actions'), focus_step(event))
            return True
        rows = self.rows(state)
        if self.confirmation is not None and self.confirmation != BuyItem(rows[max(0, min(self.index, len(rows)-1))].id, state.economy_sequence):
            self.confirmation = None
            self.error = 'Offer changed; preview again'
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            control = hit(self.controls(), point)
            if control:
                action = control.action
                self.focus = 'actions'
                self.action_index = self.controls().index(control)
            elif point and pygame.Rect(10, 64, 460, 72).collidepoint(point):
                start = max(0, self.index-5)
                index = start+int((point[1]-64)//12)
                if index < len(rows):
                    self.index = index
                    self.confirmation = None
                    self.focus = 'offers'
                return True
            elif point and pygame.Rect(10, 142, 460, 92).collidepoint(point):
                self.focus = 'details'
                return True
            else:
                return True
        if event.type == pygame.MOUSEWHEEL:
            if point and pygame.Rect(10, 64, 460, 72).collidepoint(point):
                self.index = max(0, min(len(rows)-1, self.index-event.y))
                self.confirmation = None
            elif point and pygame.Rect(10, 142, 460, 92).collidepoint(point):
                self.detail_scroll = max(0, self.detail_scroll-event.y)
            return True
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN) or self.focus == 'details' and event.key in (pygame.K_UP, pygame.K_DOWN):
                self.detail_scroll = max(0, self.detail_scroll+(-2 if event.key in (pygame.K_PAGEUP, pygame.K_UP) else 2))
                return True
            if self.focus == 'actions' and event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
                self.action_index = (self.action_index+1) % 2
                return True
            if self.focus == 'actions' and event.key == pygame.K_RETURN:
                action = self.controls()[self.action_index].action
        if action in ('previous', 'next'):
            self.index = max(0, min(len(rows)-1, self.index+(-1 if action == 'previous' else 1)))
            self.confirmation = None
        elif action == 'confirm' and rows:
            self.index = max(0, min(self.index, len(rows)-1))
            command = BuyItem(rows[self.index].id, state.economy_sequence)
            if self.confirmation == command:
                submit(command)
                self.confirmation = None
            else:
                self.confirmation = command
        return True

    def draw(self, surface, state, font):
        self._draw_current(surface, state, font)
        if not self.open or self.hover_point is None:
            return
        current = self.current_panel()
        controls = (*current.controls(), *(self.tabs() if self.service != 'stash' else ()))
        for method in ('selection_controls', 'option_controls', 'selectors'):
            if hasattr(current, method):
                controls += tuple(getattr(current, method)())
        control = hit(controls, self.hover_point)
        if control:
            pygame.draw.rect(surface, (180, 187, 205), control.rect, 1)

    def _draw_current(self, surface, state, font):
        self.sync(state)
        if self.service == 'stash':
            self.stash.draw(surface, state, font)
            return
        if self.service == 'forge':
            current = self.current_panel()
            if self.enhancing: current.draw(surface, state, font)
            else: self.forge.draw(surface, state, font)
            pygame.draw.rect(surface, (18, 18, 28), (0, 0, surface.get_width(), 22))
            paint_controls(surface, font, self.tabs(), selected=f'tab_{3 if self.enhancing else self.forge.tab}')
            if self.error:
                surface.blit(font.render(self.error, False, (255, 150, 130)), (12, 234))
            return
        if self.service != 'merchant':
            return
        if self.selling:
            self.bulk.draw(surface, state, font)
            pygame.draw.rect(surface, (18, 18, 28), (0, 0, surface.get_width(), 22))
            paint_controls(surface, font, self.tabs(), selected='tab_2')
            return
        from scriptfall.game.items.definitions import BASE_ITEMS
        from scriptfall.game.consumables import CONSUMABLES
        surface.fill((20, 22, 30))
        paint_controls(surface, font, self.tabs(), selected=f'tab_{1 if self.category == "consumables" else 0}')
        surface.blit(font.render(f'Merchant / {state.gold} Gold / [ ] pages / Tab focus: {self.focus}', False, (231, 202, 145)), (12, 28))
        rows = self.rows(state)
        self.index = max(0, min(self.index, len(rows)-1))
        start = max(0, self.index-5)
        for index, row in enumerate(rows[start:start+6], start):
            name = CONSUMABLES[row.base_id].name if row.category == 'consumables' else BASE_ITEMS[row.base_id].name
            rect = pygame.Rect(10, 64+(index-start)*12, 460, 12)
            if index == self.index: pygame.draw.rect(surface, (65, 58, 51), rect)
            surface.blit(font.render(f'{"> " if index == self.index else "  "}{name} / {row.price} Gold', False, (231, 202, 145)), (12, rect.y))
        lines = []
        if rows:
            row = rows[self.index]
            name = CONSUMABLES[row.base_id].name if row.category == 'consumables' else BASE_ITEMS[row.base_id].name
            lines += [f'{"CONFIRM purchase" if self.confirmation else "Selected"}: {name} / cost {row.price} Gold']
            if row.category == 'consumables':
                view = state.consumables[0]
                definition = view.definition
                lines += [f'Heal {definition.heal_fraction*100:g}% HP / {definition.cooldown_seconds:g}s CD / {view.quantity}/{definition.max_stack}',
                          'Stack full' if view.quantity >= definition.max_stack else 'Need Gold' if state.gold < row.price else 'Ready']
            else:
                lines += ['Inventory full' if len(state.inventory) >= state.inventory_capacity else 'Need Gold' if state.gold < row.price else 'Ready']
                lines += self.offer_details(state, row)
        if self.error: lines.insert(0, self.error)
        self.detail_scroll = draw_text_view(surface, font, pygame.Rect(10, 142, 460, 92), lines, self.detail_scroll)
        paint_controls(surface, font, self.controls(), selected=self.controls()[self.action_index].action if self.focus == 'actions' else None)
