"""Real persistent host exits and editor decisions after another session deletes a character."""
import sys
import pygame
import pytest

from scriptfall.application import Application
from scriptfall.diagnostics import configure_logging
from scriptfall.paths import UserPaths
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.ui import app as host
from scriptfall.ui.release import Menu


def tap(key, mod=0):
    return [pygame.event.Event(pygame.KEYDOWN, key=key, mod=mod),
            pygame.event.Event(pygame.KEYUP, key=key)]


def delete_elsewhere(paths, identity):
    db = Database(paths.database, lambda _: None)
    try:
        SaveRepository(db).delete_character(identity)
    finally:
        db.close()


def run_host(monkeypatch, paths, schedule, *, remaining=False):
    """Use actual Application/open/save/close with isolated DB and deterministic SDL events."""
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    other = None
    if remaining:
        other_app = Application.open(paths.database, new=True, class_id='ranger', name='Other', log=lambda _: None)
        other = other_app.state.character_id
        other_app.simulation.economy.wallet.gain(120)
        other_app.close()
    created = Application.open(paths.database, new=True, class_id='mage', name='Removed', log=lambda _: None)
    identity = created.state.character_id
    created.close()
    script = paths.prepare_script(identity)
    script.write_text('def update():\n    pass\n')
    original_bytes = script.read_bytes()
    opened, shells, rendered, menus, attempts = [], [], [], [], []
    real_open = Application.open
    real_window = host.ProgrammingWindow
    real_draw = Menu.draw
    real_save = SaveRepository.save

    def open_app(*a, **kw):
        value = real_open(*a, **kw)
        opened.append(value)
        return value

    def window(*a, **kw):
        value = real_window(*a, **kw)
        if value.main:
            value.focused_id = value.main.id
        shells.append(value)
        return value

    def save(repository, state, **kwargs):
        attempts.append(state.character_id)
        return real_save(repository, state, **kwargs)

    def draw(menu, surface, font):
        menus.append((menu.title, menu.options, menu.lines))
        return real_draw(menu, surface, font)

    batches = iter(schedule)
    def events():
        item = next(batches, [])
        return item(opened[0], shells[0], identity) if callable(item) else item

    class Clock:
        def tick(self, fps):
            return 100

    monkeypatch.setattr(Application, 'open', open_app)
    monkeypatch.setattr(SaveRepository, 'save', save)
    monkeypatch.setattr(host, 'ProgrammingWindow', window)
    monkeypatch.setattr(Menu, 'draw', draw)
    monkeypatch.setattr(pygame.time, 'Clock', Clock)
    monkeypatch.setattr(pygame.event, 'get', events)
    monkeypatch.setattr(pygame.display, 'flip', lambda: rendered.append(opened[0].simulation.snapshot()))
    monkeypatch.setattr(sys, 'argv', ['scriptfall', '--play', '--no-audio', '--user-data', str(paths.root),
        '--frames', str(len(schedule))])
    result = host._launch(paths, configure_logging(paths))
    db = Database(paths.database, lambda _: None)
    try:
        repo = SaveRepository(db)
        rows = repo.characters()
        if other:
            other_state = repo.load(other)
            assert other_state.class_id == 'ranger' and other_state.gold == 120
        assert all(row[0] != identity for row in rows) if opened[0].invalidated else any(row[0] == identity for row in rows)
    finally:
        db.close()
    return dict(result=result, application=opened[0], shell=shells[0], frames=rendered,
                menus=menus, attempts=attempts, script=script, original_bytes=original_bytes, rows=rows)


