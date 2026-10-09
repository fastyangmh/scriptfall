"""Rarity loot labels, inventory/equipment inspection and objective comparisons."""
from dataclasses import dataclass, field
import pygame
from scriptfall.game.commands import ItemCommand
from scriptfall.game.items.models import ItemView, Rarity
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.models import Snapshot
from scriptfall.game.stats import StatModifier
from scriptfall.game.equipment import compare_item, resolve_slot
from scriptfall.game.inventory import ItemError
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.ui.input import drop_selected, equip_selected, unequip_selected
from textwrap import wrap
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.navigation import reject_action_repeat
from scriptfall.ui.navigation import (Control, buttons, cycle_focus, draw_text_view, elide, focus_step,
                                     hit, paint_controls, pointer, tab_step)

RARITY_COLORS = {
    Rarity.COMMON: (200, 200, 190), Rarity.MAGIC: (100, 160, 255),
    Rarity.RARE: (245, 205, 85), Rarity.LEGENDARY: (255, 140, 50),
}
VISIBLE_ROWS = 9
LIST_Y, ROW_HEIGHT = 34, 12


def modifier_label(modifier: StatModifier) -> str:
    if modifier.percent:
        value = f'{modifier.percent * 100:+.1f}%'
    elif modifier.stat in ('critical_chance', 'critical_damage', 'physical_damage', 'fire_damage', 'cold_damage', 'lightning_damage', 'poison_damage', 'cooldown_reduction'):
        value = f'{modifier.flat * 100:+.1f}%'
    else:
        value = f'{modifier.flat:+g}'
    return value + ' ' + modifier.stat.replace('_', ' ')


