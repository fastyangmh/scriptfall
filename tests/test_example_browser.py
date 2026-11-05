"""Catalog/resource contracts and host-side example loading safety."""
import ast
import json
from pathlib import Path
import pygame
import pytest
from scriptfall.scripting.examples import ExampleCatalog, supported_file
from scriptfall.ui.editor import CodeEditor
from scriptfall.ui.example_browser import ExampleBrowser
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState
from scriptfall.game.simulation import Simulation
from tools.sync_examples import sync

ROOT = Path(__file__).resolve().parents[1]


def key(k, mod=0):
    return pygame.event.Event(pygame.KEYDOWN,key=k,mod=mod)


@pytest.fixture
def browser(tmp_path):
    path=tmp_path/'player.py'
    path.write_text('def update():\n    pass\n')
    b=ExampleBrowser(CodeEditor(path))
    b.bind(b.editor, object())
    b.select('01_basic_combat')
    return b


def test_catalog_correspondence_and_skill_requirements():
    from scriptfall.game.skills import SKILLS
    from scriptfall.game.classes import CLASSES
    source=ExampleCatalog(ROOT/'scripts/examples')
    packaged=ExampleCatalog()
    assert source.entries == packaged.entries
    assert len(source.entries)==52
    assert sync(check=True)==52
    assert {p.stem for p in (ROOT/'scripts/examples').glob('*.py')}==set(source.by_id)
    for e in source.entries:
        assert e.title and e.purpose and e.setup
        assert set(e.classes)<=set(CLASSES)
        assert set(e.skills)<=set(SKILLS)
        assert source.text(e.id)==packaged.text(e.id)
        if e.skills:
            assert e.intended_build_level >= max(SKILLS[s].unlock_level for s in e.skills)
        else:
            assert e.intended_build_level is None
    assert packaged.by_id['summoner_guard_starter'].minimum_level==1
    assert packaged.by_id['summoner_mixed_tactical'].minimum_level==3
    assert len(packaged.by_id['summoner_mixed_tactical'].skills)==4
    assert packaged.by_id['07_events'].kind=='snippet'
    assert packaged.by_id['08_full_bot'].kind=='standalone'
    assert packaged.by_id['warrior_build'].kind=='snippet'


@pytest.mark.parametrize('name',['../player.py','/tmp/player.py','a/b.py','catalog.py/../player.py'])
def test_resource_traversal_rejected(tmp_path,name):
    with pytest.raises(ValueError):supported_file(tmp_path,name)


def test_symlink_escape_rejected(tmp_path):
    outside=tmp_path/'outside.py';outside.write_text('raise AssertionError')
    directory=tmp_path/'examples';directory.mkdir()
    (directory/'valid.py').symlink_to(outside)
    with pytest.raises(ValueError):supported_file(directory,'valid.py')


def test_no_import_or_execution_on_enumeration_preview(tmp_path):
    rows=json.loads((ROOT/'scripts/examples/catalog.json').read_text())[:1]
    (tmp_path/'catalog.json').write_text(json.dumps(rows))
    payload="raise AssertionError('MUST NOT EXECUTE')\n"
    (tmp_path/rows[0]['resource']).write_text(payload)
    catalog=ExampleCatalog(tmp_path)
    assert catalog.search()[0].id==rows[0]['id']
    assert catalog.text(rows[0]['id'])==payload


def test_stable_selection_filters_and_preview_purity(browser):
    b=browser; before=(b.editor.text,b.editor.path.read_bytes(),list(b.editor._undo))
    b.search.text='combat';assert b.selected_id in {e.id for e in b.rows()}
    b.search.text='summoner';assert b.selected_id is not None
    b.rows();assert b.selected_id is None and not b.preview
    b.class_id='summoner';assert len(b.rows())==2
    b.select('summoner_mixed_tactical')
    b.category='Inventory/economy';b.rows();assert b.selected_id is None
    assert before==(b.editor.text,b.editor.path.read_bytes(),list(b.editor._undo))


def test_clean_load_explicit_confirmation_and_undo(browser):
    b=browser;before=b.editor.text;path=b.editor.path; resource=b.catalog.text(b.selected_id)
    b.request_load();assert b.editor.text==before
    assert b.choose('Load')
    assert b.editor.text==resource and b.editor.dirty
    assert b.editor.path==path and path.read_text()==before
    b.editor.handle(key(pygame.K_z,pygame.KMOD_CTRL))
    assert b.editor.text==before and not b.editor.dirty
    assert b.catalog.text('01_basic_combat')==resource


@pytest.mark.parametrize('choice',['Save','Discard','Cancel'])
def test_dirty_decisions(browser,choice):
    b=browser;disk=b.editor.path.read_text();b.editor.insert('# unsaved\n');old=b.editor.text
    b.request_load();assert not b.choose('Load')
    assert b.guard.menu.options==('Save','Discard','Cancel')
    loaded=b.choose(choice)
    assert loaded==(choice!='Cancel')
    assert b.editor.text==(old if choice=='Cancel' else b.catalog.text('01_basic_combat'))
    assert b.editor.path.read_text()==(old if choice=='Save' else disk)


@pytest.mark.parametrize('failure',['external','io'])
def test_save_failure_preserves_document_and_aborts(browser,monkeypatch,failure):
    b=browser;b.editor.insert('# unsaved\n');old=b.editor.text
    if failure=='external':b.editor.path.write_text('external\n')
    else:
        def fail():raise OSError('disk full')
        monkeypatch.setattr(b.editor,'save',fail)
    disk=b.editor.path.read_bytes();undo=list(b.editor._undo)
    b.request_load();b.choose('Load');assert not b.choose('Save')
    assert b.editor.text==old and b.editor.path.read_bytes()==disk and b.editor._undo==undo
    assert b.guard.action is not None
    b.choose('Cancel');assert b.pending is None


