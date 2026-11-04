"""Rendered shortcuts and complete read-only debug inspection at supported sizes."""
import pygame
import pytest

from scriptfall.game.commands import ApplyLegendaryPower, MoveTo
from scriptfall.ui.bindings import Keymap
from tests.support.editor_pointer_selection import draw, event


class RecordedSurface(pygame.Surface):
    def __init__(self, size):
        super().__init__(size)
        self.drawn = []
        self.labels = {}

    def blit(self, source, dest, *args, **kwargs):
        result = super().blit(source, dest, *args, **kwargs)
        if id(source) in self.labels:
            self.drawn.append((self.labels[id(source)], pygame.Rect(dest, source.get_size())))
        return result


def record_fonts(monkeypatch, surface):
    from scriptfall.ui import fonts
    original = fonts.programming_font
    retained = []
    class Font:
        def __init__(self, size):
            self.font = original(size)
        def __getattr__(self, name):
            return getattr(self.font, name)
        def render(self, text, *args, **kwargs):
            rendered = self.font.render(text, *args, **kwargs)
            retained.append(rendered)
            surface.labels[id(rendered)] = text
            return rendered
    monkeypatch.setattr(fonts, 'programming_font', Font)
    return Font


@pytest.mark.parametrize('size,detached', [((480, 320), True), ((960, 640), True), ((640, 520), False)])
@pytest.mark.parametrize('body_size', [10, 28])
def test_debug_glyphs_and_zoom_hint_fit_without_overlapping_error(editor_session, monkeypatch, size, detached, body_size):
    ui, game, runtime = editor_session
    ui.detached = detached
    ui.editor.set_font_size(body_size)
    runtime.last_error = 'Traceback (most recent call last):\n  File "/a/very/long/path/player.py", line 42\nValueError: ' + 'long message '*20
    for _ in range(4):
        game.commands.submit(ApplyLegendaryPower('fixture-item', 'fixture-power'))
    canvas = RecordedSurface(size)
    font = record_fonts(monkeypatch, canvas)
    ui.draw(canvas, game, runtime, font(body_size), gameplay_hud=False, detached_layout=detached)
    area = pygame.Rect(size[0]-160, 28, 160, size[1]-28) if detached else pygame.Rect(480, 0, 160, 270)
    sidebar = [(text, rect) for text, rect in canvas.drawn if area.collidepoint(rect.topleft)]
    assert all(area.contains(rect) for text, rect in sidebar)
    shortcuts = ui.debug_shortcuts()
    assert all(any(text == hint for text, rect in sidebar) for hint in shortcuts)
    errors = [rect for text, rect in sidebar if text == 'Last error:' or text.startswith(('player.py:42', 'ValueError:'))]
    assert len(errors) == 3
    shortcut_rects = [rect for text, rect in sidebar if text in shortcuts]
    assert all(not a.colliderect(b) for a in shortcut_rects for b in errors)
    assert any(text.startswith('Queue:') and text.endswith('...') for text, rect in sidebar)
    width = size[0] - (160 if detached else 0)
    hint, rect = next((text, rect) for text, rect in canvas.drawn if 'R reload' in text)
    assert 'Cmd/Ctrl:' in hint and '+/-/0 size' in hint
    assert rect.right <= width and rect.height <= 16
    assert ui.editor.font_size == body_size


def test_debug_snapshot_keyboard_mouse_scroll_and_close_preserve_session(editor_session):
    ui, game, runtime = editor_session
    font, body, _, _ = draw(ui, game, runtime, (480, 320))
    for _ in range(10):
        game.commands.submit(MoveTo(1, 2))
    runtime.last_error = 'Traceback (most recent call last):\n  File "/long/player.py", line 22\nValueError: ' + 'complete details '*80
    before = ui.editor.text, ui.editor.path.read_bytes(), game.ticks, game.commands.pending(), runtime.state
    event(ui, game, runtime, pygame.MOUSEBUTTONDOWN, body.center, button=1)
    assert ui.editor_dragging
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_d, mod=pygame.KMOD_CTRL)
    event(ui, game, runtime, pygame.KEYUP, key=pygame.K_d)
    assert ui.debug_menu and not ui.editor_dragging
    assert runtime.last_error in ui.debug_menu.lines
    assert ui.debug_values(game, runtime)[-1] in ui.debug_menu.lines
    draw(ui, game, runtime, (480, 320))
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_PAGEDOWN, mod=0)
    assert ui.debug_menu.text_scroll > 0
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_F5, mod=0)
    assert runtime.state == before[-1]
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0)
    event(ui, game, runtime, pygame.KEYUP, key=pygame.K_ESCAPE)
    assert ui.debug_menu is None and ui.editor_visible
    event(ui, game, runtime, pygame.MOUSEBUTTONUP, button=1)
    ui.focused = False
    event(ui, game, runtime, pygame.MOUSEBUTTONDOWN, ui.debug_button((480, 320), True).center, button=1)
    assert ui.debug_menu is not None and ui.focused
    assert (ui.editor.text, ui.editor.path.read_bytes(), game.ticks, game.commands.pending(), runtime.state) == before


