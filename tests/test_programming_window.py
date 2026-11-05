"""Two-window routing and retention using real SDL windows and the real host."""
from dataclasses import replace
import pygame
import pytest
import scriptfall
from scriptfall.application import Application
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.mappers import Preferences
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.ui.programming_window import ProgrammingWindow, safe_geometry
from tests.support.controls import launch_session


def key(value, window=None, mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=value, window=window, mod=mod)


@pytest.fixture
def host(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init(); pygame.font.init(); pygame.display.set_mode((960,540))
    game = Simulation(); scriptfall.bind(game)
    ui = ProgrammingUI(tmp_path/'player.py')
    runtime = ScriptRuntime(ui.editor.path, game.logs.append, auto_start=False)
    shell = ProgrammingWindow(ui)
    shell.focused_id = shell.main.id
    yield shell, ui, game, runtime
    runtime.stop(); shell.shutdown(); pygame.quit()


def test_open_focus_close_reopen_preserves_editor_and_runtime(host):
    shell, ui, game, runtime = host
    assert shell.route(key(pygame.K_F4, shell.main), runtime, game) == 'consumed'
    assert shell.visible and shell.window.id != shell.main.id
    assert pygame.display.get_surface().get_size() == (960,540)
    assert ui.size == (480,270)
    ui.editor.anchor, ui.editor.cursor = 0, len(ui.editor.text)
    event = pygame.event.Event(pygame.TEXTINPUT, text='def update():\n    print("running")\n', window=shell.window)
    assert shell.route(event, runtime, game) == 'programming'
    shell.route(key(pygame.K_s, shell.window, pygame.KMOD_GUI), runtime, game)
    shell.route(key(pygame.K_F5, shell.window), runtime, game)
    runtime.update(game.ticks); assert runtime.state == ScriptState.RUNNING
    ui.editor.insert('# unsaved'); ui.editor.anchor = 3
    before = (ui.editor.text, ui.editor.cursor, ui.editor.anchor, list(ui.editor._undo), ui.editor.scroll)
    identity = shell.window.id
    shell.route(pygame.event.Event(pygame.WINDOWCLOSE, window=shell.window), runtime, game)
    assert not shell.visible and runtime.state == ScriptState.RUNNING
    assert shell.open(game)
    assert shell.window.id == identity
    assert (ui.editor.text, ui.editor.cursor, ui.editor.anchor, ui.editor._undo, ui.editor.scroll) == before
    assert ui.editor.dirty
    shell.route(key(pygame.K_z, shell.window, pygame.KMOD_GUI), runtime, game)
    shell.route(key(pygame.K_z, shell.window, pygame.KMOD_GUI | pygame.KMOD_SHIFT), runtime, game)
    assert ui.editor.text == before[0]
    assert shell.open(game) and shell.visible  # F4 focuses; never toggles closed.
    assert not ui.simulation_paused


def test_focus_keyboard_mouse_and_text_are_isolated(host):
    shell, ui, game, runtime = host; shell.open(game)
    original = ui.editor.text
    assert shell.route(key(pygame.K_1, shell.window), runtime, game) == 'programming'
    assert not game.commands.pending()
    assert shell.route(key(pygame.K_w, shell.main), runtime, game) == 'consumed'
    shell.route(pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=shell.main), runtime, game)
    assert shell.game_focused and not ui.captures_keyboard
    assert shell.route(key(pygame.K_w, shell.main), runtime, game) == 'game'
    assert shell.route(pygame.event.Event(pygame.TEXTINPUT, text='leak', window=shell.window), runtime, game) == 'consumed'
    assert ui.editor.text == original
    # Even a mouse event addressed to another/hidden window never reaches game click routing.
    assert shell.route(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,pos=(5,5),window=shell.window), runtime, game) == 'consumed'
    shell.route(pygame.event.Event(pygame.WINDOWFOCUSLOST,window=shell.main), runtime, game)
    assert not shell.game_focused
    assert shell.route(key(pygame.K_1, shell.main), runtime, game) == 'consumed'


def test_text_input_follows_focus_panels_hide_reopen(host, monkeypatch):
    shell, ui, game, runtime = host; calls=[]
    monkeypatch.setattr(pygame.key,'start_text_input',lambda: calls.append('start'))
    monkeypatch.setattr(pygame.key,'stop_text_input',lambda: calls.append('stop'))
    shell.open(game); assert calls[-1]=='start'
    shell.select('API'); ui.sync_text_input(); assert calls[-1]=='stop'
    shell.select('Editor'); ui.sync_text_input(); assert calls[-1]=='start'
    shell.close(); assert calls[-1]=='stop'
    shell.open(game); assert calls[-1]=='start'
    shell.route(pygame.event.Event(pygame.WINDOWFOCUSLOST,window=shell.window),runtime,game)
    assert calls[-1]=='stop'


