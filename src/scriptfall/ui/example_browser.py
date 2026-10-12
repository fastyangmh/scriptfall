"""Transient host-side browsing and guarded buffer replacement."""
import textwrap
import pygame
from scriptfall.scripting.examples import ExampleCatalog
from scriptfall.ui.exit_guard import ExitGuard
from scriptfall.ui.items import Organization
from scriptfall.ui.release import Menu
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.navigation import Control, hit, paint_controls


class ExampleBrowser:
    def __init__(self, editor, catalog=None):
        self.editor = editor
        self.catalog = catalog or ExampleCatalog()
        self.search = Organization(searching=True)
        self.category = self.class_id = ''
        self.selected_id = None
        self.preview = False
        self.scroll = 0
        self.menu = None
        self.guard = ExitGuard(editor)
        self.pending = None
        self.context = None
        self.rect = pygame.Rect(0, 0, 480, 320)
        self.row_height = 18
        self.visible_rows = 8
        self.focus = 'search'
        self.preview_focus = 0
        self.command_keys = set()
        self.command_buttons = set()

    def bind(self, editor, game):
        context = (editor, editor.path, game)
        if self.context is not None and context != self.context:
            self.cancel()
            self.selected_id = None
            self.preview = False
        self.editor = editor
        self.context = context
        if self.guard.editor is not editor:
            self.guard = ExitGuard(editor)

    def cancel(self):
        self.pending = self.menu = None
        self.guard.choose('Cancel')

    def rows(self):
        rows = self.catalog.search(self.search.text, self.category, self.class_id)
        if self.selected_id not in {e.id for e in rows}:
            self.selected_id = None
            self.preview = False
        self.scroll = min(self.scroll, max(0, len(rows)-self.visible_rows))
        return rows

    def select(self, identity):
        if identity not in {e.id for e in self.rows()}:
            raise ValueError('Example is not visible')
        self.selected_id = identity
        self.scroll = 0
        self.preview = True
        self.search.searching = False
        self.focus = 'list'
        self.preview_focus = 0

    def filter_choices(self, field):
        return (('', *sorted({e.category for e in self.catalog.entries})) if field == 'category'
                else ('', *sorted({c for e in self.catalog.entries for c in e.classes})))

    def cycle_filter(self, field, delta=1):
        choices = self.filter_choices(field)
        setattr(self, field, choices[(choices.index(getattr(self, field)) + delta) % len(choices)])
        self.rows()
        self.scroll = 0

    def header_controls(self):
        """Local rectangles shared by the visible header and pointer routing."""
        back = pygame.Rect(self.rect.width-122, 1, 116, 22)
        action = 'load' if self.preview else 'search'
        label = 'Load (Enter)' if self.preview else 'Search: '+self.search.text+('_' if self.search.searching else '')
        return (Control(action, label, pygame.Rect(6, 1, back.left-12, 22)),
                Control('back', 'Back (Esc)', back))

    def list_rect(self):
        return pygame.Rect(6, 96, self.rect.width-12, self.visible_rows*self.row_height)

    def request_load(self):
        self.rows()
        if self.selected_id is None:
            return
        entry = self.catalog.by_id[self.selected_id]
        # Snapshot supported text before any Save. No resource read can fail after saving.
        code = self.catalog.text(entry.id)
        if len(code) > 262144:
            raise ValueError('Example exceeds editor buffer limit')
        self.pending = (self.context, self.editor, self.editor.path, entry.id, code)
        self.menu = Menu('Load ' + entry.id + '?', ('Load', 'Cancel'),
                         ('Replace buffer only; no Save or Run.',
                          entry.kind + ' | ' + (', '.join(entry.classes) or 'Any class'),
                          f'Minimum level: {entry.minimum_level or "not specified"}; intended build: {entry.intended_build_level or "not specified"}',
                          'Review full requirements in preview; Cancel returns.'))

    def choose(self, choice):
        if choice in ('Cancel', 'Back'):
            self.cancel()
            return False
        if self.pending is None:
            return False
        context, editor, path, identity, code = self.pending
        if context != self.context or editor is not self.editor or path != self.editor.path:
            self.cancel()
            return False
        if self.guard.action is not None:
            action = self.guard.choose(choice)
            if action is None:
                if self.guard.action is None:
                    self.cancel()
                else:
                    self.menu = self.guard.menu
                self.menu.lines = ('Load: ' + identity,) + self.menu.lines
                return False
        elif choice == 'Load':
            if not self.guard.request(identity):
                self.menu = self.guard.menu
                self.menu.lines = ('Load: ' + identity,) + self.menu.lines
                return False
        else:
            return False
        self.editor.replace_buffer(code)
        self.cancel()
        return True

    def handle(self, event):
        # All browser input is consumed before runtime/global/game shortcuts.
        if event.type == pygame.KEYUP:
            self.command_keys.discard(event.key)
        elif event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_TAB):
            if event.key in self.command_keys or getattr(event, 'repeat', False):
                return None
            self.command_keys.add(event.key)
        if event.type == pygame.MOUSEBUTTONUP:
            self.command_buttons.discard(event.button)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if event.button in self.command_buttons:
                return None
            self.command_buttons.add(event.button)
        if self.menu:
            local = event
            if hasattr(event, 'pos'):
                local = pygame.event.Event(event.type, {**event.dict, 'pos': (event.pos[0]-self.rect.x, event.pos[1]-self.rect.y)})
            choice = self.menu.handle(local, DisplayTransform(self.rect.size, self.rect.size))
            return 'loaded' if self.choose(choice) else None
        if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            if self.preview:
                self.preview_focus = 1 - self.preview_focus
            else:
                fields = ('search', 'category', 'class_id', 'list')
                self.focus = fields[(fields.index(self.focus) + (-1 if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1)) % len(fields)]
                self.search.searching = self.focus == 'search'
            return None
        if event.type == pygame.KEYDOWN and not self.preview:
            if event.key == pygame.K_BACKSPACE and getattr(event, 'mod', 0) & (pygame.KMOD_CTRL | pygame.KMOD_GUI):
                self.search.text = self.category = self.class_id = ''
                self.rows()
                self.scroll = 0
                return None
            if self.focus in ('category', 'class_id') and event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN):
                self.cycle_filter(self.focus, -1 if event.key == pygame.K_LEFT else 1)
                return None
        if (self.search.searching and event.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT, pygame.TEXTEDITING)
                and self.search.handle(event)):
            if not self.search.searching:
                self.focus = 'list'
            self.scroll = 0
            self.rows()
            return None
        if event.type == pygame.KEYDOWN:
            if event.key == KEYMAP.key('back'):
                if self.preview:
                    self.preview = False
                    self.scroll = 0
                else:
                    return 'back'
            elif event.key == KEYMAP.key('confirm', 'menu'):
                if self.preview:
                    if self.preview_focus:
                        self.preview = False
                        self.scroll = 0
                    else:
                        self.request_load()
                elif self.selected_id:
                    self.select(self.selected_id)
            elif self.preview and event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                self.scroll = max(0, self.scroll + {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -10, pygame.K_PAGEDOWN: 10}[event.key])
            elif event.key in (pygame.K_UP, pygame.K_DOWN) and not self.preview:
                rows = self.rows()
                if rows:
                    index = next((i for i,e in enumerate(rows) if e.id == self.selected_id), -1)
                    index = max(0, min(len(rows)-1, index + (-1 if event.key == pygame.K_UP else 1)))
                    self.selected_id = rows[index].id
                    self.scroll = max(0, min(self.scroll, index))
                    if index >= self.scroll + self.visible_rows:
                        self.scroll = index-self.visible_rows+1
        elif event.type == pygame.MOUSEWHEEL:
            self.scroll = max(0, self.scroll - event.y * 3)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos):
            x, y = event.pos[0]-self.rect.x, event.pos[1]-self.rect.y
            control = hit(self.header_controls(), (x, y))
            if control:
                if control.action == 'load':
                    self.request_load()
                elif control.action == 'search':
                    self.search.searching = True
                    self.focus = 'search'
                elif self.preview:
                    self.preview = False
                    self.scroll = 0
                else:
                    return 'back'
            elif not self.preview and 24 <= y < 64:
                self.focus = 'category' if y < 44 else 'class_id'
                self.search.searching = False
                self.cycle_filter(self.focus)
            elif not self.preview and self.list_rect().collidepoint(x, y):
                rows = self.rows()
                index = self.scroll + int((y-self.list_rect().top)//self.row_height)
                if 0 <= index < len(rows):
                    self.select(rows[index].id)
        return None

    def draw(self, surface, rect, font, runtime):
        self.rect = rect.copy()
        self.row_height = max(18, font.get_linesize())
        self.visible_rows = max(1, (rect.height-96)//self.row_height)
        canvas = surface.subsurface(rect)
        canvas.fill((20,24,35))
        if self.menu:
            self.menu.draw(canvas, font)
            return
        columns = max(16, (rect.width-12)//max(1,font.size('M')[0]))
        def line(text, y, color=(210,220,235)):
            canvas.blit(font.render(text, False, color),(6,y))
        selected = ('back' if self.preview_focus else 'load') if self.preview else 'search' if self.focus == 'search' else None
        paint_controls(canvas, font, self.header_controls(), selected=selected)
        if self.preview and self.selected_id:
            entry = self.catalog.by_id[self.selected_id]
            metadata = [entry.id+' | '+entry.kind, entry.title, entry.purpose, 'Classes: '+(', '.join(entry.classes) or 'Any'), entry.requirements,
                        f'Runtime: {runtime.state}; saved code may continue running.', 'Read-only preview. Load edits buffer; Save writes disk.', 'Running scripts follow saved-file edits. Run/Reload is explicit.']
            lines = [part for value in metadata for part in (textwrap.wrap(value,columns) or [''])]
            lines += ['', '--- CODE ---']
            lines += [part for value in self.catalog.text(entry.id).splitlines() for part in (textwrap.wrap(value,columns,replace_whitespace=False,drop_whitespace=False) or [''])]
            rows = max(1,(rect.height-28)//self.row_height)
            self.scroll = min(self.scroll,max(0,len(lines)-rows))
            for i,value in enumerate(lines[self.scroll:self.scroll+rows]):
                line(value,28+i*self.row_height)
        else:
            line(('> ' if self.focus == 'category' else '')+'Category: '+(self.category or 'All'),25)
            label=('> ' if self.focus == 'class_id' else '')+'Class: '+(self.class_id or 'Any')
            canvas.blit(font.render(label,False,(210,220,235)),(6,45))
            line(f'{len(self.rows())} examples | Tab focus | arrows / Enter',71)
            for i,entry in enumerate(self.rows()[self.scroll:self.scroll+self.visible_rows]):
                line(('> ' if entry.id==self.selected_id else '')+entry.id+' ['+entry.kind+']',self.list_rect().top+i*self.row_height)