def test_debug_shortcuts_follow_the_actual_internal_keymap(editor_session, monkeypatch):
    # Programming controls are fixed in user preferences. Substitute an internal
    # mapping to protect the shared hint/handler contract without enabling rebinds.
    import scriptfall.ui.programming as programming
    keymap = Keymap()
    keymap._codes['pause_simulation'] = (pygame.K_F2,)
    keymap._codes['step_simulation'] = (pygame.K_F3,)
    monkeypatch.setattr(programming, 'KEYMAP', keymap)
    ui, game, runtime = editor_session
    canvas = RecordedSurface((480, 320))
    font = record_fonts(monkeypatch, canvas)
    ui.detached = True
    ui.draw(canvas, game, runtime, font(14), gameplay_hud=False, detached_layout=True)
    assert any(text == 'F2 pause game' for text, _ in canvas.drawn)
    assert any(text == 'F3 step game' for text, _ in canvas.drawn)
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_F2, mod=0)
    assert ui.simulation_paused
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_F3, mod=0)
    assert ui.step_requested


def test_plain_plus_and_d_insert_text_while_modified_shortcuts_keep_their_roles(editor_session):
    ui, game, runtime = editor_session
    draw(ui, game, runtime, (480, 320))
    original = ui.editor.text
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_PLUS, mod=0)
    event(ui, game, runtime, pygame.TEXTINPUT, text='+d')
    assert ui.editor.text == '+d'+original and ui.editor.font_size == 14
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_PLUS, mod=pygame.KMOD_CTRL)
    assert ui.editor.font_size == 16
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_0, mod=pygame.KMOD_GUI)
    assert ui.editor.font_size == 14 and ui.debug_menu is None


@pytest.mark.parametrize('physical_size', [(640, 360), (1280, 720), (1920, 1080)])
@pytest.mark.parametrize('dialog', ['debug', 'examples', 'guard'])
def test_first_wheel_reaches_embedded_modal_local_text_without_mouse_motion(editor_session, monkeypatch, physical_size, dialog):
    from scriptfall.ui.app import coding_event
    from scriptfall.ui.display import DisplayTransform
    ui, game, runtime = editor_session
    ui.detached = False
    if dialog == 'debug':
        runtime.last_error = 'ValueError: ' + 'complete traceback detail '*40
        ui.open_debug(game, runtime)
        menu = ui.debug_menu
    elif dialog == 'examples':
        ui.open_examples(game)
        ui.browser.select(ui.browser.rows()[0].id)
        ui.browser.request_load()
        menu = ui.browser.menu
    else:
        ui.editor.insert('# unsaved\n')
        ui.activate('template', runtime, game)
        menu = ui.guard.menu
    draw(ui, game, runtime, (640, 520), False)
    assert menu.text_overflow and menu.text_scroll == 0 and menu.pointer is None
    rect = ui.editor_rect(ui.size)
    local = (menu.padding + 8, 48)
    logical = (rect.x + local[0], rect.y + local[1])
    transform = DisplayTransform(ui.size, physical_size)
    physical = tuple(round(origin+value*transform.scale) for origin, value in zip(transform.rect.topleft, logical))
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: physical)
    wheel = pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1)
    ui.handle(coding_event(wheel, transform, ui), runtime, game)
    assert menu.text_scroll > 0 and menu.selected == 0
    assert menu._navigation_region == 'text'
    assert abs(menu.pointer[0]-local[0]) <= 1 and abs(menu.pointer[1]-local[1]) <= 1


def test_first_wheel_reaches_detached_debug_local_text_without_mouse_motion(editor_session, monkeypatch):
    ui, game, runtime = editor_session
    ui.detached = True
    runtime.last_error = 'ValueError: ' + 'complete detail '*40
    ui.open_debug(game, runtime)
    draw(ui, game, runtime, (480, 320))
    menu = ui.debug_menu
    rect = ui.editor_rect((480, 320))
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: (rect.x+menu.padding+8, rect.y+48))
    event(ui, game, runtime, pygame.MOUSEWHEEL, x=0, y=-1)
    assert menu.text_scroll > 0 and menu._navigation_region == 'text'
