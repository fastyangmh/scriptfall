"""Native-resolution ground labels and read-only, stable-ID inspection."""
from dataclasses import dataclass
import pygame
from scriptfall.game.commands import PickupItem
from scriptfall.game.items.models import ItemView
from scriptfall.ui.items import ItemPanel, RARITY_COLORS
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.navigation import Control, draw_text_view, elide, hit, paint_controls


@dataclass(frozen=True)
class LootLabel:
    item_id: str | None
    rect: pygame.Rect
    text: str
    marker: tuple[int, int]
    color: tuple[int, int, int]
    overflow_ids: tuple[str, ...] = ()


def visible_items(state, offset):
    """The same visible, filtered viewport set serves labels and inspection."""
    return tuple(sorted((item for item in state.ground_items if item.position
        and state.loot_filter.allows(item)
        and 0 <= item.position[0]-offset[0] < 360
        and 0 <= item.position[1]-offset[1] < 210), key=lambda item: (item.position[1], item.id)))


def _lane_ranges(lane, reserved):
    """Free vertical ranges after higher-priority spatial labels are reserved."""
    ranges = []
    top = lane.top
    for bounds in sorted((pygame.Rect(rect).inflate(4, 4) for rect in reserved), key=lambda rect: rect.top):
        if not lane.colliderect(bounds):
            continue
        if bounds.top > top:
            ranges.append((top, min(lane.bottom, bounds.top)))
        top = max(top, bounds.bottom)
    if top < lane.bottom:
        ranges.append((top, lane.bottom))
    return ranges


def label_layout(state, font, offset, area, *, visible=True, reserved=()):
    """Measured lanes avoid world labels and retain dense stacks as overflow."""
    if not visible:
        return ()
    world = pygame.Rect(area)
    area = world.inflate(-8, -8)
    lane_width = area.width // 3
    height = font.get_linesize()+4
    step = height+3
    lanes = [[], [], []]
    labels = []
    for item in visible_items(state, offset):
        x, y = item.position[0]-offset[0], item.position[1]-offset[1]
        if not (0 <= x < 360 and 0 <= y < 210):
            continue
        lane = min(2, int(x/120))
        marker = (round(world.x+x*world.width/360), round(world.y+y*world.height/210))
        lanes[lane].append((item, marker))
    for lane, items in enumerate(lanes):
        lane_rect = pygame.Rect(area.x+lane*lane_width, area.top, lane_width-4, area.height)
        ranges = _lane_ranges(lane_rect, reserved)
        # Pack from the bottom to reserve enough room for each later label,
        # while allowing earlier labels to stay near their world marker.
        latest = [top for begin, end in reversed(ranges)
                  for top in range(end-height, begin-1, -step)]
        capacity = len(latest)
        if not capacity:
            continue
        overflow = items[capacity-1:] if len(items) > capacity else []
        shown = items[:capacity-1] if overflow else items
        count = len(shown)+bool(overflow)
        latest = tuple(reversed(latest[:count]))
        bottom = area.top
        for index in range(count):
            more = index == len(shown)
            item, marker = overflow[0] if more else shown[index]
            text = f'+{len(overflow)} more / inspect' if more else item.name
            label = elide(text, font, lane_width-12)
            preferred = marker[1]+8
            choices = [max(low, min(preferred, high)) for begin, end in ranges
                       if (low := max(bottom, begin)) <= (high := min(latest[index], end-height))]
            top = min(choices, key=lambda value: (abs(value-preferred), value))
            bounds = pygame.Rect(lane_rect.x, top, min(lane_width-4, font.size(label)[0]+8), height)
            labels.append(LootLabel(None if more else item.id, bounds, label, marker,
                (240, 210, 151) if more else RARITY_COLORS[item.rarity],
                tuple(item.id for item, _ in overflow) if more else ()))
            bottom = bounds.bottom+3
    return tuple(labels)


