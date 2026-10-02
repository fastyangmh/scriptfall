"""Single-item reversible transfers hosted by the ordinary town-service modal."""
from dataclasses import dataclass, field, replace
import pygame
from textwrap import wrap
from scriptfall.ui.items import ItemPanel
from scriptfall.ui.bindings import KEYMAP
from scriptfall.game.commands import DepositItem, WithdrawItem


@dataclass
class StashPanel:
    panes: tuple = field(default_factory=lambda: (ItemPanel(open=True), ItemPanel(open=True)))
    storing: bool = True
    error: str = ''
    character_id: str | None = None

    @property
    def searching(self):
        return self.panes[0 if self.storing else 1].organization.searching

    def view(self, state):
        if state.character_id != self.character_id:
            self.character_id = state.character_id
            self.panes = (ItemPanel(open=True), ItemPanel(open=True))
            self.error = ''
        return state if self.storing else replace(state, inventory=state.stash, inventory_capacity=state.stash_capacity)

    def handle(self, event, state, submit, transform=None):
        view = self.view(state)
        panel = self.panes[0 if self.storing else 1]
        panel.rows(view)
        if panel.organization.handle(event, transform):
            if panel.selected_id not in {item.id for item in panel.rows(view)}:
                panel.selected_id = None
            return True
        point = transform.point(event.pos) if transform and hasattr(event, 'pos') else getattr(event, 'pos', None)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_l:
                item = panel.selected(view)
                if item:
                    from scriptfall.game.commands import SetItemProtected
                    submit(SetItemProtected(item.id, not bool(getattr(event, "mod", 0) & pygame.KMOD_SHIFT), state.character_id))
                return True
            if KEYMAP.matches(event, 'switch', 'stash'):
                self.storing = not self.storing
            elif KEYMAP.action(event, 'stash') in ('previous', 'next'):
                panel.navigate(view, -1 if KEYMAP.matches(event, 'previous', 'stash') else 1)
            elif KEYMAP.matches(event, 'transfer', 'stash'):
                self.transfer(state, submit)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and point:
            x, y = point
            if 0 <= x < 480 and 0 <= y < 22:
                self.storing = x < 240
            elif 10 <= x < 242 and 34 <= y < 142:
                panel.click(view, x, y)
            elif 12 <= x < 290 and 246 <= y < 258:
                self.transfer(state, submit)
        elif event.type == pygame.MOUSEWHEEL:
            panel.scroll = max(0, min(panel.scroll-event.y, max(0, len(panel.rows(view))-9)))
        return True

    def transfer(self, state, submit):
        view = self.view(state)
        panel = self.panes[0 if self.storing else 1]
        item = next((i for i in panel.rows(view) if i.id == panel.selected_id), None)
        if item is None:
            self.error = 'Select a visible item first'
            return
        command = DepositItem if self.storing else WithdrawItem
        submit(command(item.id, state.character_id))

    def draw(self, surface, state, font):
        view = self.view(state)
        panel = self.panes[0 if self.storing else 1]
        panel.draw(surface, view, font)
        pygame.draw.rect(surface, (18, 18, 28), (0, 0, 480, 22))
        titles = (f'Inventory {len(state.inventory)}/{state.inventory_capacity}',
                  f'Stash {len(state.stash)}/{state.stash_capacity}')
        for index, title in enumerate(titles):
            surface.blit(font.render(('> ' if index == (0 if self.storing else 1) else '  ') + title, False, (240, 215, 150)), (12+240*index, 10))
        # Reuse the detail renderer below; replace equipment rows with stored metadata.
        pygame.draw.rect(surface, (18, 18, 28), (250, 34, 230, 108))
        item = panel.selected(view)
        if item:
            lines = [f'Enhancement +{item.enhancement_level} / {item.slot}']
            if item.legendary_power:
                lines += ['POWER: ' + item.legendary_power.name, *wrap(item.legendary_power.description, 35)]
            if item.set_id:
                from scriptfall.ui.items import set_tooltip_lines
                lines += [item.set_name, *set_tooltip_lines(state, item)]
            clip = surface.get_clip()
            surface.set_clip((250, 34, 230, 108))
            for index, line in enumerate(lines):
                surface.blit(font.render(line, False, (215, 205, 185)), (252, 34+index*12))
            surface.set_clip(clip)

        pygame.draw.rect(surface, (18, 18, 28), (0, 224, 480, 46))
        surface.blit(font.render(f'{len(panel.rows(view))} visible / Tab switches / L protect / Shift+L unprotect', False, (200, 205, 220)), (12, 224))
        surface.blit(font.render(self.error[:72], False, (255, 155, 140)), (12, 235))
        surface.blit(font.render('Enter: ' + ('DEPOSIT' if self.storing else 'WITHDRAW') + ' selected item', False, (240, 215, 150)), (12, 246))
        surface.blit(font.render('Close', False, (200, 205, 220)), (360, 246))
        panel.organization.draw(surface, font)
