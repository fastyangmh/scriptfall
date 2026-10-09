"""Stable-ID manual selection and frozen destructive confirmation."""
from dataclasses import dataclass, field
import pygame
from scriptfall.ui.navigation import reject_action_repeat
from scriptfall.ui.items import ItemPanel, RARITY_COLORS
from scriptfall.game.commands import ExecuteItemBatch, SetItemProtected
from scriptfall.game.item_safety import preview_batch
from scriptfall.ui.navigation import buttons, cycle_focus, draw_text_view, elide, focus_step, hit, paint_controls, pointer


@dataclass
class SafeBatchPanel:
    action: str = 'sell'
    panel: ItemPanel = field(default_factory=lambda: ItemPanel(open=True))
    selected_ids: set = field(default_factory=set)
    confirmation: object = None
    character_id: str | None = None
    observed_items: tuple = ()
    preview_page: int = 0
    error: str = ''
    focus: str = 'list'
    action_index: int = 0
    detail_scroll: int = 0

    def controls(self):
        return buttons((('confirm', 'Enter CONFIRM' if self.confirmation else 'Enter Preview'), ('back', 'Esc Cancel' if self.confirmation else 'Esc Close')))

    def selection_controls(self):
        return buttons((('select', 'Space Select ID'), ('protect', 'Protect / unprotect')), y=184, width=460, height=17)

    @property
    def searching(self):
        return self.panel.organization.searching

    def reset(self):
        self.panel = ItemPanel(open=True)
        self.selected_ids.clear()
        self.confirmation = None
        self.observed_items = ()
        self.error = ''
        self.focus, self.action_index, self.detail_scroll = 'list', 0, 0

    def rows(self, state):
        if self.character_id != state.character_id:
            self.reset()
            self.character_id = state.character_id
        rows = self.panel.rows(state)
        self.selected_ids.intersection_update(i.id for i in rows)
        self.panel.selected(state)
        # Off-screen selections survive. Hidden/removed IDs do not.
        if self.observed_items != state.inventory:
            if self.confirmation is not None:
                self.error = 'Items changed; refresh and preview again'
                self.confirmation = None
            self.observed_items = state.inventory
        if self.confirmation is not None:
            current = preview_batch(state, self.action, self.confirmation.ids)
            if current != self.confirmation:
                self.error = 'Quote changed; refresh and preview again'
                self.confirmation = None
        return rows

    def handle(self, event, state, submit, transform=None):
        rows = self.rows(state)
        if reject_action_repeat(event):
            return True
        if not self.confirmation and self.panel.organization.handle(event, transform):
            self.rows(state)
            return True
        point = pointer(event, transform)
        if focus_step(event):
            self.focus = cycle_focus(self.focus, ('details', 'actions') if self.confirmation else ('list', 'details', 'actions'), focus_step(event))
            return True
        if event.type == pygame.MOUSEWHEEL:
            if self.confirmation:
                if point is None or pygame.Rect(10, 40, 460, 194).collidepoint(point):
                    self.detail_scroll = max(0, self.detail_scroll-event.y)
            elif point is None or pygame.Rect(10, 34, 232, 108).collidepoint(point):
                self.panel.scroll = max(0, min(self.panel.scroll-event.y, max(0, len(rows)-9)))
            elif pygame.Rect(248, 34, 222, 144).collidepoint(point):
                self.detail_scroll = max(0, self.detail_scroll-event.y)
            return True
        action = None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            controls = (*self.controls(), *(self.selection_controls() if not self.confirmation else ()))
            control = hit(controls, point)
            if control:
                action = control.action
                self.focus = 'actions'
                if control in self.controls():
                    self.action_index = self.controls().index(control)
            elif not self.confirmation and point and pygame.Rect(10, 34, 232, 108).collidepoint(point):
                index = self.panel.scroll+int((point[1]-34)//12)
                if index < len(rows):
                    self.panel.click(state, *point)
                    self.focus = 'list'
                    action = 'select'
            else:
                return True
        if event.type == pygame.KEYDOWN:
            if self.focus == 'actions' and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.action_index = (self.action_index+1) % len(self.controls())
                return True
            action = {pygame.K_ESCAPE: 'back', pygame.K_UP: 'previous', pygame.K_DOWN: 'next', pygame.K_SPACE: 'select', pygame.K_l: 'protect', pygame.K_RETURN: 'confirm', pygame.K_PAGEUP: 'page_up', pygame.K_PAGEDOWN: 'page_down'}.get(event.key)
            if event.key == pygame.K_RETURN and self.focus == 'actions':
                action = self.controls()[self.action_index].action
        if action == 'back':
            self.confirmation = None
        elif action in ('page_up', 'page_down') or action in ('previous', 'next') and (self.confirmation or self.focus == 'details'):
            self.detail_scroll = max(0, self.detail_scroll+(-5 if action in ('page_up', 'previous') else 5))
        elif action in ('previous', 'next'):
            self.panel.navigate(state, -1 if action == 'previous' else 1)
            self.detail_scroll = 0
        elif action == 'select' and not self.confirmation:
            id = self.panel.selected_id
            if id:
                if id in self.selected_ids: self.selected_ids.remove(id)
                else: self.selected_ids.add(id)
        elif action == 'protect' and not self.confirmation:
            item = self.panel.selected(state)
            if item:
                protected = not item.protected if event.type == pygame.MOUSEBUTTONDOWN else not bool(getattr(event, 'mod', 0) & pygame.KMOD_SHIFT)
                submit(SetItemProtected(item.id, protected, state.character_id))
        elif action == 'confirm':
            if self.confirmation:
                if self.confirmation.executable:
                    submit(ExecuteItemBatch(self.confirmation))
                    self.selected_ids.clear()
                    self.confirmation = None
                else:
                    self.error = 'Correct selection and preview again'
            else:
                try:
                    self.confirmation = preview_batch(state, self.action, tuple(i.id for i in rows if i.id in self.selected_ids))
                    self.preview_page = self.detail_scroll = 0
                    self.error = ''
                except ValueError as error:
                    self.error = str(error)
        return True

    def draw(self, surface, state, font):
        rows = self.rows(state)
        surface.fill((18, 18, 28))
        def text(message, x, y, color=(210, 207, 194)):
            surface.blit(font.render(message, False, color), (x, y))
        text(f'{self.action.upper()} / {len(self.selected_ids)} selected / {sum(not i.protected for i in rows)} eligible shown / {sum(not i.protected for i in state.inventory)} carried', 12, 10)
        if self.confirmation:
            q = self.confirmation
            text(f'EXACT {q.action.upper()} preview / {len(q.ids)} IDs', 12, 26)
            lines = []
            for row in q.rows:
                lines += [row.item.name if row.item else 'Missing item', row.id,
                          row.rejection or f'{row.item.rarity} / {row.gold} Gold / '+str(dict(row.materials))]
                if row.warning: lines += ['WARNING: '+row.warning]
            lines += [f'Total: {q.gold} Gold / '+', '.join(f'{v} {m}' for m,v in q.materials if v),
                      q.rejection or ('Ready: confirm exact batch' if q.executable else 'Invalid batch: correct selection')]
            self.detail_scroll = draw_text_view(surface, font, pygame.Rect(10, 42, 460, 192), lines, self.detail_scroll)
        else:
            self.panel.organization.draw(surface, font)
            for index, item in enumerate(rows[self.panel.scroll:self.panel.scroll+9]):
                y = 34+index*12
                if item.id == self.panel.selected_id:
                    pygame.draw.rect(surface, (48, 44, 58), (10, y, 232, 12))
                clip = surface.get_clip(); surface.set_clip((12, y, 228, 12))
                label = ('[*] ' if item.id in self.selected_ids else '[ ] ')+('LOCK ' if item.protected else '')+item.name
                text(elide(label, font, 222), 12, y, RARITY_COLORS[item.rarity])
                surface.set_clip(clip)
            item = self.panel.selected(state)
            if item:
                self.detail_scroll = draw_text_view(surface, font, pygame.Rect(248, 34, 222, 140), self.panel.detail_lines(state), self.detail_scroll)
                text('ID '+item.id[:8]+'...'+item.id[-4:], 12, 156)
            text('L protect / Shift+L unprotect (sale/salvage only)', 12, 198)
            text(f'{len(self.selected_ids)} selected / {sum(not i.protected for i in rows)} eligible / Tab focus: '+self.focus, 12, 212)
            text(self.error[:75], 12, 226, (255, 150, 130))
            paint_controls(surface, font, self.selection_controls())
        paint_controls(surface, font, self.controls(), selected=self.controls()[self.action_index].action if self.focus == 'actions' else None)
