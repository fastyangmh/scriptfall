"""Native-resolution ground labels and read-only, stable-ID inspection."""
from dataclasses import dataclass
import pygame
from scriptfall.game.commands import PickupItem
from scriptfall.game.items.models import ItemView
from scriptfall.ui.items import ItemPanel, RARITY_COLORS
from scriptfall.ui.navigation import Control, draw_text_view, elide, hit, paint_controls


@dataclass(frozen=True)
class LootLabel:
    item_id: str
    rect: pygame.Rect
    text: str
    marker: tuple[int, int]
    color: tuple[int, int, int]


def label_layout(state, font, offset, area, *, visible=True):
    """Measured lanes; only items supplied by the fog-limited snapshot exist."""
    if not visible:
        return ()
    world = pygame.Rect(area)
    area = world.inflate(-8, -8)
    lane_width = area.width // 3
    height = font.get_linesize()+4
    bottom = [area.top]*3
    labels = []
    for item in sorted((item for item in state.ground_items if item.position and state.loot_filter.allows(item)),
                       key=lambda item: (item.position[1], item.id)):
        x, y = item.position[0]-offset[0], item.position[1]-offset[1]
        if not (0 <= x < 360 and 0 <= y < 210):
            continue
        lane = min(2, int(x/120))
        marker = (round(world.x+x*world.width/360), round(world.y+y*world.height/210))
        label = elide(item.name, font, lane_width-12)
        top = max(bottom[lane], min(area.bottom-height, marker[1]+8))
        if top+height > area.bottom:
            continue
        bounds = pygame.Rect(area.x+lane*lane_width, top, min(lane_width-4, font.size(label)[0]+8), height)
        labels.append(LootLabel(item.id, bounds, label, marker, RARITY_COLORS[item.rarity]))
        bottom[lane] = bounds.bottom+3
    return tuple(labels)


class GroundLoot:
    def __init__(self):
        self.labels = ()
        self.selected_id = None
        self.scroll = 0
        self.panel = pygame.Rect(968, 218, 296, 344)
        self.error = ''
        self.attempt_after_event = None

    def selected(self, state):
        item = next((item for item in state.ground_items
                     if item.id == self.selected_id and state.loot_filter.allows(item)), None)
        if item is None:
            self.selected_id = None
        return item

    def sync(self, state, font, presentation, area):
        self.labels = label_layout(state, font, presentation.offset, area, visible=presentation.show_loot)
        if not presentation.show_loot:
            self.selected_id = None
        self.selected(state)
        if self.attempt_after_event is not None:
            for event in state.events:
                if event.id > self.attempt_after_event and event.type == 'pickup_rejected' and event.target_id == self.selected_id:
                    self.error = str(event.data['message'])
                    self.scroll = 0
                    self.attempt_after_event = event.id

    def controls(self):
        return (Control('pickup', 'Pick up (nearby)', pygame.Rect(980, 490, 272, 28)),
                Control('close', 'Esc Close inspection', pygame.Rect(980, 524, 272, 28)))

    def handle(self, event, state, point, submit=None):
        item = self.selected(state)
        if item and event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.selected_id = None
            return True
        if item and event.type == pygame.KEYDOWN and event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.scroll = max(0, self.scroll+(-10 if event.key == pygame.K_PAGEUP else 10))
            return True
        if item and event.type == pygame.MOUSEWHEEL and point and self.panel.collidepoint(point):
            self.scroll = max(0, self.scroll-event.y*3)
            return True
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1 or point is None:
            return False
        if item and self.panel.collidepoint(point):
            control = hit(self.controls(), point)
            if control and control.action == 'close':
                self.selected_id = None
            elif control and control.action == 'pickup' and submit is not None:
                self.error = ''
                self.attempt_after_event = state.events[-1].id if state.events else 0
                submit(PickupItem(item.id))
            return True
        label = next((label for label in self.labels if label.rect.collidepoint(point)), None)
        if label:
            self.selected_id, self.scroll = label.item_id, 0
            self.error, self.attempt_after_event = '', None
            return True
        return False

    def draw_labels(self, surface, font):
        for label in self.labels:
            pygame.draw.line(surface, (98, 101, 107), label.marker, label.rect.midtop)
            pygame.draw.rect(surface, (15, 17, 24), label.rect)
            surface.blit(font.render(label.text, True, label.color), (label.rect.x+4, label.rect.y+2))

    def draw_inspection(self, surface, state, font):
        item = self.selected(state)
        if item is None:
            return
        pygame.draw.rect(surface, (24, 31, 44), self.panel)
        surface.blit(font.render('GROUND ITEM / LIVE', True, (240, 210, 151)), (980, 226))
        if isinstance(item, ItemView):
            lines = ItemPanel().detail_lines(state, item)
            lines += ItemPanel(comparison_page=True).detail_lines(state, item)
        else:
            lines = [item.name, 'Item ID: '+item.id]
        lines += ['Inspection does not pick up the item.', 'Pickup still requires range and capacity.']
        if self.error:
            lines.insert(0, 'Pickup rejected: '+self.error)
        self.scroll = draw_text_view(surface, font, pygame.Rect(980, 252, 272, 228), lines, self.scroll)
        paint_controls(surface, font, self.controls())
