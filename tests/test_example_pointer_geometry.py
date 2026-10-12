"""Examples pointer actions follow the text and rows actually painted."""
import pygame
import pytest

from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.fonts import programming_font
from scriptfall.ui.programming import ProgrammingUI


class TextTrace:
    """Read click targets from rendering, without assuming controller geometry."""
    def __init__(self, font):
        self.font = font
        self.images = {}
        self.drawn = []

    def __getattr__(self, name):
        return getattr(self.font, name)

    def render(self, text, *args, **kwargs):
        image = self.font.render(text, *args, **kwargs)
        self.images[id(image)] = (image, text)
        return image

    def canvas(self, size):
        trace = self

        class Surface(pygame.Surface):
            def blit(self, source, destination, *args, **kwargs):
                entry = trace.images.get(id(source))
                if entry:
                    x, y = destination[:2]
                    ox, oy = self.get_abs_offset()
                    trace.drawn.append((entry[1], (x+ox, y+oy)))
                return super().blit(source, destination, *args, **kwargs)

        return Surface(size)

    def point_on(self, label):
        text, (x, y) = next((text, position) for text, position in self.drawn if label in text)
        prefix = text[:text.index(label)]
        return (x+self.font.size(prefix)[0]+self.font.size(label)[0]/2,
                y+self.font.get_height()/2)


@pytest.fixture
def session(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((960, 720))
    path = tmp_path/'player.py'
    path.write_text('def update():\n    pass\n')
    game = Simulation(start='town')
    ui = ProgrammingUI(path, editor_visible=True)
    runtime = ScriptRuntime(path, game.logs.append, auto_start=False)
    yield ui, game, runtime
    runtime.stop()
    pygame.quit()


LAYOUTS = [(False, (640, 520)), (True, (480, 320)), (True, (960, 720))]


def click(ui, runtime, game, point, *, release=True):
    ui.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=point), runtime, game)
    if release:
        ui.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=point), runtime, game)


def render_examples(ui, game, runtime, detached, size):
    ui.detached = detached
    ui.layout_size = size
    trace = TextTrace(programming_font(14 if detached else 12))
    surface = trace.canvas(size)
    ui.draw(surface, game, runtime, trace, detached_layout=detached)
    return trace


@pytest.mark.parametrize('detached,size', LAYOUTS, ids=['embedded', 'compact', 'large'])
@pytest.mark.parametrize('preview', [False, True], ids=['catalog', 'preview'])
def test_clicking_drawn_back_never_opens_load_confirmation(session, detached, size, preview):
    ui, game, runtime = session
    ui.select_panel('Examples', game)
    if preview:
        ui.browser.select('01_basic_combat')
    before = (ui.editor.text, ui.editor.path.read_bytes(), runtime.state,
              game.snapshot(), game.rng.getstate())
    trace = render_examples(ui, game, runtime, detached, size)
    click(ui, runtime, game, trace.point_on('Back'))
    assert ui.browser.menu is None and ui.browser.pending is None
    assert ui.browser.guard.action is None
    assert ui.active_panel == ('Examples' if preview else 'Editor')
    assert not ui.browser.preview
    assert before == (ui.editor.text, ui.editor.path.read_bytes(), runtime.state,
                      game.snapshot(), game.rng.getstate())
    assert not game.commands.pending()


@pytest.mark.parametrize('detached,size', LAYOUTS, ids=['embedded', 'compact', 'large'])
def test_catalog_bottom_gutter_cannot_select_an_undrawn_example(session, detached, size):
    ui, game, runtime = session
    ui.select_panel('Examples', game)
    render_examples(ui, game, runtime, detached, size)
    browser = ui.browser
    last_bottom = browser.rect.y+96+browser.visible_rows*browser.row_height
    assert last_bottom < browser.rect.bottom
    assert len(browser.rows()) > browser.visible_rows
    click(ui, runtime, game, (browser.rect.x+20, last_bottom+1))
    assert not browser.preview and browser.selected_id is None
    assert browser.pending is None and not game.commands.pending()
    # The last fully visible row still opens the matching read-only preview.
    entry = browser.rows()[browser.visible_rows-1]
    click(ui, runtime, game, (browser.rect.x+20, last_bottom-browser.row_height/2))
    assert browser.preview and browser.selected_id == entry.id
    assert browser.pending is None and not game.commands.pending()


@pytest.mark.parametrize('detached,size', LAYOUTS, ids=['embedded', 'compact', 'large'])
def test_drawn_load_requires_its_own_press_and_keeps_buffer_unmodified(session, detached, size):
    ui, game, runtime = session
    ui.select_panel('Examples', game)
    ui.browser.select('01_basic_combat')
    before = (ui.editor.text, ui.editor.path.read_bytes(), runtime.state)
    trace = render_examples(ui, game, runtime, detached, size)
    point = trace.point_on('Load (Enter)')
    click(ui, runtime, game, point, release=False)
    assert ui.browser.menu is not None and ui.browser.pending is not None
    click(ui, runtime, game, point)  # Same physical press cannot confirm a load.
    assert ui.browser.menu is not None and ui.browser.pending is not None
    assert before == (ui.editor.text, ui.editor.path.read_bytes(), runtime.state)
    assert not game.commands.pending()