def loot_labels(items, font, offset=(0, 0)):
    """Three independent vertical lanes, sorted once; bounded visible labels."""
    bottom = [8, 8, 8]
    result = []
    for item in sorted((i for i in items if i.position), key=lambda i: (i.position[1], i.id)):
        x, y = round(item.position[0] - offset[0]), round(item.position[1] - offset[1])
        if not -8 <= x <= 368 or not -8 <= y <= 210:
            continue
        lane = max(0, min(2, x // 120))
        label = font.render(item.name[:23], False, RARITY_COLORS[item.rarity])
        label_y = max(bottom[lane], y + 6)
        if label_y > 198:
            continue
        result.append((item, label, (lane * 120 + 4, label_y), (x, y)))
        bottom[lane] = label_y + 12
    return result


def draw_ground_loot(surface: pygame.Surface, state: Snapshot, font: pygame.font.Font,
                     offset: tuple[int, int] = (0, 0), *, assets=None, visible=True,
                     show_status: bool = True) -> None:
    if show_status and state.auto_loot_enabled:
        surface.blit(font.render(state.auto_loot_status or 'Auto-Loot enabled', False, (242, 220, 147)), (4, 184))
    for item in state.ground_items:
        if not state.loot_filter.allows(item):
            continue
        if item.position is None:
            continue
        x, y = round(item.position[0] - offset[0]), round(item.position[1] - offset[1])
        color = RARITY_COLORS[item.rarity]
        pygame.draw.line(surface, color, (x, y - 8), (x, y - 3))
        if assets and isinstance(item, ItemView):
            surface.blit(assets.sprite('item_' + item.item_type), (x - 4, y - 4))
        else:
            pygame.draw.polygon(surface, color, ((x, y - 3), (x + 3, y), (x, y + 3), (x - 3, y)))
    if visible:
        for item, label, pos, marker in loot_labels((i for i in state.ground_items if state.loot_filter.allows(i)), font, offset):
            pygame.draw.line(surface, (74, 69, 61), marker, pos)
            pygame.draw.rect(surface, (15, 17, 24), (*pos, label.get_width() + 2, 10))
            surface.blit(label, pos)


def comparison_data(state, item, slot=None):
    occupied = {view.slot for view in state.equipment if view.item}
    current_slot = next((view.slot for view in state.equipment if view.item and view.item.id == item.id), None)
    resolved = current_slot if current_slot is not None and slot is None else resolve_slot(BASE_ITEMS[item.base_id], occupied, slot)
    current = next(view.item for view in state.equipment if view.slot == resolved)
    return resolved, current, compare_item(state.base_stats, state.primary_stat,
        state.intrinsic_modifiers, state.equipment, item, resolved, class_id=state.class_id)


def set_tooltip_lines(state, item):
    """Factual contribution and all active/future thresholds, shared with tests."""
    if not item.set_id:
        return ()
    from scriptfall.game.items.sets import EQUIPMENT_SETS, equipped_sets
    definition = EQUIPMENT_SETS[item.set_id]
    facts = next((s for s in equipped_sets(tuple((v.slot, v.item) for v in state.equipment), state.class_id)
                  if s.id == item.set_id), None)
    count = facts.equipped_pieces if facts else 0
    contributes = bool(facts and item.set_piece_id in facts.piece_ids
                       and any(v.item and v.item.id == item.id for v in state.equipment))
    worn = any(v.item and v.item.id == item.id for v in state.equipment)
    contribution = ('Equipped piece' if contributes else 'Equipped piece: not counted' if worn else
                    'Stashed piece: not counted' if any(i.id == item.id for i in state.stash) else
                    'Ground piece: not counted' if any(i.id == item.id for i in state.ground_items) else 'Carried piece: not counted')
    title = f'{definition.name}: {count}/4 | Requires {definition.class_id} | {contribution}'
    return (title, *(f'[{"ACTIVE" if facts and facts.bonuses[i].active else "LOCKED"}] {b.pieces}: {b.description}'
                     for i, b in enumerate(definition.bonuses)))


STAT_GROUPS = (
    ('Core', ('strength', 'dexterity', 'intelligence', 'max_health', 'max_resource')),
    ('Offense', ('attack_power', 'attack_speed', 'critical_chance', 'critical_damage', 'physical_damage', 'fire_damage', 'cold_damage', 'lightning_damage', 'poison_damage')),
    ('Defense', ('armor', 'fire_resistance', 'cold_resistance')),
    ('Utility', ('movement_speed', 'cooldown_reduction', 'resource_regeneration')),
)


PERCENT_STATS = frozenset(('critical_chance', 'critical_damage', 'physical_damage',
                         'fire_damage', 'cold_damage', 'lightning_damage',
                         'poison_damage', 'cooldown_reduction'))


def stat_value(stats, name):
    value = getattr(stats, name)
    return f'{value:.1%}' if name in PERCENT_STATS else f'{value:.3g}'


@dataclass
class Organization:
    sort: str | None = None
    descending: bool = False
    text: str = ''
    rarity: Rarity | None = None
    slot: EquipmentSlot | None = None
    searching: bool = False
    hover: str | None = field(default=None, compare=False)
    _cached_items: object = field(default=None, init=False, repr=False, compare=False)
    _cached_signature: object = field(default=None, init=False, repr=False, compare=False)
    _cached_rows: tuple = field(default=(), init=False, repr=False, compare=False)

    def controls(self):
        values = (self.sort or 'slots', 'desc' if self.descending else 'asc',
                  self.rarity or 'all', self.slot or 'all', 'done' if self.searching else 'search', 'clear')
        return tuple(Control(action, KEYMAP.label(action, 'organization')+':'+str(value),
                             pygame.Rect(12+76*index, 22, 74, 12))
                     for index, (action, value) in enumerate(zip(('sort', 'direction', 'rarity', 'slot', 'search', 'clear'), values)))

    def rows(self, items):
        from scriptfall.game.items.organization import organized_items
        signature = self.sort, self.descending, self.text, self.rarity, self.slot
        if items is not self._cached_items or signature != self._cached_signature:
            self._cached_rows = organized_items(items, sort=self.sort, descending=self.descending,
                                                text=self.text, rarity=self.rarity, slot=self.slot)
            self._cached_items, self._cached_signature = items, signature
        return self._cached_rows

    def handle(self, event, transform=None):
        if event.type == pygame.MOUSEMOTION:
            control = hit(self.controls(), pointer(event, transform))
            self.hover = control.action if control else None
        if self.searching and event.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT, pygame.TEXTEDITING):
            if event.type == pygame.TEXTINPUT:
                self.text = (self.text + event.text)[:80]
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                    self.searching = False
                elif event.key == pygame.K_BACKSPACE:
                    self.text = self.text[:-1]
            return True
        if self.searching and event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL):
            point = pointer(event, transform)
            if point is not None and pygame.Rect(0, 258, 480, 12).collidepoint(point):
                # This row covers the underlying pane's lower actions while
                # editing. Its visible text owns clicks, including wheel input.
                return True
        action = None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            control = hit(self.controls(), pointer(event, transform))
            action = control.action if control else None
        elif event.type == pygame.KEYDOWN:
            action = KEYMAP.action(event, 'organization')
        if action == 'sort':
            choices = (None, 'name', 'rarity', 'level')
            self.sort = choices[(choices.index(self.sort)+1) % len(choices)]
        elif action == 'direction':
            self.descending = not self.descending
        elif action in ('rarity', 'slot'):
            choices = (None, *(Rarity if action == 'rarity' else EquipmentSlot))
            setattr(self, action, choices[(choices.index(getattr(self, action))+1) % len(choices)])
        elif action == 'search':
            self.searching = not self.searching
        elif action == 'clear':
            self.text, self.rarity, self.slot = '', None, None
        return action is not None

    def draw(self, surface, font):
        for control in self.controls():
            clip = surface.get_clip()
            surface.set_clip(clip.clip(control.rect))
            pygame.draw.rect(surface, (31, 33, 45), control.rect)
            surface.blit(font.render(control.label, False, (200, 205, 220)), control.rect.topleft)
            if control.action == self.hover:
                pygame.draw.rect(surface, (180, 187, 205), control.rect, 1)
            surface.set_clip(clip)
        if self.text or self.searching:
            pygame.draw.rect(surface, (18, 18, 28), (0, 258, 480, 12))
            surface.blit(font.render('Search: ' + self.text + ('_' if self.searching else ''), False, (240, 220, 150)), (12, 258))