@pytest.mark.parametrize('change',['game','editor','path'])
def test_character_session_invalidation(browser,tmp_path,change):
    b=browser;b.editor.insert('# old');old=b.editor.text;b.request_load();b.choose('Load')
    editor=b.editor;game=b.context[2]
    if change=='game':game=object()
    elif change=='editor':
        p=tmp_path/'other.py';p.write_text('other');editor=CodeEditor(p)
    else:
        p=tmp_path/'other.py';p.write_text('other');editor.path=p
    b.bind(editor,game)
    assert not b.choose('Save') and b.pending is None
    assert b.editor.text==(old if change!='editor' else 'other')
    assert (tmp_path/'player.py').read_text()=='def update():\n    pass\n'


def test_search_input_and_load_do_not_run_save_or_change_game(tmp_path,monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER','dummy')
    pygame.display.init();pygame.font.init();pygame.display.set_mode((640,480))
    try:
        game=Simulation();ui=ProgrammingUI(tmp_path/'player.py');runtime=ScriptRuntime(ui.editor.path,game.logs.append,auto_start=False)
        before=(ui.editor.path.read_bytes(),game.ticks,game.player.x,game.player.y)
        ui.open_examples(game)
        for k in (pygame.K_F5,pygame.K_F6,pygame.K_F7,pygame.K_F8,pygame.K_F9,pygame.K_F10,pygame.K_i,pygame.K_q,pygame.K_s):
            assert ui.handle(key(k),runtime,game)
        ui.handle(pygame.event.Event(pygame.TEXTINPUT,text='summoner'),runtime,game)
        assert len(ui.browser.rows())==2
        ui.browser.select('summoner_guard_starter')
        surface=pygame.Surface((640,480));ui.draw(surface,game,runtime,pygame.font.Font(None,14),detached_layout=True)
        ui.browser.request_load();assert ui.browser.choose('Load')
        assert runtime.state==ScriptState.STOPPED and runtime._module is None
        assert before==(ui.editor.path.read_bytes(),game.ticks,game.player.x,game.player.y)
        assert not game.commands.pending()
    finally:pygame.quit()


def test_helpers_have_no_checkout_imports():
    for name in ('09_whirlwind_build','10_crit_ranger','11_fire_mage','12_frost_mage','14_salvage'):
        tree=ast.parse(ExampleCatalog().text(name))
        assert not any(isinstance(n,ast.ImportFrom) and (n.module or '').startswith('scripts.') for n in ast.walk(tree))


def test_window_browser_routing_and_close_invalidate_pending(tmp_path,monkeypatch):
    from scriptfall.ui.programming_window import ProgrammingWindow
    monkeypatch.setenv('SDL_VIDEODRIVER','dummy')
    pygame.display.init();pygame.font.init();pygame.display.set_mode((960,540))
    game=Simulation();ui=ProgrammingUI(tmp_path/'player.py');runtime=ScriptRuntime(ui.editor.path,game.logs.append,auto_start=False)
    shell=ProgrammingWindow(ui)
    try:
        assert shell.open(game)
        tabs, _ = ui.chrome_rects(shell.window.size, detached=True)
        click=pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=tabs['Examples'].center,window=shell.window)
        assert shell.route(click,runtime,game)=='programming'
        assert shell.panel=='Examples' and ui.examples_visible
        for k in (pygame.K_F4,pygame.K_F5,pygame.K_F6,pygame.K_F9,pygame.K_q,pygame.K_i):
            event=pygame.event.Event(pygame.KEYDOWN,key=k,mod=0,window=shell.window)
            assert shell.route(event,runtime,game)=='programming'
        assert runtime.state==ScriptState.STOPPED and ui.examples_visible
        event=pygame.event.Event(pygame.TEXTINPUT,text='summoner',window=shell.window)
        shell.route(event,runtime,game);assert len(ui.browser.rows())==2
        shell.draw(game,runtime,pygame.font.Font(None,14))
        ui.browser.select('summoner_guard_starter');ui.editor.insert('# dirty')
        ui.browser.request_load();ui.browser.choose('Load')
        old=ui.editor.text
        shell.route(pygame.event.Event(pygame.WINDOWCLOSE,window=shell.window),runtime,game)
        assert ui.browser.pending is None and ui.editor.text==old
        assert shell.open(game)
        assert ui.examples_visible and ui.editor.text==old
        shell.route(pygame.event.Event(pygame.WINDOWFOCUSLOST,window=shell.window),runtime,game)
        assert shell.route(event,runtime,game)=='consumed'
        assert ui.browser.search.text=='summoner'
        assert runtime.state==ScriptState.STOPPED
    finally:shell.shutdown();pygame.quit()


def test_matching_example_load_can_be_clean(browser):
    b=browser;b.editor.replace_buffer(b.catalog.text('01_basic_combat'));b.editor.save()
    b.request_load();assert b.choose('Load') and not b.editor.dirty


def test_confirmation_cancel_and_preflight_error_preserve_buffer(browser,monkeypatch):
    b=browser;old=b.editor.text;b.request_load();assert not b.choose('Cancel')
    assert old==b.editor.text and b.pending is None
    monkeypatch.setattr(b.catalog,'text',lambda _: 'x'*262145)
    with pytest.raises(ValueError):b.request_load()
    assert b.pending is None and b.editor.text==old
