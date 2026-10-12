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
        self.text = ''
        self._disk = None
        self.status = ''
        self.status_error = False
        self.show_feedback = False
        self.font_size = None
        self._font = self._status_font = None
        self.cursor = self.anchor = 0
        self.scroll = self.column_scroll = 0
        self.visible_rows = 14
        self.visible_columns = 49
        self._undo: list[TextEdit] = []
        self._redo: list[TextEdit] = []
        self.refresh()

    @property
    def dirty(self) -> bool:
        return self.text != (self._disk if self._disk is not None else '')

    @property
    def selection(self) -> tuple[int, int]:
        return min(self.anchor, self.cursor), max(self.anchor, self.cursor)

    def notify(self, message, *, error=False):
        self.status, self.status_error = str(message), error

    def _read_source(self, *, preview_invalid=False):
        """Bound the read itself as well as the stat (the file can grow between them)."""
        with self.path.open('rb') as file:
            if os.fstat(file.fileno()).st_size > MAX_SOURCE_BYTES:
                raise ValueError('Source exceeds 256 KiB of UTF-8 bytes')
            source = file.read(MAX_SOURCE_BYTES + 1)
        if len(source) > MAX_SOURCE_BYTES:
            raise ValueError('Source exceeds 256 KiB of UTF-8 bytes')
        invalid = False
        try:
            text = source.decode('utf-8-sig')
        except UnicodeDecodeError as error:
            if not preview_invalid:
                raise ValueError('Source is not valid UTF-8') from error
            text = source.decode('utf-8-sig', errors='replace')
            # Preserve the established readable invalid-source preview, but its
            # replacement glyphs must also fit the editable UTF-8 byte budget.
            self._validate_size(text)
            invalid = True
        return text.replace('\r\n', '\n').replace('\r', '\n'), invalid

    def refresh(self, *, discard=False) -> bool:
        """Clean buffers follow external edits; dirty buffers remain untouched."""
        try:
            disk, invalid = self._read_source(preview_invalid=self._disk is None)
        except (OSError, ValueError) as error:
            self.notify(f'{error}. Buffer kept. Repair/reduce the file externally, then Cmd/Ctrl+R.', error=True)
            return False
        if self.dirty and not discard:
            if disk != self._disk:
                self.notify('File changed externally; unsaved buffer kept. Cmd/Ctrl+R asks before reload.', error=True)
            return False
        if disk != self._disk or discard:
            self.text = self._disk = disk
            self.cursor = self.anchor = min(self.cursor, len(disk))
            self._undo.clear()
            self._redo.clear()
            self.ensure_visible()
            self.notify('Invalid UTF-8 preview; replacement characters shown. Repair the file externally or explicitly overwrite with Cmd/Ctrl+Shift+S.'
                        if invalid else 'Loaded saved file.', error=invalid)
            return True
        return False

    def save(self, *, overwrite_external: bool = False) -> None:
        try:
            self._save(overwrite_external=overwrite_external)
        except (OSError, ValueError) as error:
            self.notify(error, error=True)
            raise
        self.notify('Saved ' + self.path.name + '.')

    def _save(self, *, overwrite_external=False):
        self._validate_size(self.text)
        if not overwrite_external:
            try:
                disk = self._read_source()[0] if self.path.exists() else None
            except ValueError as error:
                raise EditorConflict(str(error) + '. Buffer kept; repair the file externally or Cmd/Ctrl+Shift+S to overwrite.') from error
            if self._disk is None or disk != self._disk:
                raise EditorConflict('File changed externally. Buffer kept; Cmd/Ctrl+R reloads with confirmation, Cmd/Ctrl+Shift+S overwrites.')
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

    def indent(self, *, reverse=False):
        """Indent touched lines, excluding a selection's final column-zero line."""
        first, last = self.selection
        if first == last and not reverse:
            self.insert('    ')
            return
        start = self.text.rfind('\n', 0, first) + 1
        end = self.text.find('\n', last - 1 if last > first else last)
        if end < 0:
            end = len(self.text)
        edits, replacement, offset = [], [], start
        for line in self.text[start:end].split('\n'):
            remove = (1 if line.startswith('\t') else min(4, len(line) - len(line.lstrip(' ')))) if reverse else 0
            insert = '' if reverse else '    '
            edits.append((offset, remove, len(insert)))
            replacement.append(insert + line[remove:])
            offset += len(line) + 1
        def adjusted(position):
            delta = 0
            for position_start, removed, added in edits:
                if position < position_start:
                    break
                if position < position_start + removed:
                    return position_start + delta + added
                delta += added - removed
            return position + delta
        cursor, anchor = adjusted(self.cursor), adjusted(self.anchor)
        self._edit(start, end, '\n'.join(replacement))
        self.cursor, self.anchor = cursor, anchor
        self.ensure_visible()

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
        font = getattr(self, '_render_font', None)
        if font is not None:
            line = self.text.split('\n')[row]
            while self.column_scroll < column and font.size(line[self.column_scroll:column])[0] >= self._body_width:
                self.column_scroll += 1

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
            self.indent(reverse=shift)
        elif event.key in (KEYMAP.key('backspace', 'editor'), KEYMAP.key('delete', 'editor')):
            if self.cursor == self.anchor:
                self.anchor = max(0, self.cursor - 1) if event.key == KEYMAP.key('backspace', 'editor') else min(len(self.text), self.cursor + 1)
            self.insert('')

    def set_font_size(self, size):
        if type(size) is not int or not 10 <= size <= 28:
            raise ValueError('Editor text size must be 10–28')
        if size != self.font_size:
            self.font_size, self._font = size, None

    def display_font(self, fallback):
        if self.font_size is None or fallback.get_point_size() == self.font_size:
            return fallback
        if self._font is None:
            from scriptfall.ui.fonts import programming_font
            self._font = programming_font(self.font_size)
        return self._font

    def feedback_lines(self, font, width):
        from scriptfall.ui.navigation import wrapped_lines
        messages = []
        if self.show_feedback:
            messages.append(KEYMAP.hint(('Unsaved buffer' if self.dirty else 'Saved buffer' if self._disk is not None else 'File not loaded')
                + ' | {run_script} runs saved file.'))
        if (self.show_feedback or self.status_error) and self.status:
            messages.append(self.status)
        return wrapped_lines(messages, font, width)

    def _layout(self, rect, fallback):
        font = self.display_font(fallback)
        if self._status_font is None:
            from scriptfall.ui.fonts import programming_font
            self._status_font = programming_font(11)
        status_font = self._status_font
        feedback = self.feedback_lines(status_font, max(1, rect.width - 10))
        status_height = max(12, status_font.get_linesize())
        max_status_rows = max(1, (rect.height // 2 - 6) // status_height)
        if len(feedback) > max_status_rows:
            feedback = feedback[:max_status_rows]
            feedback[-1] = 'More detail in Console.'
        footer_height = len(feedback) * status_height + 6 if feedback else 0
        gutter = max(30, font.size(str(self.text.count('\n') + 1))[0] + 8)
        body = pygame.Rect(rect.x + gutter, rect.y + 32,
                           max(1, rect.width - gutter - 6), max(1, rect.height - 34 - footer_height))
        rows = max(1, body.height // max(12, font.get_linesize()))
        columns = max(1, body.width // max(1, font.size('M')[0]))
        self._render_font, self._body_width = font, body.width
        signature = (tuple(body), rows, columns, self.font_size)
        if signature != getattr(self, '_layout_signature', None):
            self._layout_signature = signature
            self.visible_rows, self.visible_columns = rows, columns
            self.ensure_visible()
        return font, body, pygame.Rect(rect.x, rect.bottom - footer_height, rect.width, footer_height), feedback

    def click(self, x: float, y: float, rect: pygame.Rect, font: pygame.font.Font,
              select: bool = False, *, clamp: bool = False) -> bool:
        """Place/extend a selection using the same measured body as rendering.

        A drag can clamp to the visible text edge without scrolling on its own.
        Headers, line numbers and feedback never start a body selection.
        """
        font, body, _, _ = self._layout(rect, font)
        if not clamp and not body.collidepoint(x, y):
            return False
        x = max(body.left, min(body.right - 1, x))
        y = max(body.top, min(body.bottom - 1, y))
        lines = self.text.split('\n')
        visible_row = min(self.visible_rows - 1, int((y - body.y) // max(12, font.get_linesize())))
        row = max(0, min(len(lines) - 1, self.scroll + visible_row))
        column = min(self.column_scroll, len(lines[row]))
        prefix = ''
        for char in lines[row][column:column + self.visible_columns + 1]:
            next_prefix = prefix + char
            if x - body.x < (font.size(prefix)[0] + font.size(next_prefix)[0]) / 2:
                break
            column += 1
            prefix = next_prefix
        self.move_cursor(sum(len(line) + 1 for line in lines[:row]) + column, select)
        return True

    def draw(self, surface: pygame.Surface, rect: pygame.Rect, font: pygame.font.Font) -> None:
        font, body, footer, feedback = self._layout(rect, font)
        line_height = max(12, font.get_linesize())
        old_clip = surface.get_clip()
        surface.set_clip(rect)
        pygame.draw.rect(surface, (20, 24, 35), rect)
        def text(value, x, y, color=(215, 225, 238), selected_font=font):
            surface.blit(selected_font.render(value, False, color), (x, y))
        filename = self.path.name + (' *' if self.dirty else '')
        filename_offset = min(self.column_scroll, max(0, len(filename) - self.visible_columns))
        text(filename[filename_offset:], rect.x + 5, rect.y + 3, selected_font=self._status_font)
        row, column = self.row_column()
        size = f' | {self.font_size}px' if self.font_size is not None else ''
        text(f'Ln {row + 1}:{column + 1}{size} | Shift+wheel: horizontal', rect.x + 5, rect.y + 17,
             (145, 165, 185), self._status_font)
        lines = self.text.split('\n')
        start, end = self.selection
        offset = sum(len(line) + 1 for line in lines[:self.scroll])
        for index, line in enumerate(lines[self.scroll:self.scroll + self.visible_rows]):
            y = body.y + index * line_height
            text(str(self.scroll + index + 1), rect.x + 3, y, (115, 130, 150))
            surface.set_clip(body)
            left = max(self.column_scroll, start - offset)
            right = min(len(line), end - offset, self.column_scroll + self.visible_columns + 1)
            if right > left:
                left_x = font.size(line[self.column_scroll:left])[0]
                width = font.size(line[left:right])[0]
                pygame.draw.rect(surface, (48, 74, 115), (body.x + left_x, y, width, line_height))
            text(line[self.column_scroll:self.column_scroll + self.visible_columns + 1], body.x, y)
            surface.set_clip(rect)
            offset += len(line) + 1
        if (self.scroll <= row < self.scroll + self.visible_rows and
                self.column_scroll <= column <= self.column_scroll + self.visible_columns):
            surface.set_clip(body)
            x = body.x + font.size(lines[row][self.column_scroll:column])[0]
            y = body.y + (row - self.scroll) * line_height
            pygame.draw.line(surface, (245, 210, 100), (x, y), (x, y + line_height - 1))
            surface.set_clip(rect)
        if feedback:
            pygame.draw.rect(surface, (51, 27, 32) if self.status_error else (24, 35, 43), footer)
            surface.set_clip(footer)
            for index, line in enumerate(feedback):
                text(line, footer.x + 5, footer.y + 3 + index * max(12, self._status_font.get_linesize()),
                     (255, 180, 170) if self.status_error else (165, 215, 190), self._status_font)
        surface.set_clip(old_clip)
