"""Single-item reversible transfers hosted by the ordinary town-service modal."""
from dataclasses import dataclass, field, replace
import pygame
from scriptfall.ui.navigation import reject_action_repeat
from textwrap import wrap
from scriptfall.ui.items import ItemPanel
from scriptfall.ui.bindings import KEYMAP
from scriptfall.game.commands import DepositItem, WithdrawItem
from scriptfall.ui.navigation import buttons, cycle_focus, focus_step, hit, paint_controls, pointer


@dataclass
class StashPanel:
    panes: tuple = field(default_factory=lambda: (ItemPanel(open=True), ItemPanel(open=True)))
    storing: bool = True
    error: str = ''
    character_id: str | None = None
    focus: str = 'inventory'
    action_index: int = 0

    def controls(self):
        if self.searching:
            return ()
        return buttons((('transfer', 'Enter DEPOSIT' if self.storing else 'Enter WITHDRAW'), ('protect', 'Protect / unprotect'), ('back', 'Esc Close')))

    @property
    def searching(self):
        return any(panel.organization.searching for panel in self.panes)

    def view(self, state):
        if state.character_id != self.character_id:
            self.character_id = state.character_id
            self.panes = (ItemPanel(open=True), ItemPanel(open=True))
            self.error = ''
        return state if self.storing else replace(state, inventory=state.stash, inventory_capacity=state.stash_capacity)

    def handle(self, event, state, submit, transform=None):
        if reject_action_repeat(event):
            return True
        # Capture belongs to the pane that started it, including header clicks.
        owner = next((index for index, pane in enumerate(self.panes) if pane.organization.searching), None)
        if owner is not None:
            self.storing = owner == 0
        view = self.view(state)
        panel = self.panes[0 if self.storing else 1]
        panel.rows(view)
        if panel.organization.handle(event, transform):
            if panel.selected_id not in {item.id for item in panel.rows(view)}:
                panel.selected_id = None
            return True
        if panel.organization.searching:
            return True
        point = pointer(event, transform)
        if focus_step(event):
            self.focus = cycle_focus(self.focus, ('inventory', 'stash', 'details', 'actions'), focus_step(event))
            if self.focus in ('inventory', 'stash'):
                self.storing = self.focus == 'inventory'
            return True
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_l:
                item = panel.selected(view)
                if item:
                    from scriptfall.game.commands import SetItemProtected
                    submit(SetItemProtected(item.id, not bool(getattr(event, "mod", 0) & pygame.KMOD_SHIFT), state.character_id))
                return True
            if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN) or self.focus == 'details' and event.key in (pygame.K_UP, pygame.K_DOWN):
                panel.detail_scroll = max(0, panel.detail_scroll + (-1 if event.key in (pygame.K_PAGEUP, pygame.K_UP) else 1)*3)
            elif self.focus == 'actions' and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.action_index = (self.action_index+(-1 if event.key == pygame.K_LEFT else 1)) % len(self.controls())
            elif KEYMAP.action(event, 'stash') in ('previous', 'next'):
                panel.navigate(view, -1 if KEYMAP.matches(event, 'previous', 'stash') else 1)
            elif KEYMAP.matches(event, 'transfer', 'stash'):
                action = self.controls()[self.action_index].action if self.focus == 'actions' else 'transfer'
                if action == 'transfer': self.transfer(state, submit)
                elif action == 'protect': panel.activate('protect', view, submit)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and point:
            x, y = point
            control = hit(self.controls(), point)
            if control:
                self.focus = 'actions'
                self.action_index = self.controls().index(control)
                if control.action == 'transfer': self.transfer(state, submit)
                elif control.action == 'protect': panel.activate('protect', view, submit)
                return True
            if 0 <= x < 480 and 0 <= y < 22:
                self.storing = x < 240
                self.focus = 'inventory' if self.storing else 'stash'
            elif 10 <= x < 242 and 34 <= y < 142:
                panel.click(view, x, y)
                self.focus = 'inventory' if self.storing else 'stash'
            elif 10 <= x < 470 and 149 <= y < 234:
                self.focus = 'details'
        elif event.type == pygame.MOUSEWHEEL:
            if point is None or pygame.Rect(10, 34, 232, 108).collidepoint(point):
                panel.scroll = max(0, min(panel.scroll-event.y, max(0, len(panel.rows(view))-9)))
            elif pygame.Rect(10, 149, 460, 85).collidepoint(point):
                panel.detail_scroll = max(0, panel.detail_scroll-event.y)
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
        hint = 'Done / Enter / Esc finishes search before pane actions' if self.searching else f'{len(panel.rows(view))} visible / Tab focus: {self.focus} / PgUp/PgDn details'
        surface.blit(font.render(hint, False, (200, 205, 220)), (12, 224))
        surface.blit(font.render(self.error[:72], False, (255, 155, 140)), (12, 235))
        controls = self.controls()
        paint_controls(surface, font, controls, selected=controls[self.action_index % len(controls)].action if controls and self.focus == 'actions' else None)
        panel.organization.draw(surface, font)
