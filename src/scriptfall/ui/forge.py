"""Small factual town forge. Confirmed actions submit ordinary domain commands."""
from dataclasses import dataclass, field
from scriptfall.ui.item_safety import SafeBatchPanel
import pygame
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.navigation import reject_action_repeat
from scriptfall.game.commands import SalvageItem, RerollAffix, ApplyLegendaryPower
from scriptfall.game.crafting import reroll_options, salvage_yield, POWER_COST
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.stats import StatModifier
from scriptfall.ui.items import modifier_label
from scriptfall.ui.navigation import (buttons, cycle_focus, draw_text_view, focus_step, hit,
                                     paint_controls, pointer, tab_step)


@dataclass
class ForgePanel:
    bulk: SafeBatchPanel = field(default_factory=lambda: SafeBatchPanel(action="salvage"))
    open: bool = False
    item_index: int = 0
    tab: int = 0
    slot: int = 0
    choice: int = 0
    confirmation: object = None
    error: str = ''
    focus: str = 'items'
    action_index: int = 0
    detail_scroll: int = 0

    def tabs(self):
        return buttons(tuple((f'tab_{i}', name) for i, name in enumerate(('Salvage', 'Reroll', 'Legendary'))), y=3, width=330, height=18)

    def controls(self):
        return buttons((('confirm', 'Enter CONFIRM' if self.confirmation else 'Enter Preview'), ('back', 'Esc Cancel' if self.confirmation else 'Esc Close')))

    def option_controls(self):
        return buttons((('previous_choice', 'Previous choice'), ('next_choice', 'Next choice'), ('affix', 'Next affix')), y=215, height=18)

    selected_id: str | None = None
    character_id: str | None = None

    def selected(self, state):
        rows = state.inventory
        if self.character_id != state.character_id:
            self.character_id = state.character_id
            self.selected_id = None
            self.confirmation = None
        if self.selected_id is not None:
            for index, item in enumerate(rows):
                if item.id == self.selected_id:
                    self.item_index = index
                    return item
            self.confirmation = None
            return None
        self.item_index = max(0, min(self.item_index, len(rows) - 1))
        item = rows[self.item_index] if rows else None
        if item:
            self.selected_id = item.id
        return item

    def preview(self, state):
        item = self.selected(state)
        if item is None:
            raise ValueError('Selected item unavailable; use arrows to select again' if self.selected_id is not None else 'No carried items. Unequip gear before crafting.')
        if self.tab == 0:
            cost = dict(salvage_yield(item))
            return SalvageItem(item.id), [f'DESTROY {item.name}', 'Materials gained: ' + self.amounts(cost),
                'Extract: ' + (item.legendary_power.name if item.legendary_power else 'no power')]
        if self.tab == 1:
            options = reroll_options(item, self.slot, state.crafting_identity, state.crafting_sequence)
            if not options:
                raise ValueError('No eligible reroll candidates')
            self.choice %= len(options)
            old, candidate = item.affixes[self.slot], options[self.choice]
            def label(a):
                return modifier_label(StatModifier(a.stat, percent=a.value) if a.percent else StatModifier(a.stat, flat=a.value))
            return RerollAffix(item.id, self.slot, self.choice, candidate.sequence), [
                f'Slot {self.slot + 1} / Current: {label(old)}',
                *[f'{i + 1}: {label(o.affix)}' + (' <' if i == self.choice else '') for i, o in enumerate(options)],
                self.requirements(state, dict(candidate.cost)),
                'Cost: ' + self.amounts(dict(candidate.cost))]
        if item.set_id:
            raise ValueError('Set items cannot receive Legendary powers')
        powers = [p for p in state.legendary_library if LEGENDARY_POWERS[p.id].eligible(
            BASE_ITEMS[item.base_id].item_type, item.item_level)]
        if item.rarity != 'Legendary' or not powers:
            raise ValueError('Select a Legendary with eligible unlocked powers')
        self.choice %= len(powers)
        power = powers[self.choice]
        return ApplyLegendaryPower(item.id, power.id), [
            'Current: ' + (item.legendary_power.name if item.legendary_power else 'none'),
            'Replace with: ' + power.name, power.description,
            'Already applied' if item.legendary_power and item.legendary_power.id == power.id else self.requirements(state, POWER_COST),
            'Cost: ' + self.amounts(POWER_COST)]

    @staticmethod
    def requirements(state, cost):
        owned = dict(state.materials)
        missing = {key: value-owned.get(key, 0) for key, value in cost.items() if owned.get(key, 0) < value}
        return 'Insufficient materials: need ' + ForgePanel.amounts(missing) if missing else 'Materials available'

    def select_item(self, state, index):
        self.item_index = max(0, min(index, len(state.inventory)-1))
        self.selected_id = None
        self.slot = self.choice = self.detail_scroll = 0
        self.confirmation = None
        self.error = ''
        item = self.selected(state)
        if item and item.reroll_slot is not None:
            self.slot = item.reroll_slot

    @staticmethod
    def amounts(values):
        return ', '.join(f'{q} {m.replace("_", " ")}' for m, q in values.items() if q) or 'none'

    def select_tab(self, index):
        self.tab = index % 3
        self.choice = self.detail_scroll = 0
        self.confirmation = None
        self.bulk.reset()
        self.focus = 'items'

    def handle(self, event, state, submit, transform=None):
        if not self.open:
            return False
        if state.map_kind != 'town':
            self.open = False
            return False
        if reject_action_repeat(event):
            return True
        if self.tab == 0 and self.bulk.searching:
            return self.bulk.handle(event, state, submit, transform)
        point = pointer(event, transform)
        control = hit(self.tabs(), point) if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 else None
        action = KEYMAP.action(event, 'forge') if event.type == pygame.KEYDOWN else None
        if tab_step(event) or control or action in ('salvage', 'reroll', 'powers'):
            if self.confirmation is not None or self.tab == 0 and self.bulk.confirmation is not None:
                return True
            self.select_tab(int(control.action[-1]) if control else self.tab+tab_step(event) if tab_step(event) else {'salvage': 0, 'reroll': 1, 'powers': 2}[action])
            return True
        if self.tab == 0:
            return self.bulk.handle(event, state, submit, transform)
        if focus_step(event):
            self.focus = cycle_focus(self.focus, ('items', 'details', 'options', 'actions'), focus_step(event))
            return True
        if event.type == pygame.MOUSEWHEEL:
            if point is not None and pygame.Rect(202, 62, 268, 148).collidepoint(point):
                self.detail_scroll = max(0, self.detail_scroll-event.y)
            elif point is not None and pygame.Rect(10, 64, 188, 144).collidepoint(point):
                self.selected(state)
                self.select_item(state, self.item_index-event.y)
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            control = hit((*self.controls(), *self.option_controls()), point)
            if control:
                action = control.action
                self.focus = 'actions' if control in self.controls() else 'options'
                self.action_index = (self.controls() if self.focus == 'actions' else self.option_controls()).index(control)
            elif point and pygame.Rect(10, 64, 188, 144).collidepoint(point):
                start = self.item_index-self.item_index % 12
                index = start+int((point[1]-64)//12)
                if index < len(state.inventory):
                    self.select_item(state, index)
                    self.focus = 'items'
                return True
            elif point and pygame.Rect(202, 62, 268, 148).collidepoint(point):
                self.focus = 'details'
                return True
            else:
                return True
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN) or self.focus == 'details' and event.key in (pygame.K_UP, pygame.K_DOWN):
                self.detail_scroll = max(0, self.detail_scroll+(-4 if event.key in (pygame.K_PAGEUP, pygame.K_UP) else 4))
                return True
            if self.focus in ('actions', 'options'):
                controls = self.controls() if self.focus == 'actions' else self.option_controls()
                if event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
                    self.action_index = (self.action_index+(-1 if event.key in (pygame.K_UP, pygame.K_LEFT) else 1)) % len(controls)
                    return True
                if event.key == pygame.K_RETURN:
                    action = controls[self.action_index % len(controls)].action
            if KEYMAP.matches(event, 'back'):
                action = 'back'
        if action == 'back':
            if self.confirmation:
                self.confirmation = None
            else:
                self.open = False
        elif action in ('previous', 'next'):
            self.selected(state)
            self.select_item(state, self.item_index+(-1 if action == 'previous' else 1))
        elif action in ('previous_choice', 'next_choice'):
            self.choice += -1 if action == 'previous_choice' else 1
            self.confirmation = None
        elif action == 'affix':
            item = self.selected(state)
            if item and item.affixes:
                self.slot = item.reroll_slot if item.reroll_slot is not None else (self.slot+1) % len(item.affixes)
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
            except ValueError as error:
                self.error = str(error)
        return True

    def draw(self, surface, state, font):
        if self.tab == 0:
            self.bulk.draw(surface, state, font)
            paint_controls(surface, font, self.tabs(), selected='tab_0')
            return
        surface.fill((21, 22, 30))
        paint_controls(surface, font, self.tabs(), selected=f'tab_{self.tab}')
        surface.blit(font.render(f'{state.gold} Gold / '+self.amounts(dict(state.materials)), False, (216, 208, 187)), (10, 27))
        surface.blit(font.render('Tab focus: '+self.focus+' / [ ] service pages', False, (216, 208, 187)), (10, 44))
        item = self.selected(state)
        start = self.item_index-self.item_index % 12
        old = surface.get_clip()
        for index, carried in enumerate(state.inventory[start:start+12]):
            rect = pygame.Rect(10, 64+index*12, 188, 12)
            if item and carried.id == item.id:
                pygame.draw.rect(surface, (65, 58, 51), rect)
            surface.set_clip(old.clip(rect))
            surface.blit(font.render(('> ' if carried == item else '  ')+carried.name, False, (216, 208, 187)), (12, rect.y))
        surface.set_clip(old)
        try:
            _, lines = self.preview(state)
            lines = ([item.name] if item else [])+lines
        except ValueError as error:
            lines = [str(error)]
        if self.error:
            lines.insert(0, self.error)
        if self.confirmation:
            lines.insert(0, 'CONFIRM: spend listed materials; replaces current affix/power.')
        self.detail_scroll = draw_text_view(surface, font, pygame.Rect(202, 62, 268, 148), lines, self.detail_scroll)
        paint_controls(surface, font, self.option_controls(), selected=self.option_controls()[self.action_index % 3].action if self.focus == 'options' else None)
        paint_controls(surface, font, self.controls(), selected=self.controls()[self.action_index % 2].action if self.focus == 'actions' else None)
