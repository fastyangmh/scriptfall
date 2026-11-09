"""Character workspace for arranging skill gems. The board owns all placement rules."""
from dataclasses import dataclass

import pygame

from scriptfall.game.commands import BindGem, LearnSkill, PlaceGem, RemoveGem, RerollGem, SelectGemShape, SetGemAutocast, UpgradeSkill
from scriptfall.game.gem_actions import preview_placement
from scriptfall.game.gems import BOARD_SIZE, BRIDGE_ID, REROLL_ASH, SUPPORTS, gem_name, gem_tags
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.navigation import (Control, cycle_focus, draw_text_view, elide, focus_step, hit,
                                     paint_controls, pointer, reject_action_repeat, wrapped_lines)

# All rectangles are in the Character workspace's 1280 x 720 logical coordinates.
LIBRARY = pygame.Rect(16, 88, 334, 482)
SOCKETS = pygame.Rect(362, 88, 466, 482)
INSPECTOR = pygame.Rect(840, 88, 424, 482)
DETAILS = pygame.Rect(850, 163, 404, 333)
CELL = 70
GRID = pygame.Rect(420, 156, BOARD_SIZE * CELL, BOARD_SIZE * CELL)
VISIBLE_ROWS = 11
REGIONS = ('library', 'board', 'details', 'actions')
PANEL = (24, 30, 43)
TEXT = (231, 232, 226)
MUTED = (170, 182, 201)
ACCENT = (238, 210, 146)
ERROR = (249, 164, 145)
COLORS = {'Active': (57, 104, 116), 'Passive': (86, 77, 113),
          'Support': (126, 88, 52), 'Prism': (78, 108, 83)}


def _label(surface, font, message, x, y, width, color=TEXT):
    surface.blit(font.render(elide(message, font, width), False, color), (x, y))


def _skill(state, gem_id):
    return next((skill for skill in state.skill_catalog if skill.id == gem_id), None)


def _kind(skill, gem_id):
    if skill is not None:
        return skill.category.title()
    return 'Prism' if gem_id == BRIDGE_ID else 'Support'


def _learned(state):
    return {skill.id for skill in state.skill_catalog if skill.learned}


def _entries(state):
    # Learned class gems and owned supports come first. Locked gems remain
    # discoverable and can be learned here as soon as their conditions are met.
    catalog = tuple(skill.id for skill in state.skill_catalog)
    owned = state.gem_board.available(_learned(state))
    return tuple(dict.fromkeys((*owned, *catalog)))


def _placement(board, gem_id):
    return next((gem for gem in board.placements if gem.gem_id == gem_id), None)


def _occupied(board):
    return {(gem.x + dx, gem.y + dy): gem.gem_id for gem in board.placements
            for dx, dy in board.shape(gem.gem_id, gem.rotation)}


def _cell_rect(x, y):
    return pygame.Rect(GRID.x + x * CELL, GRID.y + y * CELL, CELL, CELL)


def _row_rect(index):
    return pygame.Rect(LIBRARY.x + 10, 148 + index * 35, LIBRARY.width - 20, 33)