@dataclass
class ItemPanel:
    open: bool = False
    selected_id: str | None = None
    selected_slot: EquipmentSlot | None = None
    scroll: int = 0
    stats_page: bool = False
    comparison_page: bool = False
    comparison_slot: EquipmentSlot | None = None
    organization: Organization = field(default_factory=Organization)
    character_id: str | None = None
    focus: str = 'inventory'
    action_index: int = 0
    detail_scroll: int = 0
    _detail_identity: object = None
    hover: str | None = None

    def controls(self):
        primary = buttons((('equip', 'Equip'), ('unequip', 'Unequip'), ('compare', 'Compare'), ('stats', 'Stats')), y=236, height=15)
        if self.organization.searching:
            return primary
        return (*primary,
                *buttons((('drop', 'Drop'), ('protect', 'Protect'),
                          ('compare_ring_1', 'Compare R1') if self.comparison_page else ('ring_1', 'Ring 1'),
                          ('compare_ring_2', 'Compare R2') if self.comparison_page else ('ring_2', 'Ring 2')), y=253, height=15))

    def rows(self, state):
        if self.character_id is None:
            self.character_id = state.character_id
        if self.character_id != state.character_id:
            self.character_id = state.character_id
            self.selected_id = self.selected_slot = None
            self.scroll = 0
            self.organization = Organization()
            self.focus, self.detail_scroll = 'inventory', 0
        rows = self.organization.rows(state.inventory)
        self.scroll = max(0, min(self.scroll, max(0, len(rows)-VISIBLE_ROWS)))
        return rows

    def selected(self, state: Snapshot) -> ItemView | None:
        self.rows(state)
        if self.selected_slot is not None:
            return next(view.item for view in state.equipment if view.slot == self.selected_slot)
        item = next((i for i in self.rows(state) if i.id == self.selected_id), None)
        if item is None:
            self.selected_id = None
        return item

    def navigate(self, state: Snapshot, change: int) -> None:
        if self.focus == 'equipment':
            slots = tuple(view.slot for view in state.equipment)
            if slots:
                index = slots.index(self.selected_slot) if self.selected_slot in slots else (-1 if change > 0 else 0)
                self.selected_slot = slots[max(0, min(len(slots)-1, index+change))]
            return
        if not self.rows(state):
            return
        current = self.selected(state)
        index = next((i for i, item in enumerate(self.rows(state)) if current and item.id == current.id), -1 if change > 0 else 0)
        index = max(0, min(len(self.rows(state)) - 1, index + change))
        self.selected_slot = None
        self.selected_id = self.rows(state)[index].id
        self.scroll = max(0, min(self.scroll, index))
        if index >= self.scroll + VISIBLE_ROWS:
            self.scroll = index - VISIBLE_ROWS + 1

    def click(self, state: Snapshot, x: float, y: float) -> None:
        index = int((y - LIST_Y) // ROW_HEIGHT)
        if y < LIST_Y or not 0 <= index < VISIBLE_ROWS:
            return
        if 10 <= x < 242 and self.scroll + index < len(self.rows(state)):
            self.focus = 'inventory'
            self.selected_id = self.rows(state)[self.scroll + index].id
            self.selected_slot = None
        elif 250 <= x < 470 and index < len(state.equipment):
            self.focus = 'equipment'
            self.selected_slot = state.equipment[index].slot

    def action(self, state: Snapshot, name: str) -> ItemCommand | None:
        item = self.selected(state)
        if name == 'unequip' and self.selected_slot is not None:
            return unequip_selected(self.selected_slot)
        if item and self.selected_slot is None:
            if name == 'drop':
                return drop_selected(item)
            if name in ('equip', 'ring_1', 'ring_2'):
                slot = {'ring_1': EquipmentSlot.RING_1, 'ring_2': EquipmentSlot.RING_2}.get(name)
                return equip_selected(item, slot)
        return None

    def handle(self, event, state, submit, transform=None):
        """Modal inventory owns input; gameplay cannot leak through its rows."""
        if not self.open:
            return False
        self.rows(state)
        if reject_action_repeat(event):
            return True
        if self.organization.handle(event, transform):
            if self.selected_id not in {item.id for item in self.rows(state)}:
                self.selected_id = None
            return True
        if KEYMAP.matches(event, 'back'):
            if self.stats_page or self.comparison_page:
                self.stats_page = self.comparison_page = False
            else:
                self.open = False
        elif tab_step(event):
            self.stats_page = not self.stats_page
            self.detail_scroll = 0
            self.focus = 'details' if self.stats_page else 'inventory'
        elif focus_step(event):
            self.focus = cycle_focus(self.focus, ('inventory', 'equipment', 'details', 'actions'), focus_step(event))
            if self.focus == 'equipment' and self.selected_slot is None and state.equipment:
                self.selected_slot = state.equipment[0].slot
            elif self.focus == 'inventory':
                self.selected_slot = None
                if self.selected_id is None and self.rows(state):
                    self.selected_id = self.rows(state)[0].id
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_l:
                item = self.selected(state)
                if item:
                    from scriptfall.game.commands import SetItemProtected
                    submit(SetItemProtected(item.id, not bool(getattr(event, "mod", 0) & pygame.KMOD_SHIFT), state.character_id))
                return True
            action = KEYMAP.action(event, 'inventory')
            if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                self.detail_scroll = max(0, self.detail_scroll + (-5 if event.key == pygame.K_PAGEUP else 5))
                return True
            if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                if self.focus == 'actions':
                    self.action_index = (self.action_index + (-1 if event.key == pygame.K_LEFT else 1)) % len(self.controls())
                else:
                    self.focus = 'inventory' if event.key == pygame.K_LEFT else 'equipment'
                    if self.focus == 'equipment' and self.selected_slot is None:
                        self.selected_slot = state.equipment[0].slot
                    elif self.focus == 'inventory':
                        self.selected_slot = None
                return True
            if action in ('previous', 'next'):
                if self.focus == 'details':
                    self.detail_scroll = max(0, self.detail_scroll + (-1 if action == 'previous' else 1))
                elif self.focus == 'actions':
                    self.action_index = (self.action_index + (-4 if action == 'previous' else 4)) % len(self.controls())
                else:
                    self.navigate(state, -1 if action == 'previous' else 1)
            else:
                if event.key == pygame.K_RETURN:
                    controls = self.controls()
                    action = controls[self.action_index % len(controls)].action if self.focus == 'actions' else 'unequip' if self.selected_slot is not None else 'equip'
                self.activate(action, state, submit)
        elif event.type == pygame.MOUSEWHEEL:
            point = pointer(event, transform)
            if self.stats_page and point is not None and pygame.Rect(10, 30, 460, 202).collidepoint(point):
                self.detail_scroll = max(0, self.detail_scroll-event.y)
            elif point is None or pygame.Rect(10, 34, 232, 108).collidepoint(point):
                self.scroll = max(0, min(self.scroll - event.y, max(0, len(self.rows(state))-VISIBLE_ROWS)))
            elif pygame.Rect(10, 149, 460, 85).collidepoint(point):
                self.detail_scroll = max(0, self.detail_scroll-event.y)
        elif event.type == pygame.MOUSEMOTION:
            control = hit(self.controls(), pointer(event, transform))
            self.hover = control.action if control else None
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            point = pointer(event, transform)
            if point:
                control = hit(self.controls(), point)
                if control:
                    self.focus = 'actions'
                    self.action_index = self.controls().index(control)
                    self.activate(control.action, state, submit)
                elif pygame.Rect(10, 149, 460, 85).collidepoint(point):
                    self.focus = 'details'
                elif not self.stats_page:
                    self.click(state, *point)
        return True

    def activate(self, action, state, submit):
        if action == 'compare':
            self.comparison_page = not self.comparison_page
            self.detail_scroll = 0
        elif action == 'stats':
            self.stats_page = not self.stats_page
            self.detail_scroll = 0
            self.focus = 'details' if self.stats_page else 'inventory'
        elif action in ('compare_ring_1', 'compare_ring_2'):
            self.comparison_slot = EquipmentSlot.RING_1 if action == 'compare_ring_1' else EquipmentSlot.RING_2
        elif action == 'protect':
            item = self.selected(state)
            if item:
                from scriptfall.game.commands import SetItemProtected
                submit(SetItemProtected(item.id, not item.protected, state.character_id))
        else:
            command = self.action(state, action)
            if command:
                submit(command)

    def detail_lines(self, state, item=None):
        item = self.selected(state) if item is None else item
        if item is None:
            return [f'{self.selected_slot}: empty' if self.selected_slot else 'Select an item to inspect.',
                    'Tab: inventory / equipment / details / actions; Enter: equip or unequip.']
        lines = [f'{item.name} | {item.rarity} | Item level {item.item_level}',
                 item.base_name, f'{item.slot} | Base +{item.enhancement_level}',
                 'Protected from sale/salvage' if item.protected else 'Not protected from sale/salvage']
        if self.comparison_page:
            try:
                slot, current, deltas = comparison_data(state, item, self.comparison_slot)
                lines += [f'CURRENT {slot}: {current.name if current else "empty"}']
                lines += [f'{name.replace("_", " ")}: {delta:+.3g}' for name, delta in deltas.items()]
                lines += ['Factual stat differences; powers are not scored or forecast.']
            except ItemError as error:
                lines.append(str(error))
        else:
            lines += ['BASE STATS', *[modifier_label(m) for m in item.base_stats], 'AFFIXES']
            for index, affix in enumerate(item.affixes):
                modifier = StatModifier(affix.stat, percent=affix.value) if affix.percent else StatModifier(affix.stat, flat=affix.value)
                lines.append(f'{affix.name} T{affix.tier}: {modifier_label(modifier)}' + (' [rerolled]' if item.reroll_slot == index else ''))
            lines.append('TOTAL ITEM STATS')
            for stat, value in item.stats.items():
                modifier = StatModifier(stat.removesuffix('_percent'), percent=value) if stat.endswith('_percent') else StatModifier(stat, flat=value)
                lines.append(modifier_label(modifier))
            if item.legendary_power:
                power = item.legendary_power
                lines += [f'POWER: {power.name} / {power.class_id}' + (' [inactive]' if power.class_id != state.class_id else ''), power.description]
            lines += list(set_tooltip_lines(state, item))
        lines.append('Item ID: '+item.id)
        return lines

    def draw(self, surface: pygame.Surface, state: Snapshot, font: pygame.font.Font) -> None:
        surface.fill((18, 18, 28))
        if self.stats_page:
            surface.blit(font.render('STATS / Esc items / Tab focus', False, (237, 218, 176)), (12, 10))
            messages = [f'{state.class_name} / {state.resource_name} / Level {state.progression.level}']
            for group, names in STAT_GROUPS:
                messages.append(group.upper())
                messages.extend(f'{name.replace("_", " ")}: {stat_value(state.stats, name)}' for name in names)
            seen = set()
            for view in state.equipment:
                if view.item and view.item.legendary_power:
                    power = view.item.legendary_power
                    messages += [f'{view.slot}: {power.name}' + (' [class inactive]' if power.class_id != state.class_id else ' [duplicate]' if power.id in seen else ''), power.description]
                    seen.add(power.id)
            self.detail_scroll = draw_text_view(surface, font, pygame.Rect(10, 30, 460, 202), messages, self.detail_scroll)
        else:
            rows = self.rows(state)
            item = self.selected(state)
            surface.blit(font.render(f'INVENTORY {len(state.inventory)}/{state.inventory_capacity} ({len(rows)} shown)', False, (237, 218, 176)), (12, 10))
            surface.blit(font.render('EQUIPMENT / Tab focus', False, (237, 218, 176)), (252, 10))
            for row, entry in enumerate(rows[self.scroll:self.scroll+VISIBLE_ROWS]):
                rect = pygame.Rect(10, LIST_Y+row*ROW_HEIGHT, 232, ROW_HEIGHT)
                selected = entry.id == self.selected_id and self.selected_slot is None
                if selected:
                    pygame.draw.rect(surface, (48, 44, 58), rect)
                old = surface.get_clip()
                surface.set_clip(old.clip(rect))
                label = ('> ' if selected else '') + ('LOCK ' if entry.protected else '') + f'{entry.rarity} L{entry.item_level} {entry.name}'
                surface.blit(font.render(elide(label, font, rect.width-10), False, RARITY_COLORS[entry.rarity]), (12, rect.y))
                surface.set_clip(old)
            if not rows:
                surface.blit(font.render(KEYMAP.hint('No items match. {clear} clears filters.', 'organization'), False, (180, 178, 174)), (12, 48))
            for row, view in enumerate(state.equipment):
                rect = pygame.Rect(250, LIST_Y+row*ROW_HEIGHT, 220, ROW_HEIGHT)
                selected = view.slot == self.selected_slot
                if selected:
                    pygame.draw.rect(surface, (48, 44, 58), rect)
                old = surface.get_clip()
                surface.set_clip(old.clip(rect))
                label = ('> ' if selected else '') + f'{view.slot}: {view.item.name if view.item else "empty"}'
                surface.blit(font.render(elide(label, font, rect.width-10), False, RARITY_COLORS[view.item.rarity] if view.item else (150, 150, 158)), (252, rect.y))
                surface.set_clip(old)
            identity = (item.id if item else self.selected_slot, self.comparison_page)
            if identity != self._detail_identity:
                self._detail_identity, self.detail_scroll = identity, 0
            self.detail_scroll = draw_text_view(surface, font, pygame.Rect(10, 149, 460, 85), self.detail_lines(state), self.detail_scroll)
            regions = {'inventory': pygame.Rect(9, 33, 234, 110), 'equipment': pygame.Rect(249, 33, 222, 110), 'details': pygame.Rect(9, 148, 462, 87)}
            if self.focus in regions:
                pygame.draw.rect(surface, (230, 207, 149), regions[self.focus], 1)
            self.organization.draw(surface, font)
        controls = self.controls()
        paint_controls(surface, font, controls, selected=controls[self.action_index % len(controls)].action if self.focus == 'actions' else None, hover=self.hover)
        if self.organization.searching:
            self.organization.draw(surface, font)
