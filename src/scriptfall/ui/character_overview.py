"""One 1280×720 character sheet: equipment, final stats and four skill slots.

The workspace owns its header (y < 80), pause policy and page switching. This
view never opens another window or advances the simulation. Management writes
use ordinary domain commands; page requests are consumed by ``take_request``.
"""
from dataclasses import dataclass, field

import pygame

from scriptfall.game.commands import EquipItem, SetItemProtected, UnequipItem
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.ui.builds import skill_detail_lines
from scriptfall.ui.fonts import ui_font
from scriptfall.ui.hud import slot_status
from scriptfall.ui.items import ItemPanel, STAT_GROUPS, modifier_label, stat_value
from scriptfall.ui.navigation import (Control, cycle_focus, elide, focus_step, hit,
                                     paint_controls, pointer, wrapped_lines)


LOGICAL_SIZE = (1280, 720)
CONTENT = pygame.Rect(16, 88, 1248, 592)
EQUIPMENT = pygame.Rect(16, 88, 392, 352)
ATTRIBUTES = pygame.Rect(424, 88, 432, 352)
SKILLS = pygame.Rect(872, 88, 392, 352)
INVENTORY = pygame.Rect(28, 374, 368, 52)
DETAILS = pygame.Rect(16, 450, 1248, 178)
DETAIL_BODY = pygame.Rect(32, 483, 1216, 140)
FOOTER_Y = 640
FOCUS_ORDER = ('equipment', 'inventory', 'stats', 'skills', 'details', 'actions')

BACKGROUND = (15, 19, 29)
PANEL = (24, 30, 43)
TEXT = (231, 231, 222)
MUTED = (162, 179, 196)
ACCENT = (242, 211, 145)
SELECTED = (51, 60, 75)

STAT_LABELS = {
    'strength': 'Strength', 'dexterity': 'Dexterity', 'intelligence': 'Intelligence',
    'max_health': 'Max health', 'max_resource': 'Max resource',
    'attack_power': 'Attack power', 'attack_speed': 'Attack speed',
    'critical_chance': 'Crit chance', 'critical_damage': 'Crit damage',
    'physical_damage': 'Physical bonus', 'fire_damage': 'Fire bonus',
    'cold_damage': 'Cold bonus', 'lightning_damage': 'Lightning bonus',
    'poison_damage': 'Poison bonus', 'armor': 'Armor',
    'fire_resistance': 'Fire resist', 'cold_resistance': 'Cold resist',
    'movement_speed': 'Move speed', 'cooldown_reduction': 'Cooldown red.',
    'resource_regeneration': 'Resource regen',
}
STAT_NOTES = {
    'critical_chance': 'Chance of a critical hit. Shown as a percentage.',
    'critical_damage': 'Critical damage multiplier, shown as a percentage of ordinary damage.',
    'attack_speed': 'Final attack speed multiplier after equipped and temporary effects.',
    'movement_speed': 'Final movement speed; diagonal walking remains normalized.',
    'cooldown_reduction': 'Final cooldown reduction after caps. Skill details show effective cooldowns.',
    'resource_regeneration': 'Final resource regeneration rate. Class mechanics can supply additional resource.',
    'fire_resistance': 'Fire resistance rating; this is not a percentage.',
    'cold_resistance': 'Cold resistance rating; this is not a percentage.',
}