@pytest.mark.parametrize('panel', ['Editor','Console','API','Events'])
def test_tabs_draw_and_consume_all_programming_input(host, panel):
    shell, ui, game, runtime = host; shell.open(game,panel=panel)
    assert shell.route(key(pygame.K_1,shell.window),runtime,game)=='programming'
    assert not game.commands.pending()
    shell.draw(game,runtime,pygame.font.SysFont('monospace',14))
    assert shell.render_ms >= 0
    assert shell.window.get_surface().get_size()==shell.window.size
    shell.window.size=(740,480); shell.redraw=True
    shell.draw(game,runtime,pygame.font.SysFont('monospace',14))
    assert pygame.display.get_surface().get_size()==(960,540)


def test_native_window_failure_falls_back_without_losing_editor(host,monkeypatch):
    shell, ui, game, runtime=host
    ui.editor.insert('# retained')
    before=ui.editor.text
    def fail(*a,**k): raise pygame.error('no secondary windows')
    monkeypatch.setattr(pygame,'Window',fail)
    assert not shell.open(game)
    assert shell.fallback and not ui.detached and ui.editor_visible
    assert ui.editor.text==before and 'embedded' in game.logs[-1]
    assert ui.size==(640,520)


def test_shutdown_preserves_embedded_panes_after_secondary_window_failure(host, tmp_path, monkeypatch):
    shell, ui, game, runtime = host
    database = tmp_path / 'embedded.db'
    app = Application.open(database)

    def unavailable(*args, **kwargs):
        raise pygame.error('no secondary window')

    monkeypatch.setattr(pygame, 'Window', unavailable)
    try:
        assert not shell.open(game, app)
        ui.select_panel('Console', game)
        shell.shutdown(app)
    finally:
        app.close()

    restored = Application.open(database)
    try:
        assert not restored.preferences.editor_visible
        assert restored.preferences.console_visible
    finally:
        restored.close()


def test_shutdown_releases_window_when_preferences_fail(host, monkeypatch):
    shell, ui, game, runtime = host
    assert shell.open(game)
    native = shell.window

    def fail(application):
        raise RuntimeError('preferences failed')

    with monkeypatch.context() as patch:
        patch.setattr(shell, 'remember', fail)
        with pytest.raises(RuntimeError, match='preferences failed'):
            shell.shutdown()

    assert not shell.visible and shell.window is None and not ui.focused
    with pytest.raises(pygame.error):
        native.get_surface()


def test_rejected_panel_selection_retains_visible_and_saved_tab(host, tmp_path):
    shell, ui, game, runtime = host
    app = Application.open(tmp_path / 'tabs.db')
    try:
        assert shell.open(game, app, 'Events')
        with pytest.raises(ValueError, match='Unknown programming panel'):
            shell.select('invalid')
        assert shell.panel == ui.active_panel == 'Events'
        shell.remember(app)
        assert app.preferences.programming_panel == 'Events'
    finally:
        app.close()


def test_quit_routes_primary_close_but_secondary_close_only_hides(host):
    shell,ui,game,runtime=host; shell.open(game)
    assert shell.route(pygame.event.Event(pygame.WINDOWCLOSE,window=shell.window),runtime,game)=='consumed'
    assert shell.route(pygame.event.Event(pygame.WINDOWCLOSE,window=shell.main),runtime,game)=='quit'
    assert shell.route(pygame.event.Event(pygame.QUIT),runtime,game)=='quit'


def test_preferences_round_trip_with_current_schema(host,tmp_path):
    shell,ui,game,runtime=host
    app=Application.open(tmp_path/'save.db')
    shell.open(game,app,panel='Events'); shell.window.size=(800,500); shell.remember(app)
    shell.close(app); app.close()
    app=Application.open(tmp_path/'save.db')
    assert not app.preferences.editor_visible
    assert app.preferences.programming_panel=='Events'
    assert (app.preferences.programming_width,app.preferences.programming_height)==(800,500)
    from sqlalchemy import text
    with app.database.engine.connect() as connection:
        from scriptfall.persistence.migrations import CURRENT_VERSION
        assert connection.execute(text('SELECT max(version) FROM schema_version')).scalar()==CURRENT_VERSION
    app.close()