@dataclass
class GemBoardPanel:
    selected: str | None = None
    character: tuple | None = None
    focus: str = 'library'
    cursor: tuple[int, int] = (0, 0)
    rotation: int = 0
    placing: bool = False
    confirming: str | None = None
    mastery: bool = False
    first_row: int = 0
    detail_scroll: int = 0
    action_index: int = 0
    message: str = ''
    event_floor: int = 0

    def leave(self):
        self.placing = self.mastery = False
        self.confirming = None
        self.message = ''

    def _sync(self, state):
        identity = state.character_id, state.class_id
        if self.character != identity:
            self.leave()
            self.character, self.selected = identity, None
        entries = _entries(state)
        if self.selected not in entries:
            self.select(state, next(iter(state.gem_board.placed_skills), entries[0]))
        index = entries.index(self.selected)
        self.first_row = min(max(0, len(entries) - VISIBLE_ROWS),
                             max(0, min(index, max(self.first_row, index - VISIBLE_ROWS + 1))))
        return entries

    def select(self, state, gem_id):
        self.selected, self.detail_scroll = gem_id, 0
        self.placing, self.message = False, ''
        placed = _placement(state.gem_board, gem_id)
        self.rotation = placed.rotation if placed else 0
        if placed:
            self.cursor = placed.x, placed.y

    def controls(self, state):
        if self.confirming:
            return (Control('confirm', 'Reforge shape', pygame.Rect(842, 584, 197, 41)),
                    Control('cancel', 'Cancel', pygame.Rect(1049, 584, 197, 41)))
        board = state.gem_board
        actions = [('place', 'Place / move'), ('rotate', 'Rotate'), ('remove', 'Unsocket'),
                   ('learn', 'Learn / rank'), ('shape', 'Change shape'), ('reroll', 'Reforge shape'),
                   ('auto', 'Auto: ' + ('on' if board.auto_cast else 'off')), ('mastery', 'Mastery details')]
        controls = [Control(action, name, pygame.Rect(16 + i * 156, 584, 150, 41))
                    for i, (action, name) in enumerate(actions)]
        # Assignment keys belong to this panel; the inspector shows the
        # independently remappable key used to cast the assigned skill.
        controls.extend(Control('bind_' + str(i), KEYMAP.label(f'bind_{i+1}', 'gems') +
                                ('  Clear' if board.bindings[i] == self.selected else '  Bind'),
                                pygame.Rect(854 + i * 98, 526, 90, 30))
                        for i in range(4))
        return tuple(controls)

    def _try_place(self, state, submit):
        try:
            # Use the same overlap/ownership/shape validation used on commit.
            preview_placement(state.gem_board, self.selected, *self.cursor, self.rotation,
                            learned=_learned(state), level=state.progression.level)
        except ValueError as error:
            self.message = str(error)
            return
        submit(PlaceGem(self.selected, *self.cursor, self.rotation))
        self.placing, self.message = False, ''

    def _act(self, action, state, submit):
        self.event_floor = state.events[-1].id if state.events else 0
        self.message = ''
        board, gem_id = state.gem_board, self.selected
        if action == 'cancel':
            self.confirming = None
            return
        if action == 'mastery':
            self.placing, self.mastery = False, True
            return
        if not state.player.alive or (action != 'auto' and state.map_kind != 'town'):
            self.message = 'Return to town alive to change your gem board.'
            return
        if action == 'auto':
            submit(SetGemAutocast(not board.auto_cast))
        elif action == 'learn':
            skill = _skill(state, gem_id)
            if skill is None:
                self.message = 'Supports and prisms are found as loot.'
            else:
                submit(UpgradeSkill(gem_id) if skill.learned else LearnSkill(gem_id))
        elif action in ('place', 'rotate'):
            if gem_id not in board.available(_learned(state)):
                self.message = 'Find a copy or learn this skill before placing it.'
                return
            if action == 'rotate':
                self.rotation = (self.rotation + 1) % 4
            self.placing, self.focus = True, 'board'
        elif action == 'remove':
            if _placement(board, gem_id):
                submit(RemoveGem(gem_id))
                self.placing = False
            else:
                self.message = 'Select a socketed gem to remove.'
        elif action.startswith('bind_'):
            if gem_id not in board.placed_skills:
                self.message = 'Socket a skill gem before assigning a quick key.'
            else:
                index = int(action[-1])
                submit(BindGem(None if board.bindings[index] == gem_id else gem_id, index))
        elif action == 'shape':
            learned = _learned(state)
            shapes = board.owned_shapes(gem_id, learned)
            if len(shapes) < 2:
                self.message = 'Find or reforge another shape of this gem first.'
                return
            active_form = board.selected_shape(gem_id, learned)
            form = shapes[(shapes.index(active_form) + 1) % len(shapes)]
            try:
                board.select_shape(gem_id, form, learned=learned)
            except ValueError as error:
                self.message = str(error)
            else:
                submit(SelectGemShape(gem_id, form))
        elif action == 'reroll':
            if board.ash < REROLL_ASH or board.copies(gem_id, _learned(state)) < 3:
                self.message = f'Reforge needs 3 copies of the same gem and {REROLL_ASH} ash.'
            else:
                self.confirming, self.placing = gem_id, False
                self.focus, self.action_index = 'actions', 1  # default to Cancel
        elif action == 'confirm' and self.confirming:
            submit(RerollGem(self.confirming))
            self.confirming = None

    def handle(self, event, state, submit, transform):
        """Return 'close' only when Escape has no inner operation to cancel."""
        entries = self._sync(state)
        if reject_action_repeat(event):
            return
        controls = self.controls(state)
        pos = pointer(event, transform)
        if self.confirming:
            if event.type == pygame.KEYDOWN:
                if KEYMAP.matches(event, 'back'):
                    self._act('cancel', state, submit)
                elif focus_step(event) or event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    self.action_index = 1 - self.action_index
                elif event.key == pygame.K_RETURN:
                    self._act(controls[self.action_index].action, state, submit)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and (button := hit(controls, pos)):
                self._act(button.action, state, submit)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            button = hit(controls, pos)
            if button:
                self._act(button.action, state, submit)
            elif pos is not None and GRID.collidepoint(pos):
                self.focus = 'board'
                self.cursor = int((pos[0] - GRID.x) // CELL), int((pos[1] - GRID.y) // CELL)
                if self.placing:
                    self._try_place(state, submit)
                elif gem_id := _occupied(state.gem_board).get(self.cursor):
                    self.select(state, gem_id)
            elif pos is not None:
                for i, gem_id in enumerate(entries[self.first_row:self.first_row + VISIBLE_ROWS]):
                    if _row_rect(i).collidepoint(pos):
                        self.select(state, gem_id)
                        self.focus = 'library'
                        break
            return
        if event.type == pygame.MOUSEWHEEL and pos is not None:
            if DETAILS.collidepoint(pos):
                self.detail_scroll = max(0, self.detail_scroll - event.y)
            elif LIBRARY.collidepoint(pos):
                index = max(0, min(len(entries) - 1, entries.index(self.selected) - event.y))
                self.select(state, entries[index])
            return
        if event.type != pygame.KEYDOWN:
            return
        key = event.key
        if KEYMAP.matches(event, 'back'):
            if self.placing:
                self.placing, self.message = False, ''
            else:
                return 'close'
        elif step := focus_step(event):
            self.focus = cycle_focus(self.focus, REGIONS, step)
        elif key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.detail_scroll = max(0, self.detail_scroll + (-5 if key == pygame.K_PAGEUP else 5))
        elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
            self._navigate(key, entries, state)
        elif key == pygame.K_RETURN:
            if self.focus == 'actions':
                self._act(controls[self.action_index].action, state, submit)
            elif self.focus == 'board':
                if self.placing:
                    self._try_place(state, submit)
                elif gem_id := _occupied(state.gem_board).get(self.cursor):
                    self.select(state, gem_id)
            elif self.focus == 'library':
                self._act('place', state, submit)
        else:
            for action, name in GEM_KEYS.items():
                if KEYMAP.matches(event, name, 'gems'):
                    self._act(action, state, submit)
                    break

    def _navigate(self, key, entries, state):
        previous = key in (pygame.K_LEFT, pygame.K_UP)
        step = -1 if previous else 1
        if self.focus == 'library':
            self.select(state, entries[(entries.index(self.selected) + step) % len(entries)])
        elif self.focus == 'board':
            x, y = self.cursor
            if key in (pygame.K_LEFT, pygame.K_RIGHT):
                x = max(0, min(BOARD_SIZE - 1, x + step))
            else:
                y = max(0, min(BOARD_SIZE - 1, y + step))
            self.cursor = x, y
        elif self.focus == 'details':
            self.detail_scroll = max(0, self.detail_scroll + step)
        else:
            self.action_index = (self.action_index + step) % len(self.controls(state))

    def _details(self, state, preview):
        board, gem_id = state.gem_board, self.selected
        skill = _skill(state, gem_id)
        shape = board.shape(gem_id, self.rotation, learned=_learned(state))
        placed = _placement(board, gem_id)
        variant = board.selected_shape(gem_id, _learned(state))
        lines = [f'{_kind(skill, gem_id)}  /  {variant}  /  {len(shape)} cells  /  {board.copies(gem_id, _learned(state))} owned',
                 f'Socketed at column {placed.x+1}, row {placed.y+1}' if placed else 'Outside the board']
        forms = board.shape_counts(gem_id, _learned(state))
        if forms:
            lines.append('Collected shapes: ' + ', '.join(f'{form} ×{count}' for form, count in forms))
        if skill:
            links = board.links(gem_id) if placed else ()
            lines += ['Tags: ' + ', '.join(sorted(gem_tags(gem_id))),
                      'Linked: ' + (', '.join(map(gem_name, links)) or 'none')]
            if preview:
                lines.append('At cursor: ' + (', '.join(map(gem_name, preview.links(gem_id))) or 'no supports'))
            if not skill.learned and gem_id in board.available(_learned(state)):
                lines.append('Found gem: socket to use at base rank. Mastery can be learned separately.')
            if skill.effective_definition and skill.category == 'active':
                definition = skill.effective_definition
                radius = definition.area_of_effect
                area = (f'{radius * definition.inner_radius_ratio:g}–{radius:g} hit band'
                        if definition.inner_radius_ratio else f'{radius:g} area')
                lines.append(f'Effective: {definition.resource_cost:g} {state.resource_name}, '
                             f'{skill.effective_cooldown:.2f}s cooldown, {area}')
                lines.append(f'Direct damage ×{definition.damage_multiplier:g} / range {definition.range:g}')
            lines.append(f'Mastery {skill.rank} / {skill.definition.max_rank}. ' +
                         (f'Next: {skill.next_rank_cost} point(s) at Lv {skill.next_rank_level}.'
                          if skill.next_rank else skill.upgrade_reason or ''))
            if skill.definition.description:
                lines.append(skill.definition.description)
        elif gem_id != BRIDGE_ID:
            support = SUPPORTS[gem_id]
            lines.extend((support.description, 'Fits: ' + (support.required_tag or 'active skill'),
                          'Class: ' + (support.class_id or 'any')))
            if placed and not board.support_enabled(gem_id):
                lines.append('Dormant: place a prism touching this support to cross its class restriction.')
            targets = [gem_name(s) for s in board.placed_skills if gem_id in board.links(s)]
            lines.append('Supports: ' + (', '.join(targets) or 'none'))
            if preview:
                targets = [gem_name(s) for s in preview.placed_skills if gem_id in preview.links(s)]
                lines.append('At cursor: ' + (', '.join(targets) or 'no compatible skills'))
        else:
            lines.append('Touch a class-restricted support to enable it on this board.')
        if gem_id in board.bindings:
            slot = board.bindings.index(gem_id) + 1
            lines.append('Manual quick key: ' + KEYMAP.label(f'skill_slot_{slot}'))
        return lines

    def _status(self, state, preview_error):
        if self.confirming:
            return f'Reforge {gem_name(self.confirming)}? Spend 3 copies and {REROLL_ASH} ash; the result returns to inventory.'
        if self.message:
            return self.message
        if self.placing:
            return ('Placement: ' + preview_error if preview_error else
                    'Click a cell or press Enter to place. R rotates; Esc cancels.')
        latest = next((e for e in reversed(state.events) if e.id > self.event_floor and
                       e.type in ('gem_board_changed', 'gem_board_rejected', 'build_rejected', 'build_changed')), None)
        if latest:
            return latest.data.get('message') or latest.data.get('reason') or 'Gem configuration updated.'
        return ('Select a gem, choose Place, then select its board cell.' if state.map_kind == 'town'
                else 'Inspect your gems here. Board edits require a living character in town.')

    def draw(self, surface, state, font, heading, small):
        entries = self._sync(state)
        preview, preview_error = None, ''
        if self.placing:
            try:
                preview = preview_placement(state.gem_board, self.selected, *self.cursor, self.rotation,
                                            learned=_learned(state), level=state.progression.level)
            except ValueError as error:
                preview_error = str(error)
        for rect in (LIBRARY, SOCKETS, INSPECTOR):
            pygame.draw.rect(surface, PANEL, rect)
            pygame.draw.rect(surface, (77, 91, 112), rect, 1)
        _label(surface, heading, 'Gem inventory', 28, 100, 304, ACCENT)
        _label(surface, small, f'{state.skill_points} mastery points    {state.gem_board.ash} ash',
               28, 128, 304, MUTED)
        occupied = _occupied(state.gem_board)
        owned = set(state.gem_board.available(_learned(state)))
        for i, gem_id in enumerate(entries[self.first_row:self.first_row + VISIBLE_ROWS]):
            rect = _row_rect(i)
            selected = self.selected == gem_id
            if selected:
                pygame.draw.rect(surface, (50, 61, 80), rect)
                pygame.draw.rect(surface, ACCENT, rect, 1)
            skill = _skill(state, gem_id)
            flag = 'Socketed' if gem_id in occupied.values() else 'Owned' if gem_id in owned else f'Lv {skill.unlock_level}'
            _label(surface, font, gem_name(gem_id), rect.x+6, rect.y+5, rect.width-90,
                   TEXT if gem_id in owned else MUTED)
            _label(surface, small, flag, rect.right-80, rect.y+7, 77, ACCENT if gem_id in occupied.values() else MUTED)
        _label(surface, small, f'{self.first_row+1}–{min(len(entries), self.first_row+VISIBLE_ROWS)} / {len(entries)}',
               28, 541, 304, MUTED)
        self._draw_grid(surface, state, occupied, heading, small, preview)
        _label(surface, heading, gem_name(self.selected), INSPECTOR.x+12, 100, 399, ACCENT)
        shape = state.gem_board.shape(self.selected, self.rotation, learned=_learned(state))
        for dx, dy in shape:
            pygame.draw.rect(surface, COLORS[_kind(_skill(state, self.selected), self.selected)],
                             (INSPECTOR.x+12+dx*8, 130+dy*8, 7, 7))
        self.detail_scroll = draw_text_view(surface, small, DETAILS, self._details(state, preview), self.detail_scroll)
        _label(surface, small, 'Assign to manual quick key', 854, 502, 394, MUTED)
        controls = self.controls(state)
        paint_controls(surface, font, controls, selected=controls[self.action_index % len(controls)].action
                       if self.focus == 'actions' else None)
        _label(surface, font, self._status(state, preview_error), 20, 640, 1240,
               ERROR if self.message or self.confirming or preview_error else TEXT)
        _label(surface, small, 'Tab focus  |  Arrows select  |  E place  R rotate  U unsocket  L learn/rank  V shape  A auto  |  1–4 bind  |  PgUp/PgDn details',
               20, 679, 1240, MUTED)
        regions = {'library': LIBRARY, 'board': SOCKETS, 'details': INSPECTOR}
        if self.focus in regions:
            pygame.draw.rect(surface, ACCENT, regions[self.focus], 2)

    def _draw_grid(self, surface, state, occupied, heading, small, preview):
        board = state.gem_board
        _label(surface, heading, 'Skill grid', SOCKETS.x+14, 100, 200, ACCENT)
        _label(surface, small, f'{len(occupied)}/{BOARD_SIZE**2} cells  ·  Auto-cast {"ON" if board.auto_cast else "OFF"}',
               SOCKETS.x+14, 130, 425, MUTED)
        ghost = set()
        if self.placing:
            ghost = {(self.cursor[0] + dx, self.cursor[1] + dy)
                     for dx, dy in board.shape(self.selected, self.rotation, learned=_learned(state))}
        shown = preview or board
        linked = set(shown.links(self.selected)) if self.selected in shown.placed_skills else {
            s for s in shown.placed_skills if self.selected in shown.links(s)}
        for y in range(BOARD_SIZE):
            for x in range(BOARD_SIZE):
                rect = _cell_rect(x, y)
                gem_id = occupied.get((x, y))
                color = COLORS[_kind(_skill(state, gem_id), gem_id)] if gem_id else (33, 40, 55)
                pygame.draw.rect(surface, color, rect if gem_id else rect.inflate(-3, -3))
                if gem_id:
                    edge = ACCENT if gem_id == self.selected else (159, 217, 194) if gem_id in linked else PANEL
                    # Keep a single outside contour per stone, including concave footprints.
                    for neighbor, start, end in (
                        ((x-1,y), rect.topleft, (rect.left, rect.bottom-1)),
                        ((x+1,y), (rect.right-1, rect.top), (rect.right-1, rect.bottom-1)),
                        ((x,y-1), rect.topleft, (rect.right-1, rect.top)),
                        ((x,y+1), (rect.left, rect.bottom-1), (rect.right-1, rect.bottom-1))):
                        if occupied.get(neighbor) != gem_id:
                            pygame.draw.line(surface, edge, start, end, 2)
                if (x,y) in ghost:
                    pygame.draw.rect(surface, (168, 232, 207) if preview else ERROR, rect.inflate(-8, -8), 2)
        for p in board.placements:
            rect = _cell_rect(p.x, p.y)
            # A rotated footprint need not include its bounding-box origin.
            dx, dy = min(board.shape(p.gem_id, p.rotation), key=lambda cell: (cell[1],cell[0]))
            rect = rect.move(dx*CELL, dy*CELL)
            span = 1
            while occupied.get((p.x + dx + span, p.y + dy)) == p.gem_id:
                span += 1
            width = CELL * span - 10
            for i, name in enumerate(wrapped_lines((gem_name(p.gem_id),), small, width)[:2]):
                _label(surface, small, name, rect.x+5, rect.y+5+i*17, width)
            kind = _kind(_skill(state, p.gem_id), p.gem_id)
            _label(surface, small, {'Active':'Skill', 'Support':'Link'}.get(kind, kind),
                   rect.x+5, rect.y+45, width, TEXT)
        if self.focus == 'board' or self.placing:
            pygame.draw.rect(surface, (242, 240, 224), _cell_rect(*self.cursor).inflate(-3,-3), 2)
        _label(surface, small, 'Touch an edge to link a matching skill and support.', SOCKETS.x+12, 530, 438, MUTED)


GEM_KEYS = {'place': 'place', 'rotate': 'rotate', 'remove': 'remove', 'learn': 'learn', 'shape': 'shape',
            'reroll': 'reroll', 'auto': 'auto', 'mastery': 'mastery',
            **{f'bind_{i}': f'bind_{i+1}' for i in range(4)}}
