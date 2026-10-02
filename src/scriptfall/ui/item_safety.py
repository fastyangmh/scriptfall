"""Stable-ID manual selection and frozen destructive confirmation."""
from dataclasses import dataclass, field
import pygame
from scriptfall.ui.items import ItemPanel, RARITY_COLORS
from scriptfall.game.commands import ExecuteItemBatch, SetItemProtected
from scriptfall.game.item_safety import preview_batch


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

    @property
    def searching(self):
        return self.panel.organization.searching

    def reset(self):
        self.panel = ItemPanel(open=True)
        self.selected_ids.clear()
        self.confirmation = None
        self.observed_items = ()
        self.error = ''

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
        if self.panel.organization.handle(event, transform):
            self.confirmation = None
            self.rows(state)
            return True
        point = transform.point(event.pos) if transform and hasattr(event, 'pos') else getattr(event, 'pos', None)
        if event.type == pygame.MOUSEWHEEL:
            if self.confirmation:
                self.preview_page = max(0, min((len(self.confirmation.rows)-1)//4, self.preview_page-event.y))
            else:
                self.panel.scroll = max(0, min(self.panel.scroll-event.y, max(0, len(rows)-9)))
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and point:
            x, y = point
            if self.confirmation:
                if y >= 240:
                    event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN if x < 300 else pygame.K_ESCAPE)
                else:
                    return True
            elif 34 <= y < 142 and x < 242:
                self.panel.click(state, x, y)
                event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)
            elif y >= 240:
                event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN if x < 300 else pygame.K_ESCAPE)
            else:
                return True
        if event.type != pygame.KEYDOWN:
            return True
        if event.key == pygame.K_ESCAPE:
            self.confirmation = None
        elif self.confirmation and event.key in (pygame.K_UP, pygame.K_DOWN):
            self.preview_page = max(0, min((len(self.confirmation.rows)-1)//4, self.preview_page + (-1 if event.key == pygame.K_UP else 1)))
        elif event.key in (pygame.K_UP, pygame.K_DOWN):
            self.panel.navigate(state, -1 if event.key == pygame.K_UP else 1)
        elif event.key == pygame.K_SPACE:
            id = self.panel.selected_id
            if id:
                if id in self.selected_ids: self.selected_ids.remove(id)
                else: self.selected_ids.add(id)
                self.confirmation = None
        elif event.key == pygame.K_l:
            id = self.panel.selected_id
            if id:
                submit(SetItemProtected(id, not bool(getattr(event, "mod", 0) & pygame.KMOD_SHIFT), state.character_id))
                self.confirmation = None
        elif event.key == pygame.K_RETURN:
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
                    self.preview_page = 0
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
            text(f'EXACT {q.action.upper()} preview / {len(q.ids)} IDs / page {self.preview_page+1}/{(len(q.rows)+3)//4}', 12, 26)
            for index, row in enumerate(q.rows[self.preview_page*4:self.preview_page*4+4]):
                y = 44+index*40
                text((row.item.name if row.item else 'Missing item')[:70], 12, y, (244, 219, 140))
                text(row.id, 12, y+10)
                text((row.rejection or f'{row.item.rarity} / {row.gold} Gold / '+str(dict(row.materials)))[:85], 12, y+20)
                if row.warning: text('WARNING: '+row.warning, 12, y+30, (255, 150, 130))
            text(f'Total: {q.gold} Gold / '+', '.join(f'{v} {m}' for m,v in q.materials if v), 12, 210)
            text(q.rejection or ('Ready: confirm exact batch' if q.executable else 'Invalid batch: correct selection'), 12, 224, (255, 170, 130))
            text('Enter CONFIRM / Esc cancel / Up/Down or wheel pages', 12, 246)
        else:
            self.panel.organization.draw(surface, font)
            for index, item in enumerate(rows[self.panel.scroll:self.panel.scroll+9]):
                y = 34+index*12
                if item.id == self.panel.selected_id:
                    pygame.draw.rect(surface, (48, 44, 58), (10, y, 232, 12))
                clip = surface.get_clip(); surface.set_clip((12, y, 228, 12))
                text(('[*] ' if item.id in self.selected_ids else '[ ] ')+('LOCK ' if item.protected else '')+item.name, 12, y, RARITY_COLORS[item.rarity])
                surface.set_clip(clip)
            item = self.panel.selected(state)
            if item:
                text(item.name[:35], 250, 36)
                text(f'{item.rarity} / Lv {item.item_level} / +{item.enhancement_level}', 250, 50)
                text('Set: '+(item.set_name or 'none'), 250, 64)
                text('Protected from sale/salvage' if item.protected else 'Sale/salvage unprotected', 250, 78)
                text(item.id, 12, 156)
                text('Space/click: select ID / Up/Down: inspect / wheel: scroll', 12, 178)
            text('L protect / Shift+L unprotect (sale/salvage only)', 12, 198)
            text('Left: buy' if self.action == 'sell' else 'Tab/R: reroll / Shift+H: enhance', 12, 212)
            text(self.error[:75], 12, 226, (255, 150, 130))
            text('Enter preview selected IDs / Esc back', 12, 246)