@pytest.mark.parametrize('remaining', [False, True])
@pytest.mark.parametrize('exit_action', ['Quit', 'Return to Title'])
@pytest.mark.parametrize('choice', ['clean', 'Save', 'Discard', 'Cancel', 'save_failure'])
def test_removed_session_real_host_exit_decisions(monkeypatch, tmp_path, remaining, exit_action, choice):
    paths = UserPaths(tmp_path)
    checkpoints = []
    def request(application, shell, identity):
        if choice != 'clean':
            shell.ui.editor.insert('# retained unsaved change\n')
        delete_elsewhere(paths, identity)
        # Detect through the ordinary save boundary before opening Pause.
        assert not application.save()
        checkpoints.append(application.simulation.ticks)
        if choice == 'save_failure':
            def fail(*a, **kw):
                raise OSError('controlled script I/O failure')
            monkeypatch.setattr(shell.ui.editor, 'save', fail)
        if exit_action == 'Quit':
            return [pygame.event.Event(pygame.QUIT)]
        # The invalid-session Pause menu offers Programming / Return to Title / Quit.
        return [*tap(pygame.K_ESCAPE), *tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]

    decision = []
    if choice in ('Save', 'save_failure'):
        decision = tap(pygame.K_RETURN)
    elif choice == 'Discard':
        decision = [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]
    elif choice == 'Cancel':
        decision = tap(pygame.K_ESCAPE)
    schedule = [request, decision]
    if choice in ('Cancel', 'save_failure'):
        schedule += [tap(pygame.K_ESCAPE) if choice == 'save_failure' else [],
                     [*tap(pygame.K_F5), *tap(pygame.K_F8), *tap(pygame.K_UP), *tap(pygame.K_SPACE)], []]
    else:
        schedule += [[], []]  # frame guard is beyond the expected real exit
    r = run_host(monkeypatch, paths, schedule, remaining=remaining)
    assert r['application'].invalidated and not r['application'].pending_save
    assert len(r['rows']) == int(remaining)
    assert all(frame.tick == checkpoints[0] for frame in r['frames'])
    assert len(r['attempts']) == 1  # detection only; close/exit never retry a removed identity
    assert not any('Previous save retained' in title for title, _, _ in r['menus'])
    editor = r['shell'].ui.editor
    if choice in ('Cancel', 'save_failure'):
        assert not r['result'] and len(r['frames']) == len(schedule)
        assert editor.dirty and editor.text.startswith('# retained unsaved change')
        assert r['script'].read_bytes() == r['original_bytes']
        if choice == 'save_failure':
            assert any(title == 'Script save failed; buffer retained' for title, _, _ in r['menus'])
    else:
        assert r['result'] == (exit_action == 'Return to Title')
        assert len(r['frames']) == (1 if choice == 'clean' else 2)
        if choice == 'Save':
            assert not editor.dirty and r['script'].read_text() == editor.text
        else:
            assert r['script'].read_bytes() == r['original_bytes']


@pytest.mark.parametrize('remaining', [False, True])
def test_quit_itself_detects_removal_and_exits_without_retry(monkeypatch, tmp_path, remaining):
    paths = UserPaths(tmp_path)
    def request(application, shell, identity):
        delete_elsewhere(paths, identity)
        return [pygame.event.Event(pygame.QUIT)]
    r = run_host(monkeypatch, paths, [request, [], []], remaining=remaining)
    assert len(r['frames']) == 1 and not r['result']
    assert r['application'].invalidated and len(r['attempts']) == 1


@pytest.mark.parametrize('remaining', [False, True])
def test_normal_pause_return_to_title_detects_removal(monkeypatch, tmp_path, remaining):
    paths = UserPaths(tmp_path)
    def request(application, shell, identity):
        delete_elsewhere(paths, identity)
        # Use the normal Pause menu before the host knows this session is gone.
        return [*tap(pygame.K_ESCAPE),
                *(event for _ in range(7) for event in tap(pygame.K_DOWN)),
                *tap(pygame.K_RETURN)]
    r = run_host(monkeypatch, paths, [request, [], []], remaining=remaining)
    assert r['result'] and len(r['frames']) == 1
    assert r['application'].invalidated and len(r['attempts']) == 1


@pytest.mark.parametrize('recover_choice', ['Save', 'Discard'])
def test_script_io_failure_retains_buffer_then_can_complete_exit(monkeypatch, tmp_path, recover_choice):
    paths = UserPaths(tmp_path)
    original_save = []
    def request(application, shell, identity):
        shell.ui.editor.insert('# changed\n')
        original_save.append(shell.ui.editor.save)
        def fail(*a, **kw):
            raise OSError('controlled script I/O failure')
        monkeypatch.setattr(shell.ui.editor, 'save', fail)
        delete_elsewhere(paths, identity)
        return [pygame.event.Event(pygame.QUIT)]
    def recover(application, shell, identity):
        assert shell.ui.editor.dirty
        monkeypatch.setattr(shell.ui.editor, 'save', original_save[0])
        return ([*tap(pygame.K_DOWN)] if recover_choice == 'Discard' else []) + tap(pygame.K_RETURN)
    r = run_host(monkeypatch, paths, [request, tap(pygame.K_RETURN), recover, []])
    assert len(r['frames']) == 3 and r['application'].invalidated
    assert any(title == 'Script save failed; buffer retained' for title, _, _ in r['menus'])
    assert r['script'].read_bytes() == (r['original_bytes'] if recover_choice == 'Discard'
                                      else r['shell'].ui.editor.text.encode())


def test_transient_save_failure_keeps_exit_gate_then_recovers(monkeypatch, tmp_path):
    paths = UserPaths(tmp_path)
    def request(application, shell, identity):
        original = application.repository.save
        def fail_once(state, **kwargs):
            application.repository.save = original
            raise PersistenceError('controlled temporary write error')
        application.repository.save = fail_once
        return [pygame.event.Event(pygame.QUIT)]
    r = run_host(monkeypatch, paths, [request, [pygame.event.Event(pygame.QUIT)], []])
    assert len(r['frames']) == 2 and not r['application'].invalidated
    assert any('Previous save retained' in title for title, _, _ in r['menus'])
    assert len(r['rows']) == 1 and r['script'].read_bytes() == r['original_bytes']