@dataclass
class CharacterOverview:
    """Active workspace page; ``handle`` returns whether it owns an event.

    ``requested_page`` is ``inventory``, ``skills`` or ``attributes`` after an
    explicit management action. Escape and workspace brackets are left to the
    workspace. The host supplies its ordinary logical display transform.
    """
    focus: str = 'equipment'
    selection: str = 'equipment'
    selected_slot: EquipmentSlot | None = None
    selected_item_id: str | None = None
    selected_skill_slot: int = 0
    selected_stat: str = 'strength'
    inventory_scroll: int = 0
    detail_scroll: int = 0
    action_index: int = 0
    requested_page: str | None = None
    message: str = ''
    character_id: str | None = None
    hover_action: str | None = None
    _detail_key: object = field(default=None, init=False, repr=False)
    _font: object = field(default=None, init=False, repr=False, compare=False)
    _heading_font: object = field(default=None, init=False, repr=False, compare=False)

    def take_request(self):
        page, self.requested_page = self.requested_page, None
        return page

    def _sync(self, state):
        if self.character_id is None:
            self.character_id = state.character_id
            if self.selected_slot is None and state.equipment:
                self.selected_slot = state.equipment[0].slot
            if self.selected_item_id is None and state.inventory:
                self.selected_item_id = state.inventory[0].id
        elif self.character_id != state.character_id:
            self.character_id = state.character_id
            self.focus = self.selection = 'equipment'
            self.selected_slot = state.equipment[0].slot if state.equipment else None
            self.selected_item_id = state.inventory[0].id if state.inventory else None
            self.selected_skill_slot = self.inventory_scroll = self.detail_scroll = self.action_index = 0
            self.selected_stat = 'strength'
            self.requested_page = None
            self.message = ''
            self._detail_key = None
        slots = tuple(view.slot for view in state.equipment)
        if self.selected_slot not in slots:
            self.selected_slot = None
        if self.selected_item_id is not None and not any(item.id == self.selected_item_id for item in state.inventory):
            self.selected_item_id = None
            if self.selection == 'inventory':
                self.message = 'Selected item left the inventory. Select a row before acting.'
        self.inventory_scroll = max(0, min(self.inventory_scroll, max(0, len(state.inventory)-2)))
        self.selected_skill_slot = max(0, min(3, self.selected_skill_slot))
        key = (self.selection, self.selected_slot if self.selection == 'equipment' else
               self.selected_item_id if self.selection == 'inventory' else
               (self.selected_skill_slot, state.skill_slots[self.selected_skill_slot]) if self.selection == 'skills' else self.selected_stat)
        if key != self._detail_key:
            self.detail_scroll = 0
            self._detail_key = key

    def selected_item(self, state):
        if self.selection == 'inventory':
            return next((item for item in state.inventory if item.id == self.selected_item_id), None)
        if self.selection == 'equipment':
            return next((view.item for view in state.equipment if view.slot == self.selected_slot), None)
        return None

    def selected_skill(self, state):
        id = state.skill_slots[self.selected_skill_slot]
        return next((skill for skill in state.skill_catalog if skill.id == id), None)

    def equipment_rows(self, state):
        return tuple(Control('equipment:'+str(view.slot), view.slot.replace('_', ' ').title(),
                             pygame.Rect(28, 132+i*23, 368, 23))
                     for i, view in enumerate(state.equipment))

    def inventory_rows(self, state):
        return tuple(Control('inventory:'+item.id, item.name,
                             pygame.Rect(INVENTORY.x, INVENTORY.y+i*25, INVENTORY.width, 25))
                     for i, item in enumerate(state.inventory[self.inventory_scroll:self.inventory_scroll+2]))

    @staticmethod
    def stat_rows():
        """All four groups fit at once. These rectangles also route pointer input."""
        rows, headings = [], []
        groups = dict(STAT_GROUPS)
        for x, names in ((436, ('Core', 'Defense', 'Utility')), (646, ('Offense',))):
            y = 132
            for group in names:
                headings.append((group, (x, y)))
                y += 20
                for name in groups[group]:
                    rows.append(Control('stats:'+name, STAT_LABELS[name], pygame.Rect(x, y, 198, 20)))
                    y += 20
        return tuple(rows), tuple(headings)

    @staticmethod
    def skill_rows():
        return tuple(Control('skills:'+str(index), 'Slot '+str(index+1), pygame.Rect(884, 132+index*56, 368, 52))
                     for index in range(4))

    def controls(self, state):
        item = self.selected_item(state)
        if self.selection == 'equipment':
            label = 'Enter Unequip'
            reason = 'Select occupied equipment first.' if item is None else 'Inventory is full. Make room before unequipping.' if len(state.inventory) >= state.inventory_capacity else ''
        elif self.selection == 'inventory':
            label, reason = 'Enter Equip', '' if item else 'Select an inventory item first.'
        else:
            label, reason = ('Enter Manage skill', '') if self.selection == 'skills' else ('Enter Attributes', '')
        actions = (('primary', label, not reason, reason),
                   ('protect', 'Unprotect item' if item and item.protected else 'Protect item', item is not None, 'Select an item first.'),
                   ('inventory', 'Manage inventory', True, ''), ('skills', 'Manage skills', True, ''))
        return tuple(Control(action, label, pygame.Rect(16+i*314, FOOTER_Y, 306, 36), enabled, reason)
                     for i, (action, label, enabled, reason) in enumerate(actions))

    def _select(self, action, state):
        region, id = action.split(':', 1)
        self.focus = self.selection = region
        self.message = ''
        if region == 'equipment': self.selected_slot = EquipmentSlot(id)
        elif region == 'inventory': self.selected_item_id = id
        elif region == 'skills': self.selected_skill_slot = int(id)
        elif region == 'stats': self.selected_stat = id
        self._sync(state)

    def _activate(self, action, state, submit):
        control = next((c for c in self.controls(state) if c.action == action), None)
        if control is None:
            return
        if not control.enabled:
            self.message = control.reason
            return
        item = self.selected_item(state)
        if action in ('inventory', 'skills'):
            self.requested_page = action
        elif action == 'protect':
            submit(SetItemProtected(item.id, not item.protected, state.character_id))
            self.message = 'Protection change submitted for '+item.name+'.'
        elif self.selection == 'equipment':
            submit(UnequipItem(self.selected_slot))
            self.message = 'Unequip submitted for '+item.name+'.'
        elif self.selection == 'inventory':
            submit(EquipItem(item.id))
            self.message = 'Equip submitted for '+item.name+'.'
        else:
            self.requested_page = 'skills' if self.selection == 'skills' else 'attributes'

    def _navigate(self, state, step):
        if self.focus == 'equipment':
            slots = [view.slot for view in state.equipment]
            if slots:
                index = slots.index(self.selected_slot) if self.selected_slot in slots else (-1 if step > 0 else len(slots))
                self.selected_slot = slots[max(0, min(len(slots)-1, index+step))]
        elif self.focus == 'inventory':
            ids = [item.id for item in state.inventory]
            if ids:
                index = ids.index(self.selected_item_id) if self.selected_item_id in ids else (-1 if step > 0 else len(ids))
                index = max(0, min(len(ids)-1, index+step))
                self.selected_item_id = ids[index]
                self.inventory_scroll = min(self.inventory_scroll, index)
                if index >= self.inventory_scroll+2: self.inventory_scroll = index-1
        elif self.focus == 'skills':
            self.selected_skill_slot = max(0, min(3, self.selected_skill_slot+step))
        elif self.focus == 'stats':
            ids = [control.action.split(':', 1)[1] for control in self.stat_rows()[0]]
            self.selected_stat = ids[max(0, min(len(ids)-1, ids.index(self.selected_stat)+step))]
        elif self.focus == 'details':
            self.detail_scroll = max(0, self.detail_scroll+step)
        else:
            self.action_index = (self.action_index+step) % len(self.controls(state))
        if self.focus in FOCUS_ORDER[:4]:
            self.selection = self.focus
            self.message = ''
        self._sync(state)

    def handle(self, event, state, submit, transform=None):
        self._sync(state)
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET):
                return False
            if getattr(event, 'repeat', False) and event.key not in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                return True
            step = focus_step(event)
            if step:
                self.focus = cycle_focus(self.focus, FOCUS_ORDER, step)
                if self.focus in FOCUS_ORDER[:4]: self.selection = self.focus
                self._sync(state)
            elif event.key in (pygame.K_UP, pygame.K_DOWN):
                self._navigate(state, -1 if event.key == pygame.K_UP else 1)
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT) and self.focus == 'actions':
                self._navigate(state, -1 if event.key == pygame.K_LEFT else 1)
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT) and self.focus == 'stats':
                rows = self.stat_rows()[0]
                current = next(c for c in rows if c.action == 'stats:'+self.selected_stat)
                candidates = [c for c in rows if (c.rect.x < current.rect.x if event.key == pygame.K_LEFT else c.rect.x > current.rect.x)]
                if candidates: self._select(min(candidates, key=lambda c: abs(c.rect.y-current.rect.y)).action, state)
            elif event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                self.detail_scroll = max(0, self.detail_scroll+(-5 if event.key == pygame.K_PAGEUP else 5))
            elif event.key == pygame.K_RETURN:
                self._activate(self.controls(state)[self.action_index].action if self.focus == 'actions' else 'primary', state, submit)
            return True
        point = pointer(event, transform)
        rows = (*self.equipment_rows(state), *self.inventory_rows(state), *self.stat_rows()[0], *self.skill_rows())
        if event.type == pygame.MOUSEMOTION:
            control = hit((*rows, *self.controls(state)), point)
            self.hover_action = control.action if control else None
            return point is not None and CONTENT.collidepoint(point)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            control = hit(self.controls(state), point)
            if control:
                self.focus = 'actions'
                self.action_index = self.controls(state).index(control)
                self._activate(control.action, state, submit)
            else:
                control = hit(rows, point)
                if control: self._select(control.action, state)
                elif point is not None and DETAILS.collidepoint(point): self.focus = 'details'
            return point is not None and CONTENT.collidepoint(point)
        if event.type == pygame.MOUSEWHEEL:
            if point is not None and DETAILS.collidepoint(point):
                self.detail_scroll = max(0, self.detail_scroll-event.y)
            elif point is not None and INVENTORY.collidepoint(point):
                self.inventory_scroll = max(0, min(max(0, len(state.inventory)-2), self.inventory_scroll-event.y))
            return point is not None and CONTENT.collidepoint(point)
        return True

    def detail_messages(self, state, font=None):
        """Complete factual content, shared by drawing and content-access tests."""
        self._sync(state)
        messages = [self.message] if self.message else []
        primary = self.controls(state)[0]
        if not primary.enabled and primary.reason not in messages:
            messages.append(primary.reason)
        if self.selection in ('inventory', 'equipment'):
            item = self.selected_item(state)
            if item is None:
                return messages+[f'{self.selected_slot}: empty' if self.selection == 'equipment' else 'No inventory item selected.',
                                 'Select an owned item to inspect its complete base stats, affixes, powers and Set effects.',
                                 'Manage inventory opens the inventory page in this same workspace.']
            panel = ItemPanel(open=True, selected_id=item.id if self.selection == 'inventory' else None,
                              selected_slot=self.selected_slot if self.selection == 'equipment' else None)
            facts = panel.detail_lines(state)
            # Put actual equipment effects on the first detail screen. Preserve
            # every affix, total, power, Set threshold and full ID below them.
            affixes = facts.index('AFFIXES')+1
            return messages+[facts[0], f'{item.base_name} / {item.slot} / Base +{item.enhancement_level} / '+
                             ('Protected from sale/salvage' if item.protected else 'Not protected from sale/salvage'),
                             'BASE: '+'; '.join(modifier_label(modifier) for modifier in item.base_stats),
                             *facts[affixes:]]
        if self.selection == 'skills':
            skill = self.selected_skill(state)
            if skill is None:
                return messages+[f'Skill slot {self.selected_skill_slot+1}: empty.',
                                 slot_status(None, state),
                                 'Manage skills opens learning, ranks and the four active/passive slots in this workspace.']
            font = font or self._body_font()
            return messages+[f'Slot {self.selected_skill_slot+1} / {skill.category} / rank {skill.rank}',
                             slot_status(skill, state),
                             *skill_detail_lines(skill, font, DETAIL_BODY.width-8)]
        name = self.selected_stat
        note = STAT_NOTES.get(name, 'Final damage bonus, shown as a percentage.' if name.endswith('_damage') else
                              'Final character value after equipped items, skills, growth and active effects.')
        return messages+[STAT_LABELS[name]+' / '+name.replace('_', ' '),
                         'Current final value: '+stat_value(state.stats, name), note,
                         'All values in the attribute columns are final values, not predictions. Enter opens Attributes in the same workspace.']

    def _body_font(self):
        if self._font is None: self._font = ui_font(18)
        return self._font

    def _row_background(self, surface, control, selected):
        if selected:
            pygame.draw.rect(surface, SELECTED, control.rect)
            pygame.draw.rect(surface, ACCENT, (control.rect.x, control.rect.y, 3, control.rect.height))
        elif self.hover_action == control.action:
            pygame.draw.rect(surface, (37, 45, 61), control.rect)
        if self.hover_action == control.action:
            pygame.draw.rect(surface, (140, 158, 181), control.rect, 1)

    def draw(self, surface, state, font=None):
        self._sync(state)
        font = font or self._body_font()
        if self._heading_font is None: self._heading_font = ui_font(24)
        heading = self._heading_font
        pygame.draw.rect(surface, BACKGROUND, CONTENT)
        for rect, title in ((EQUIPMENT, 'Equipment'), (ATTRIBUTES, 'Character attributes'), (SKILLS, 'Four skill slots'), (DETAILS, 'Selected details')):
            pygame.draw.rect(surface, PANEL, rect, border_radius=3)
            pygame.draw.rect(surface, (57, 69, 89), rect, 1, border_radius=3)
            surface.blit(heading.render(title, False, TEXT), (rect.x+12, rect.y+9))
        for view, control in zip(state.equipment, self.equipment_rows(state)):
            selected = self.selection == 'equipment' and view.slot == self.selected_slot
            self._row_background(surface, control, selected)
            surface.blit(font.render(control.label, False, MUTED), (control.rect.x+7, control.rect.y+2))
            label = view.item.name if view.item else 'Empty'
            surface.blit(font.render(elide(label, font, 256), False, TEXT if view.item else MUTED), (control.rect.x+106, control.rect.y+2))
        surface.blit(font.render(f'Inventory {len(state.inventory)}/{state.inventory_capacity}  /  scroll to inspect', False, MUTED), (28, 347))
        for control in self.inventory_rows(state):
            selected = self.selection == 'inventory' and control.action == 'inventory:'+str(self.selected_item_id)
            self._row_background(surface, control, selected)
            surface.blit(font.render(elide(control.label, font, control.rect.width-14), False, TEXT), (control.rect.x+7, control.rect.y+2))
        if not state.inventory:
            surface.blit(font.render('No carried equipment.', False, MUTED), (35, INVENTORY.y+4))
        rows, headings = self.stat_rows()
        for title, position in headings:
            surface.blit(font.render(title.upper(), False, ACCENT), position)
        for control in rows:
            name = control.action.split(':', 1)[1]
            self._row_background(surface, control, self.selection == 'stats' and name == self.selected_stat)
            value = stat_value(state.stats, name)
            width = font.size(value)[0]
            label = elide(control.label, font, control.rect.width-width-14)
            surface.blit(font.render(label, False, MUTED), (control.rect.x+5, control.rect.y))
            surface.blit(font.render(value, False, TEXT), (control.rect.right-width-3, control.rect.y))
        catalog = {skill.id: skill for skill in state.skill_catalog}
        for index, control in enumerate(self.skill_rows()):
            self._row_background(surface, control, self.selection == 'skills' and index == self.selected_skill_slot)
            skill = catalog.get(state.skill_slots[index])
            name = skill.name if skill else 'Empty'
            label = f'{index+1}. '+name
            surface.blit(font.render(elide(label, font, control.rect.width-14), False, TEXT), (control.rect.x+7, control.rect.y+3))
            status = slot_status(skill, state)
            if skill and skill.category != 'passive':
                status += f' / rank {skill.rank}'
            surface.blit(font.render(elide(status, font, control.rect.width-14), False, MUTED), (control.rect.x+7, control.rect.y+27))
        surface.blit(font.render(f'{state.skill_points} Skill Points  /  Enter: manage', False, MUTED), (884, 371))
        surface.blit(font.render('Select a row for complete details below.', False, MUTED), (884, 397))
        selected_region = {'equipment': EQUIPMENT, 'inventory': INVENTORY, 'stats': ATTRIBUTES, 'skills': SKILLS, 'details': DETAILS}.get(self.focus)
        if selected_region:
            pygame.draw.rect(surface, ACCENT, selected_region, 2, border_radius=2)
        hint = 'Focus: '+self.focus+'  /  Tab, Shift+Tab change area  /  arrows select'
        surface.blit(font.render(hint, False, MUTED), (DETAILS.x+235, DETAILS.y+12))
        lines = wrapped_lines(self.detail_messages(state, font), font, DETAIL_BODY.width-8)
        line_height = max(20, font.get_linesize())
        footer_height = line_height+4
        count = max(1, (DETAIL_BODY.height-footer_height)//line_height)
        self.detail_scroll = max(0, min(self.detail_scroll, max(0, len(lines)-count)))
        old = surface.get_clip()
        surface.set_clip(old.clip(DETAIL_BODY))
        for index, line in enumerate(lines[self.detail_scroll:self.detail_scroll+count]):
            surface.blit(font.render(line, False, TEXT), (DETAIL_BODY.x+4, DETAIL_BODY.y+index*line_height))
        footer = f'PgUp / PgDn or wheel here: {self.detail_scroll+1}–{min(len(lines), self.detail_scroll+count)} / {len(lines)} lines'
        surface.blit(font.render(footer, False, MUTED), (DETAIL_BODY.x+4, DETAIL_BODY.bottom-line_height))
        surface.set_clip(old)
        controls = self.controls(state)
        self.action_index %= len(controls)
        paint_controls(surface, font, controls, selected=controls[self.action_index].action if self.focus == 'actions' else None,
                       hover=self.hover_action)
