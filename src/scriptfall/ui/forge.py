"""Small factual town forge. Confirmed actions submit ordinary domain commands."""
from dataclasses import dataclass, field
from scriptfall.ui.item_safety import SafeBatchPanel
import pygame
from scriptfall.ui.bindings import KEYMAP
from scriptfall.game.commands import SalvageItem, RerollAffix, ApplyLegendaryPower
from scriptfall.game.crafting import reroll_options, salvage_yield, POWER_COST
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.stats import StatModifier
from scriptfall.ui.items import modifier_label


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
            'Cost: ' + self.amounts(POWER_COST)]

    @staticmethod
    def amounts(values):
        return ', '.join(f'{q} {m.replace("_", " ")}' for m, q in values.items() if q) or 'none'

    def handle(self, event, state, submit, transform=None):
        if not self.open:
            return False
        if state.map_kind != 'town':
            self.open = False
            return False
        if self.tab == 0:
            switching = event.type == pygame.KEYDOWN and event.key in (KEYMAP.key('reroll', 'forge'), KEYMAP.key('next_service', 'forge')) and not self.bulk.searching
            if switching:
                self.bulk.reset()
            else:
                return self.bulk.handle(event, state, submit, transform)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pointer = transform.point(event.pos) if transform else event.pos
            if pointer is None:
                return True
            x, y = pointer
            if 40 <= y < 60:
                key = (KEYMAP.key('salvage', 'forge'), KEYMAP.key('reroll', 'forge'), KEYMAP.key('powers', 'forge'))[max(0, min(2, int(x // 160)))]
            elif 68 <= y < 140 and x < 200:
                self.selected_id = None
                self.item_index = max(0, self.item_index - self.item_index % 6) + int((y - 68) // 12)
                self.slot = self.choice = 0
                self.confirmation = None
                return True
            elif y >= 240:
                key = KEYMAP.key('confirm', 'forge') if x < 300 else KEYMAP.key('back')
            elif x >= 200 and 68 <= y < 80 and self.tab == 1:
                key = KEYMAP.key('affix', 'forge')
            elif x >= 200 and 80 <= y < 116 and self.tab == 1:
                self.choice = int((y - 80) // 12)
                self.confirmation = None
                return True
            elif y < 40:
                return True
            else:
                key = KEYMAP.key('next_choice', 'forge')
            event = pygame.event.Event(pygame.KEYDOWN, key=key)
        if event.type != pygame.KEYDOWN:
            return True
        key = event.key
        if KEYMAP.matches(event, 'back'):
            if self.confirmation:
                self.confirmation = None
            else:
                self.open = False
        elif key in (KEYMAP.key('salvage', 'forge'), KEYMAP.key('reroll', 'forge'), KEYMAP.key('powers', 'forge'), KEYMAP.key('next_service', 'forge')):
            self.tab = {KEYMAP.key('salvage', 'forge'): 0, KEYMAP.key('reroll', 'forge'): 1, KEYMAP.key('powers', 'forge'): 2}.get(key, (self.tab + 1) % 3)
            self.choice = 0
            self.confirmation = None
        elif key in (KEYMAP.key('previous', 'forge'), KEYMAP.key('next', 'forge')):
            self.selected(state)
            self.selected_id = None
            self.item_index += -1 if key == KEYMAP.key('previous', 'forge') else 1
            self.slot = self.choice = 0
            self.confirmation = None
        elif key in (KEYMAP.key('previous_choice', 'forge'), KEYMAP.key('next_choice', 'forge')):
            self.choice += -1 if key == KEYMAP.key('previous_choice', 'forge') else 1
            self.confirmation = None
        elif key == KEYMAP.key('affix', 'forge'):
            item = self.selected(state)
            if item and item.affixes:
                self.slot = (self.slot + 1) % len(item.affixes)
            self.confirmation = None
        elif key == KEYMAP.key('confirm', 'forge'):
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
            return
        surface.fill((21, 22, 30))
        def text(message, x, y, color=(216, 208, 187)):
            surface.blit(font.render(message[:98], False, color), (x, y))
        text(f'Blacksmith / Forge / {state.gold} Gold / {KEYMAP.label("back")} back', 10, 10)
        text(self.amounts(dict(state.materials)), 10, 25)
        for tab, label in enumerate((KEYMAP.hint('{salvage} Salvage', 'forge'), KEYMAP.hint('{reroll} Reroll', 'forge'), KEYMAP.hint('{powers} Legendary', 'forge'))):
            pygame.draw.rect(surface, (68, 57, 41) if tab == self.tab else (37, 37, 48), (10 + tab * 160, 40, 148, 16))
            text(label, 16 + tab * 160, 43)
        text(KEYMAP.hint('{previous}/{next} item | {affix} affix | {previous_choice}/{next_choice} choice', 'forge'), 10, 173)
        item = self.selected(state)
        start = self.item_index - self.item_index % 6
        for index, carried in enumerate(state.inventory[start:start + 6]):
            text(('> ' if carried == item else '  ') + carried.name[:29], 10, 68 + index * 12)
        try:
            _, lines = self.preview(state)
            from textwrap import wrap
            row = 0
            for line in lines:
                for part in wrap(line, 43):
                    text(part, 204, 68 + row * 12)
                    row += 1
        except ValueError as error:
            text(str(error), 10, 153)
        if state.training.duration:
            t = state.training
            text(f'Dummy: {t.damage:.1f} dmg / {t.hits} hits / {t.criticals} crit / {t.duration:.2f}s / {t.dps:.1f} DPS', 10, 193)
        progress = [f'{c.level}{"+" if c.completed else ">" if c.available else "x"}' for c in state.challenges]
        text('Trials (+done >open xlocked): ' + ' '.join(progress[:8]), 10, 202)
        text('        ' + ' '.join(progress[8:]), 10, 214)
        text(self.error, 10, 225, (236, 152, 132))
        pygame.draw.rect(surface, (74, 53, 41) if self.confirmation else (39, 45, 54), (10, 240, 280, 20))
        pygame.draw.rect(surface, (39, 45, 54), (310, 240, 155, 20))
        text(KEYMAP.hint('{confirm} CONFIRM irreversible action', 'forge') if self.confirmation else KEYMAP.hint('{confirm} preview/confirm', 'forge'), 16, 245)
        text(KEYMAP.hint('{back} cancel', 'forge'), 316, 245)