class GroundLoot:
    def __init__(self):
        self.labels = ()
        self.selected_id = None
        self.scroll = 0
        self.panel = pygame.Rect(968, 218, 296, 344)
        self.error = ''
        self.attempt_after_event = None
        self.offset = (0, 0)
        self.visible = True

    def candidates(self, state):
        return visible_items(state, self.offset) if self.visible else ()

    def select(self, item_id):
        self.selected_id, self.scroll = item_id, 0
        self.error, self.attempt_after_event = '', None

    def cycle(self, state, delta):
        ids = [item.id for item in self.candidates(state)]
        if ids:
            index = ids.index(self.selected_id) if self.selected_id in ids else (-1 if delta > 0 else 0)
            self.select(ids[(index+delta) % len(ids)])

    def pickup(self, state, submit):
        item = self.selected(state)
        if item and submit is not None:
            self.error = ''
            self.attempt_after_event = state.events[-1].id if state.events else 0
            submit(PickupItem(item.id))

    def selected(self, state):
        item = next((item for item in self.candidates(state) if item.id == self.selected_id), None)
        if item is None:
            self.selected_id = None
        return item

    def sync(self, state, font, presentation, area, *, reserved=()):
        self.offset, self.visible = presentation.offset, presentation.show_loot
        self.labels = label_layout(state, font, presentation.offset, area,
                                   visible=presentation.show_loot, reserved=reserved)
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
        return (Control('pickup', 'Enter Pick up (nearby)', pygame.Rect(980, 490, 272, 28)),
                Control('close', 'Esc Close inspection', pygame.Rect(980, 524, 272, 28)),
                Control('previous', 'Shift+Tab Prev', pygame.Rect(980, 252, 132, 28)),
                Control('next', 'Tab Next', pygame.Rect(1120, 252, 132, 28)))

    def handle(self, event, state, point, submit=None):
        item = self.selected(state)
        # Live inspection shares gameplay's native-shortcut exclusion. In
        # particular, Ctrl/Cmd/Alt+Enter must never become an ordinary pickup.
        if (event.type == pygame.KEYDOWN
                and getattr(event, 'mod', 0) & (pygame.KMOD_CTRL | pygame.KMOD_GUI | pygame.KMOD_ALT)):
            return False
        if (event.type == pygame.KEYDOWN and event.key == KEYMAP.key('confirm', 'menu')
                and getattr(event, 'mod', 0) & pygame.KMOD_SHIFT):
            self.cycle(state, 1)
            return True
        if item and event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            self.cycle(state, -1 if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1)
            return True
        if item and event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            self.pickup(state, submit)
            return True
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
            elif control and control.action in ('previous', 'next'):
                self.cycle(state, -1 if control.action == 'previous' else 1)
            elif control and control.action == 'pickup' and submit is not None:
                self.pickup(state, submit)
            return True
        label = next((label for label in self.labels if label.rect.collidepoint(point)), None)
        if label:
            self.select(label.item_id or label.overflow_ids[0])
            return True
        return False

    def draw_labels(self, surface, font):
        for label in self.labels:
            pygame.draw.line(surface, (98, 101, 107), label.marker, label.rect.midtop)
        for label in self.labels:
            pygame.draw.rect(surface, (15, 17, 24), label.rect)
            surface.blit(font.render(label.text, True, label.color), (label.rect.x+4, label.rect.y+2))

    def draw_inspection(self, surface, state, font):
        item = self.selected(state)
        if item is None:
            return
        pygame.draw.rect(surface, (24, 31, 44), self.panel)
        ids = [candidate.id for candidate in self.candidates(state)]
        surface.blit(font.render(f'GROUND ITEM {ids.index(item.id)+1}/{len(ids)} / LIVE', True, (240, 210, 151)), (980, 226))
        if isinstance(item, ItemView):
            lines = ItemPanel().detail_lines(state, item)
            lines += ItemPanel(comparison_page=True).detail_lines(state, item)
        else:
            lines = [item.name, 'Item ID: '+item.id]
        lines += ['Inspection does not pick up the item.', 'Pickup still requires range and capacity.']
        if self.error:
            lines.insert(0, 'Pickup rejected: '+self.error)
        self.scroll = draw_text_view(surface, font, pygame.Rect(980, 288, 272, 192), lines, self.scroll)
        paint_controls(surface, font, self.controls(), selected='pickup')