@pytest.mark.parametrize('changes', [dict(programming_width=1),dict(programming_height=True),dict(programming_x='bad'),dict(programming_panel='bad')])
def test_invalid_window_settings_refused(tmp_path,changes):
    app=Application.open(tmp_path/'save.db')
    with pytest.raises(PersistenceError):
        app.repository.save(replace(app.capture(),preferences=replace(app.preferences,**changes)))
    app.database.close()


def test_offscreen_and_negative_monitor_geometry():
    bounds=[pygame.Rect(0,30,1920,1050),pygame.Rect(-1920,0,1920,1080)]
    prefs=replace(Preferences(),programming_x=-1700,programming_y=100)
    assert safe_geometry(prefs,bounds)[1]==(-1700,100)
    offscreen=replace(prefs,programming_x=9000,programming_y=9000)
    size,pos=safe_geometry(offscreen,bounds)
    assert bounds[0].contains(pygame.Rect(pos,size))
    assert safe_geometry(offscreen,[])[1]==pygame.WINDOWPOS_UNDEFINED
    size,pos=safe_geometry(Preferences(),bounds,pygame.Rect(10,100,960,540))
    assert pos[0]>=982 or pos[0]+size[0]<=-2


def test_host_continues_ticks_suppresses_held_keys_and_closes_both(tmp_path,monkeypatch):
    from scriptfall.ui import app
    monkeypatch.setenv('SDL_VIDEODRIVER','dummy')
    game=Simulation(); monkeypatch.setattr(app,'Simulation',lambda *a,**k:game)
    shells=[]; original=ProgrammingWindow
    def make(*a,**k):
        shell=original(*a,**k); shell.focused_id=shell.main.id; shells.append(shell); return shell
    monkeypatch.setattr(app,'ProgrammingWindow',make)
    class Clock:
        def tick(self,fps): return 100
    class Held:
        def __getitem__(self,key): return key==pygame.K_UP
    monkeypatch.setattr(pygame.time,'Clock',Clock)
    monkeypatch.setattr(pygame.key,'get_pressed',Held)
    frames=0; positions=[]; ticks=[]
    def events():
        nonlocal frames
        frames+=1; shell=shells[0]
        if frames==1:return [key(pygame.K_F4,shell.main)]
        if frames==2:return [key(pygame.K_1,shell.window)]
        if frames==3:return [pygame.event.Event(pygame.WINDOWCLOSE,window=shell.window),pygame.event.Event(pygame.WINDOWFOCUSGAINED,window=shell.main)]
        if frames==4:return [pygame.event.Event(pygame.KEYUP,key=pygame.K_UP,window=shell.main),key(pygame.K_UP,shell.main)]
        return [pygame.event.Event(pygame.WINDOWCLOSE,window=shell.main)]
    monkeypatch.setattr(pygame.event,'get',events)
    monkeypatch.setattr(pygame.display,'flip',lambda:(positions.append(game.snapshot().player.position),ticks.append(game.ticks)))
    monkeypatch.setattr('sys.argv',['scriptfall','--training','--script',str(tmp_path/'player.py'),'--frames','10','--no-audio'])
    launch_session(tmp_path)
    assert ticks[0]>0 and ticks[1]>ticks[0]
    assert positions[0]==positions[1]
    assert positions[2]==positions[1]  # no phantom movement on refocus
    assert positions[3][1]<positions[2][1]
    assert shells[0].window is None and not pygame.display.get_init()


def test_focusing_reopening_restores_only_minimized_windows(host):
    shell, ui, game, runtime = host
    shell.open(game)
    class WindowProxy:
        def __init__(self, window):
            self.window = window
            self.restore_calls = 0
        def __getattr__(self, name):
            return getattr(self.window, name)
        def restore(self):
            self.restore_calls += 1
            return self.window.restore()
    proxy = WindowProxy(shell.window)
    shell.window = proxy
    size = proxy.size
    shell.open(game)
    assert proxy.restore_calls == 0 and proxy.size == size
    shell.close()
    shell.open(game)
    assert proxy.restore_calls == 0 and proxy.size == size
    shell.route(pygame.event.Event(pygame.WINDOWMINIMIZED, window=proxy), runtime, game)
    shell.open(game)
    assert proxy.restore_calls == 1 and not shell.minimized


def test_evade_key_is_owned_by_focused_window(host):
    shell,ui,game,runtime=host;shell.open(game)
    assert shell.route(key(pygame.K_c,shell.window),runtime,game)=='programming'
    assert shell.route(key(pygame.K_c,shell.main),runtime,game)=='consumed'
    assert not game.commands.pending() and game.evade.charges==2
    shell.route(pygame.event.Event(pygame.WINDOWFOCUSGAINED,window=shell.main),runtime,game)
    assert shell.route(key(pygame.K_c,shell.main),runtime,game)=='game'
