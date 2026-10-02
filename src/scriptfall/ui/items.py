"""Rarity loot labels, inventory/equipment inspection and objective comparisons."""
from dataclasses import dataclass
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
                     offset: tuple[int, int] = (0, 0), *, assets=None, visible=True) -> None:
    for item in state.ground_items:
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
        for item, label, pos, marker in loot_labels(state.ground_items, font, offset):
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
    contribution = 'Equipped piece' if contributes else 'Equipped piece: not counted' if worn else 'Carried piece: not counted'
    title = f'{definition.name}: {count}/4 | {contribution}'
    if state.class_id != definition.class_id:
        title += ' | Requires ' + definition.class_id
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
class ItemPanel:
    open: bool = False
    selected_id: str | None = None
    selected_slot: EquipmentSlot | None = None
    scroll: int = 0
    stats_page: bool = False
    comparison_page: bool = False
    comparison_slot: EquipmentSlot | None = None

    def selected(self, state: Snapshot) -> ItemView | None:
        if self.selected_slot is not None:
            return next(view.item for view in state.equipment if view.slot == self.selected_slot)
        item = next((i for i in state.inventory if i.id == self.selected_id), None)
        if item is None and state.inventory:
            item = state.inventory[min(self.scroll, len(state.inventory) - 1)]
            self.selected_id = item.id
        return item

    def navigate(self, state: Snapshot, change: int) -> None:
        if not state.inventory:
            return
        current = self.selected(state)
        index = next((i for i, item in enumerate(state.inventory) if current and item.id == current.id), 0)
        index = max(0, min(len(state.inventory) - 1, index + change))
        self.selected_slot = None
        self.selected_id = state.inventory[index].id
        self.scroll = max(0, min(self.scroll, index))
        if index >= self.scroll + VISIBLE_ROWS:
            self.scroll = index - VISIBLE_ROWS + 1

    def click(self, state: Snapshot, x: float, y: float) -> None:
        index = int((y - LIST_Y) // ROW_HEIGHT)
        if y < LIST_Y or not 0 <= index < VISIBLE_ROWS:
            return
        if 10 <= x < 242 and self.scroll + index < len(state.inventory):
            self.selected_id = state.inventory[self.scroll + index].id
            self.selected_slot = None
        elif 250 <= x < 470:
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
        if KEYMAP.matches(event, 'back'):
            self.open = False
        elif event.type == pygame.KEYDOWN:
            action = KEYMAP.action(event, 'inventory')
            if action in ('previous', 'next'):
                self.navigate(state, -1 if action == 'previous' else 1)
            elif action == 'compare':
                self.comparison_page = not self.comparison_page
            elif action == 'stats':
                self.stats_page = not self.stats_page
            elif action in ('compare_ring_1', 'compare_ring_2'):
                self.comparison_slot = EquipmentSlot.RING_1 if action == 'compare_ring_1' else EquipmentSlot.RING_2
            elif action in ('equip', 'unequip', 'drop', 'ring_1', 'ring_2'):
                command = self.action(state, action)
                if command:
                    submit(command)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            point = transform.point(event.pos) if transform else event.pos
            if point:
                self.click(state, *point)
        return True

    def draw(self, surface: pygame.Surface, state: Snapshot, font: pygame.font.Font) -> None:
        surface.fill((18, 18, 28))
        from scriptfall.ui.fonts import ui_font
        detail_font = ui_font(10)

        def text(message: str, x: int, y: int, color: tuple[int, int, int] = (210, 207, 194)) -> None:
            selected_font = detail_font if y >= 179 else font
            surface.blit(selected_font.render(message, False, color), (x, y))

        if self.stats_page:
            text('FINAL CHARACTER STATS / EQUIPPED POWERS', 12, 10)
            text(f'{state.class_name} / {state.resource_name} | Lv {state.progression.level}', 12, 22)
            for column, (group, names) in enumerate(STAT_GROUPS):
                x = 12 + (column % 2) * 232
                y = 38 if column < 2 else 150
                text(group.upper(), x, y, (233, 203, 139))
                for row, name in enumerate(names):
                    formatted = stat_value(state.stats, name)
                    text(f'{name.replace("_", " ")}: {formatted}', x, y + 12 + row * 11)
            powers = [view for view in state.equipment if view.item and view.item.legendary_power]
            for index, view in enumerate(powers):
                text(f'{view.slot}: {view.item.legendary_power.name}',
                     12 + (index // 5) * 232, 197 + (index % 5) * 10, RARITY_COLORS[Rarity.LEGENDARY])
            text('Damage: bonuses; crit damage: multiplier. Resists: ratings.', 12, 246)
            text(KEYMAP.hint('{stats} item inspection | {inventory} close | {back} back', 'inventory'), 12, 258)
            return

        item = self.selected(state)
        self.scroll = max(0, min(self.scroll, max(0, len(state.inventory) - VISIBLE_ROWS)))
        text(f'INVENTORY {len(state.inventory)}/{state.inventory_capacity}', 12, 10)
        text('EQUIPMENT (click slot)', 252, 10)
        text(KEYMAP.hint('{previous}/{next} select | {equip} equip | {unequip} off | {compare} compare', 'inventory'), 12, 22)
        for row, entry in enumerate(state.inventory[self.scroll:self.scroll + VISIBLE_ROWS]):
            y = LIST_Y + row * ROW_HEIGHT
            if entry.id == self.selected_id and self.selected_slot is None:
                pygame.draw.rect(surface, (48, 44, 58), (10, y, 230, ROW_HEIGHT))
            old_clip = surface.get_clip()
            surface.set_clip((12, y, 226, ROW_HEIGHT))
            text(f'{entry.rarity} L{entry.item_level} {entry.name}', 12, y, RARITY_COLORS[entry.rarity])
            surface.set_clip(old_clip)
        for row, view in enumerate(state.equipment):
            y = LIST_Y + row * ROW_HEIGHT
            if view.slot == self.selected_slot:
                pygame.draw.rect(surface, (48, 44, 58), (250, y, 220, ROW_HEIGHT))
            label = f'{view.slot}: {view.item.name if view.item else "empty"}'
            text(label[:38], 252, y, RARITY_COLORS[view.item.rarity] if view.item else (125, 125, 130))
        pygame.draw.line(surface, (75, 70, 80), (10, 147), (470, 147))
        if item and self.comparison_page:
            text(f'CANDIDATE: {item.name}'[:85], 12, 153, RARITY_COLORS[item.rarity])
            try:
                slot, current, deltas = comparison_data(state, item, self.comparison_slot)
                text(f'CURRENT {slot}: {current.name if current else "empty"}'[:85], 12, 165)
                for index, (name, delta) in enumerate(deltas.items()):
                    color = (152, 213, 158) if delta > 0 else (239, 152, 137)
                    text(f'{name.replace("_", " ")}: {delta:+.3g}',
                         12 + (index // 6) * 155, 181 + (index % 6) * 11, color)
                if not deltas: text('No ordinary stat changes.', 12, 181)
            except ItemError as error:
                text(str(error) + KEYMAP.hint(' | {compare_ring_1}/{compare_ring_2} choose ring slot', 'inventory'), 12, 180)
            text('Factual final-stat deltas; powers are not scored or forecast.', 12, 247)
            text(KEYMAP.hint('{compare} details | {compare_ring_1}/{compare_ring_2} rings | {equip} equip | {inventory} close', 'inventory'), 12, 258)
            return
        if item:
            text(f'{item.name} | {item.rarity} | Item level {item.item_level}'[:90], 12, 152, RARITY_COLORS[item.rarity])
            text(item.base_name[:25], 12, 166, (155, 160, 176))
            for index, modifier in enumerate(item.base_stats):
                text(modifier_label(modifier), 12, 179 + index * 10)
            text('AFFIXES', 158, 167)
            for index, affix in enumerate(item.affixes):
                ratio = affix.percent or affix.stat in ('critical_chance', 'critical_damage', 'physical_damage', 'fire_damage', 'cold_damage', 'lightning_damage', 'poison_damage', 'cooldown_reduction')
                value = f'{affix.value * 100:+.1f}%' if ratio else f'{affix.value:+g}'
                text((f'{affix.name} T{affix.tier} {value}'[:25] + (' [R]' if item.reroll_slot == index else '')), 158, 179 + index * 10)
            text('TOTAL ITEM STATS', 316, 167)
            for index, (stat, value) in enumerate(item.stats.items()):
                modifier = (StatModifier(stat.removesuffix('_percent'), percent=value)
                            if stat.endswith('_percent') else StatModifier(stat, flat=value))
                text(modifier_label(modifier), 316, 179 + index * 9)
        else:
            text('Select an item to inspect base stats, affixes and modifiers.', 12, 155)
        if item and item.legendary_power:
            text('POWER: ' + item.legendary_power.name, 12, 224, RARITY_COLORS[Rarity.LEGENDARY])
            for index, line in enumerate(wrap(item.legendary_power.description, 98)):
                text(line, 12, 237 + index * 10)
        if item and item.set_id:
            for index, line in enumerate(set_tooltip_lines(state, item)):
                text(line, 12, 224 + index * 10, (140, 215, 168))
        else:
            text(KEYMAP.hint('{equip} equip | {drop} drop | {unequip} off | {stats} stats | {compare} compare | {back} back', 'inventory'), 12, 258)
