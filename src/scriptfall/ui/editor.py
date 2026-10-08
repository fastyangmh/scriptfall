"""Small file-backed text editor. No runtime or simulation state lives here."""
from dataclasses import dataclass
from pathlib import Path
from sys import getsizeof
import os
import tempfile
import pygame
from scriptfall.ui.bindings import KEYMAP, shortcut_key
from scriptfall.scripting.templates import TEMPLATES
from scriptfall.scripting.limits import MAX_SOURCE_BYTES

MAX_HISTORY_BYTES = 1024 * 1024
MAX_HISTORY_EDITS = 100


@dataclass(frozen=True)
class TextEdit:
    start: int
    before: str
    after: str
    cursor: int
    anchor: int

    @property
    def size(self):
        return getsizeof(self.before) + getsizeof(self.after)


class EditorConflict(OSError):
    pass


class CodeEditor:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.text = self._disk = self.path.read_text(encoding='utf-8', errors='replace')
        self.cursor = self.anchor = 0
        self.scroll = self.column_scroll = 0
        self.visible_rows = 14
        self.visible_columns = 49
        self._undo: list[TextEdit] = []
        self._redo: list[TextEdit] = []

    @property
    def dirty(self) -> bool:
        return self.text != self._disk

    @property
    def selection(self) -> tuple[int, int]:
        return min(self.anchor, self.cursor), max(self.anchor, self.cursor)

    def refresh(self) -> bool:
        """Clean buffers follow external edits; dirty buffers remain untouched."""
        disk = self.path.read_text(encoding='utf-8', errors='replace')
        if disk != self._disk and not self.dirty:
            self.text = self._disk = disk
            self.cursor = self.anchor = min(self.cursor, len(disk))
            self._undo.clear()
            self._redo.clear()
            return True
        return False

    def save(self, *, overwrite_external: bool = False) -> None:
        self._validate_size(self.text)
        disk = self.path.read_text(encoding='utf-8', errors='replace') if self.path.exists() else None
        if disk != self._disk and not overwrite_external:
            raise EditorConflict('File changed externally. Ctrl/Cmd+Shift+S explicitly overwrites it; close/reopen a clean editor to refresh.')
        # A temporary sibling plus replace prevents a reload seeing half a write.
        descriptor, name = tempfile.mkstemp(prefix='.scriptfall-', suffix='.py', dir=self.path.parent)
        try:
            with os.fdopen(descriptor, 'w', encoding='utf-8') as file:
                file.write(self.text)
            os.replace(name, self.path)
            self._disk = self.text
        finally:
            if os.path.exists(name):
                os.unlink(name)

    @staticmethod
    def _validate_size(text):
        if len(text.encode('utf-8')) > MAX_SOURCE_BYTES:
            raise ValueError('Editor buffer exceeds 256 KiB of UTF-8 source')

    @property
    def history_bytes(self):
        return sum(edit.size for edit in self._undo + self._redo)

    def _trim_history(self):
        while (len(self._undo) + len(self._redo) > MAX_HISTORY_EDITS
                or self.history_bytes > MAX_HISTORY_BYTES):
            (self._undo or self._redo).pop(0)

    def _edit(self, start, end, value):
        text = self.text[:start] + value + self.text[end:]
        self._validate_size(text)
        before = self.text[start:end]
        if before != value:
            self._redo.clear()
            self._undo.append(TextEdit(start, before, value, self.cursor, self.anchor))
            self._trim_history()
            self.text = text
        self.cursor = self.anchor = start + len(value)
        self.ensure_visible()

    def insert(self, value: str) -> None:
        self._edit(*self.selection, value)

    def replace_buffer(self, text: str) -> None:
        """One undoable document edit; retains the character's path and disk baseline."""
        self._edit(0, len(self.text), text)
        self.move_cursor(0)
        self.scroll = self.column_scroll = 0

    def template(self, name: str) -> None:
        """Replace the buffer only; writing it requires an explicit Save."""
        self.replace_buffer(TEMPLATES[name])

    def row_column(self) -> tuple[int, int]:
        before = self.text[:self.cursor]
        return before.count('\n'), len(before.rsplit('\n', 1)[-1])

    def ensure_visible(self, rows: int | None = None, columns: int | None = None) -> None:
        rows = self.visible_rows if rows is None else rows
        columns = self.visible_columns if columns is None else columns
        row, column = self.row_column()
        self.scroll = max(0, min(self.scroll, row))
        if row >= self.scroll + rows:
            self.scroll = row - rows + 1
        self.column_scroll = max(0, min(self.column_scroll, column))
        if column >= self.column_scroll + columns:
            self.column_scroll = column - columns + 1

    def move_cursor(self, position: int, select: bool = False) -> None:
        self.cursor = max(0, min(len(self.text), position))
        if not select:
            self.anchor = self.cursor
        self.ensure_visible()

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.TEXTINPUT:
            mods = pygame.key.get_mods()
            if not (mods & pygame.KMOD_GUI or (mods & pygame.KMOD_CTRL and not mods & pygame.KMOD_ALT)):
                self.insert(event.text)
            return
        if event.type == pygame.MOUSEWHEEL:
            horizontal = getattr(event, 'x', 0)
            if getattr(event, 'mod', pygame.key.get_mods()) & pygame.KMOD_SHIFT:
                horizontal -= event.y
            if horizontal:
                longest = max(len(self.path.name), max(map(len, self.text.split('\n')), default=0))
                self.column_scroll = max(0, min(max(0, longest - self.visible_columns + 1), self.column_scroll + horizontal * 3))
                return
            self.scroll = max(0, min(max(0, len(self.text.split('\n')) - 1), self.scroll - event.y * 3))
            return
        if event.type != pygame.KEYDOWN:
            return
        control, shift = bool(event.mod & (pygame.KMOD_CTRL | pygame.KMOD_GUI)), bool(event.mod & pygame.KMOD_SHIFT)
        if control and not event.mod & pygame.KMOD_ALT:
            key = shortcut_key(event)
            if key == KEYMAP.key('select_all', 'editor'):
                self.anchor, self.cursor = 0, len(self.text)
            elif key in (KEYMAP.key('copy', 'editor'), KEYMAP.key('cut', 'editor')):
                start, end = self.selection
                if start == end:
                    return
                try:
                    pygame.scrap.put_text(self.text[start:end])
                except pygame.error as error:
                    raise OSError('System clipboard copy failed; selection retained.') from error
                if key == KEYMAP.key('cut', 'editor') and start != end:
                    self.insert('')
            elif key == KEYMAP.key('paste', 'editor'):
                try:
                    value = pygame.scrap.get_text()
                except pygame.error as error:
                    raise OSError('System clipboard paste failed; document unchanged.') from error
                if value:
                    self.insert(value.replace('\r\n', '\n').replace('\r', '\n'))
            elif key in (KEYMAP.key('undo', 'editor'), KEYMAP.key('redo', 'editor')):
                redo = key == KEYMAP.key('redo', 'editor') or shift
                source, destination = (self._redo, self._undo) if redo else (self._undo, self._redo)
                if source:
                    edit = source.pop()
                    destination.append(TextEdit(edit.start, edit.after, edit.before, self.cursor, self.anchor))
                    self.text = self.text[:edit.start] + edit.before + self.text[edit.start+len(edit.after):]
                    self.cursor, self.anchor = edit.cursor, edit.anchor
                    self._trim_history()
                    self.ensure_visible()
            return
        row, column = self.row_column()
        lines = self.text.split('\n')
        if event.key in (KEYMAP.key('left', 'editor'), KEYMAP.key('right', 'editor')):
            self.move_cursor(self.cursor + (-1 if event.key == KEYMAP.key('left', 'editor') else 1), shift)
        elif event.key in (KEYMAP.key('up', 'editor'), KEYMAP.key('down', 'editor'), KEYMAP.key('page_up', 'editor'), KEYMAP.key('page_down', 'editor')):
            delta = {KEYMAP.key('up', 'editor'): -1, KEYMAP.key('down', 'editor'): 1, KEYMAP.key('page_up', 'editor'): -self.visible_rows, KEYMAP.key('page_down', 'editor'): self.visible_rows}[event.key]
            target = max(0, min(len(lines) - 1, row + delta))
            self.move_cursor(sum(len(line) + 1 for line in lines[:target]) + min(column, len(lines[target])), shift)
        elif event.key in (KEYMAP.key('home', 'editor'), KEYMAP.key('end', 'editor')):
            start = self.cursor - column
            self.move_cursor(start if event.key == KEYMAP.key('home', 'editor') else start + len(lines[row]), shift)
        elif event.key == KEYMAP.key('newline', 'editor'):
            indent = lines[row][:len(lines[row]) - len(lines[row].lstrip(' '))]
            if lines[row][:column].rstrip().endswith(':'):
                indent += '    '
            self.insert('\n' + indent)
        elif event.key == KEYMAP.key('indent', 'editor'):
            self.insert('    ')
        elif event.key in (KEYMAP.key('backspace', 'editor'), KEYMAP.key('delete', 'editor')):
            if self.cursor == self.anchor:
                self.anchor = max(0, self.cursor - 1) if event.key == KEYMAP.key('backspace', 'editor') else min(len(self.text), self.cursor + 1)
            self.insert('')

    def click(self, x: float, y: float, rect: pygame.Rect, font: pygame.font.Font, select: bool = False) -> None:
        lines = self.text.split('\n')
        line_height = max(12, font.get_linesize())
        row = max(0, min(len(lines) - 1, self.scroll + int((y - rect.y - 32) // line_height)))
        column = self.column_scroll + max(0, int((x - rect.x - 30) // font.size('M')[0]))
        self.move_cursor(sum(len(line) + 1 for line in lines[:row]) + min(column, len(lines[row])), select)

    def draw(self, surface: pygame.Surface, rect: pygame.Rect, font: pygame.font.Font) -> None:
        line_height = max(12, font.get_linesize())
        old_clip = surface.get_clip()
        surface.set_clip(rect)
        pygame.draw.rect(surface, (20, 24, 35), rect)
        def text(value, x, y, color=(215, 225, 238)):
            surface.blit(font.render(value, False, color), (x, y))
        rows = max(1, (rect.height - 34) // line_height)
        char_width = font.size('M')[0]
        columns = max(1, (rect.width - 36) // max(1, char_width))
        if rows != self.visible_rows or columns != self.visible_columns:
            self.visible_rows, self.visible_columns = rows, columns
            self.ensure_visible()
        filename = self.path.name + (' *' if self.dirty else '')
        filename_offset = min(self.column_scroll, max(0, len(filename) - columns))
        text(filename[filename_offset:], rect.x + 5, rect.y + 3)
        row, column = self.row_column()
        text(f'Ln {row + 1}:{column + 1} | Shift+wheel: horizontal', rect.x + 5, rect.y + 17, (145, 165, 185))
        lines = self.text.split('\n')
        start, end = self.selection
        offset = sum(len(line) + 1 for line in lines[:self.scroll])
        for index, line in enumerate(lines[self.scroll:self.scroll + self.visible_rows]):
            y = rect.y + 32 + index * line_height
            left, right = max(0, start - offset), min(len(line), end - offset)
            if right > left:
                pygame.draw.rect(surface, (48, 74, 115), (rect.x + 30 + (left - self.column_scroll) * char_width, y, (right - left) * char_width, line_height))
            text(str(self.scroll + index + 1), rect.x + 3, y, (115, 130, 150))
            text(line[self.column_scroll:], rect.x + 30, y)
            offset += len(line) + 1
        row, column = self.row_column()
        if self.scroll <= row < self.scroll + self.visible_rows:
            x, y = rect.x + 30 + (column - self.column_scroll) * char_width, rect.y + 32 + (row - self.scroll) * line_height
            pygame.draw.line(surface, (245, 210, 100), (x, y), (x, y + line_height - 1))
        surface.set_clip(old_clip)
