"""Transient host-side browsing and guarded buffer replacement."""
import textwrap
import pygame
from scriptfall.scripting.examples import ExampleCatalog
from scriptfall.ui.exit_guard import ExitGuard
from scriptfall.ui.items import Organization
from scriptfall.ui.release import Menu
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.bindings import KEYMAP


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
        if self.menu:
            local = event
            if hasattr(event, 'pos'):
                local = pygame.event.Event(event.type, {**event.dict, 'pos': (event.pos[0]-self.rect.x, event.pos[1]-self.rect.y)})
            choice = self.menu.handle(local, DisplayTransform(self.rect.size, self.rect.size))
            return 'loaded' if self.choose(choice) else None
        if self.search.searching and self.search.handle(event):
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
            if y < 24:
                if x < self.rect.width/2:
                    if self.preview:
                        self.request_load()
                    else:
                        self.search.searching = True
                elif self.preview:
                    self.preview = False
                    self.scroll = 0
                else:
                    return 'back'
            elif not self.preview and y < 64:
                if y < 44:
                    choices = ('', *sorted({e.category for e in self.catalog.entries}))
                    self.category = choices[(choices.index(self.category)+1)%len(choices)]
                else:
                    choices = ('', *sorted({c for e in self.catalog.entries for c in e.classes}))
                    self.class_id = choices[(choices.index(self.class_id)+1)%len(choices)]
                self.rows()
                self.scroll = 0
            elif not self.preview and y >= 96:
                rows = self.rows()
                index = self.scroll + int((y-96)//self.row_height)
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
        if self.preview and self.selected_id:
            entry = self.catalog.by_id[self.selected_id]
            line('Load (Enter)                 Back (Esc)', 3, (245,220,150))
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
            line('Search: '+self.search.text+('_' if self.search.searching else '')+'    Back (Esc)',3,(245,220,150))
            line('Category: '+(self.category or 'All'),25)
            label='Class: '+(self.class_id or 'Any')
            canvas.blit(font.render(label,False,(210,220,235)),(6,45))
            line(f'{len(self.rows())} examples | click to preview | wheel scroll',71)
            for i,entry in enumerate(self.rows()[self.scroll:self.scroll+self.visible_rows]):
                line(('> ' if entry.id==self.selected_id else '')+entry.id+' ['+entry.kind+']',96+i*self.row_height)
