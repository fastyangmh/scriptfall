"""Run native two-window acceptance in source or a frozen macOS application.

Creates isolated saves through the normal New Character flow, then enters through
Continue using a Quartz Return key. The trusted controller exercises the actual
host event router; it never dispatches editor input directly.
"""
from scriptfall.persistence.migrations import CURRENT_VERSION
import argparse
import ctypes as C
from contextlib import contextmanager
import json
from itertools import product
import os
from pathlib import Path
import sqlite3
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter, sleep
import traceback

from tools.native_payload import controller_source

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def acceptance_workspace(output_dir, label, class_id):
    """Retain isolated logs, controller state and screenshots before failure cleanup."""
    with tempfile.TemporaryDirectory(prefix='scriptfall-programming-') as directory:
        root = Path(directory)
        try:
            yield root
        except BaseException as error:
            if isinstance(error, subprocess.TimeoutExpired):
                for name, value in (('stdout', error.stdout), ('stderr', error.stderr)):
                    text = value.decode('utf-8', errors='replace') if isinstance(value, bytes) else value or ''
                    (root/f'timeout.{name}.log').write_text(text)
            failure = Path(tempfile.mkdtemp(prefix=f'programming-{label}-{class_id}-failure-',
                                           dir=output_dir))
            shutil.copytree(root, failure, dirs_exist_ok=True)
            (failure/'failure.txt').write_text(traceback.format_exc())
            print(f'Acceptance failure evidence: {failure}', file=sys.stderr, flush=True)
            raise


def continue_key(pid):
    from tools.native_events import send, objc, cg
    cg.CGPreflightPostEventAccess.restype = C.c_bool
    if not cg.CGPreflightPostEventAccess():
        raise RuntimeError('Existing Quartz event-posting permission is required for this acceptance harness')
    application = send(objc.objc_getClass(b'NSRunningApplication'),
                       'runningApplicationWithProcessIdentifier:', (pid,), (C.c_int,))
    assert send(application, 'activateWithOptions:', (2,), (C.c_ulong,), C.c_bool)
    sleep(.2)
    # Give the Cocoa title window native key status, as an ordinary title-bar click.
    # NSRunningApplication activation alone can leave a source Python window non-key.
    cg.CGWindowListCopyWindowInfo.argtypes = [C.c_uint32, C.c_uint32]
    cg.CGWindowListCopyWindowInfo.restype = C.c_void_p
    windows = cg.CGWindowListCopyWindowInfo(1, 0)
    def value(dictionary, key):
        string = send(objc.objc_getClass(b'NSString'), 'stringWithUTF8String:', (key.encode(),), (C.c_char_p,))
        return send(dictionary, 'objectForKey:', (string,), (C.c_void_p,))
    class Point(C.Structure):
        _fields_ = [('x', C.c_double), ('y', C.c_double)]
    cg.CGEventCreateMouseEvent.argtypes = [C.c_void_p, C.c_uint32, Point, C.c_uint32]
    cg.CGEventCreateMouseEvent.restype = C.c_void_p
    cg.CGEventPost.argtypes = [C.c_uint32, C.c_void_p]
    try:
        for index in range(send(windows, 'count', result=C.c_ulong)):
            window = send(windows, 'objectAtIndex:', (index,), (C.c_ulong,))
            owner = send(value(window, 'kCGWindowOwnerPID'), 'intValue', result=C.c_int)
            layer = send(value(window, 'kCGWindowLayer'), 'intValue', result=C.c_int)
            if owner == pid and layer == 0:
                bounds = value(window, 'kCGWindowBounds')
                x, y, width = [send(value(bounds, key), 'doubleValue', result=C.c_double) for key in ('X', 'Y', 'Width')]
                for kind in (1, 2):
                    event = cg.CGEventCreateMouseEvent(None, kind, Point(x+width/2, y+12), 0)
                    cg.CGEventPost(0, event); cg.CFRelease(event); sleep(.05)
                break
    finally:
        cg.CFRelease(windows)
    cg.CGEventPost.argtypes = [C.c_uint32, C.c_void_p]
    cg.CGEventSetFlags.argtypes = [C.c_void_p, C.c_ulonglong]
    cg.CGEventPostToPid.argtypes = [C.c_int, C.c_void_p]
    for down in (True, False):
        event = cg.CGEventCreateKeyboardEvent(None, 36, down)
        cg.CGEventSetFlags(event, 0)
        cg.CGEventPostToPid(pid, event)
        cg.CFRelease(event)
        sleep(.02)


def _run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path)
    parser.add_argument('--label', default='native')
    parser.add_argument('--fixture-level', type=int, choices=range(1,41), default=20,
                        help='Declared initialized level when using a content controller')
    parser.add_argument('--class', dest='class_id')
    parser.add_argument('--exit-choice', choices=('Save', 'Discard'), nargs='+', default=['Save', 'Discard'],
                        help='Run distinct dirty-close decisions, each preceded by Cancel')
    parser.add_argument('--controller', type=Path)
    parser.add_argument('--completed-trial-fixture', type=int, default=0, choices=range(15), help='Declared isolated completed history for finite Trial selection')
    parser.add_argument('--output-dir', type=Path, default=ROOT/'build/validation')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    classes = [args.class_id] if args.class_id else ['warrior', 'ranger', 'mage', 'rogue', 'martial_artist']
    for class_id, exit_choice in product(classes, args.exit_choice):
        label = f'{args.label}-{exit_choice.lower()}'
        with acceptance_workspace(args.output_dir, label, class_id) as root:
            env = dict(os.environ, SCRIPTFALL_CONTENT_FIXTURE_LEVEL=str(args.fixture_level))
            env['SCRIPTFALL_NATIVE_EXIT_CHOICE'] = exit_choice
            env['SCRIPTFALL_PROGRAMMING_CONTROLLER'] = str(ROOT/'tools/native_programming_controller.py')
            env.pop('SDL_VIDEODRIVER', None)
            command = [str(args.executable.resolve())] if args.executable else [str(ROOT/'.venv/bin/python'), '-m', 'scriptfall']
            if args.executable:
                for name in ('PYTHONPATH', 'VIRTUAL_ENV', 'SCRIPTFALL_USER_DATA'):
                    env.pop(name, None)
            cwd = root if args.executable else ROOT
            common = ['--user-data', str(root/'data'), '--no-audio', '--scale', '2']
            initial = subprocess.run(command + common + ['--new', '--class', class_id, '--auto', '--frames', '1'],
                                     cwd=cwd, env=env, capture_output=True, text=True, timeout=20)
            (root/'initial.stdout.log').write_text(initial.stdout)
            (root/'initial.stderr.log').write_text(initial.stderr)
            assert initial.returncode == 0, initial.stderr
            with sqlite3.connect(root/'data/scriptfall.db') as db:
                identity = db.execute('SELECT id FROM characters').fetchone()[0]
            if args.controller:
                from scriptfall.application import Application
                from scriptfall.game.progression import XP_TABLE
                application = Application.open(root/'data/scriptfall.db',log=lambda _:None)
                application.simulation.grant_xp(sum(XP_TABLE[:args.fixture_level-1]), 'declared native content fixture')
                application.close()
                if args.completed_trial_fixture:
                    from dataclasses import replace
                    from uuid import uuid4
                    from scriptfall.persistence.mappers import RunRecord, now
                    application = Application.open(root/'data/scriptfall.db',log=lambda _:None)
                    state = application.capture()
                    stamp=now()
                    history=tuple(RunRecord(str(uuid4()),n+1,123,class_id,stamp,stamp,True,True,
                        tier=7,level_at_start=args.fixture_level,level_at_completion=args.fixture_level,
                        challenge=n) for n in range(args.completed_trial_fixture+1))
                    application.repository.save(replace(state,runs=history,entered_runs=len(history),completed_runs=len(history)))
                    application.database.close()
            script = root/'data/scripts'/identity/'player.py'
            script.write_text(controller_source(args.controller or ROOT/'tools/native_programming_controller.py'))
            log = root/'data/logs/scriptfall.log'
            start = perf_counter()
            process = subprocess.Popen(command + common + ['--frames', '1200' if args.completed_trial_fixture else '600'], cwd=cwd, env=env,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            stdout = stderr = ''
            captured = False
            try:
                deadline = perf_counter() + 10
                while 'Title ready; 1 saved characters' not in log.read_text():
                    if process.poll() is not None or perf_counter() > deadline:
                        raise RuntimeError('Continue title did not appear')
                    sleep(.05)
                started = script.with_name('acceptance-started.json')
                for attempt in range(5):
                    continue_key(process.pid)
                    deadline = perf_counter() + .75
                    while not started.exists() and process.poll() is None and perf_counter() < deadline:
                        sleep(.05)
                    if started.exists():
                        break
                stdout, stderr = process.communicate(timeout=40)
                captured = True
            finally:
                if not captured:
                    if process.poll() is None:
                        process.terminate()
                    try:
                        stdout, stderr = process.communicate(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        stdout, stderr = process.communicate(timeout=5)
                (root/'controller.stdout.log').write_text(stdout)
                (root/'controller.stderr.log').write_text(stderr)
            output = script.with_name('acceptance.json')
            if process.returncode or not output.is_file() or 'Host failure' in log.read_text():
                raise RuntimeError(f'Acceptance failed for {class_id}:\n{stdout}\n{stderr}\n{log.read_text()}')
            facts = json.loads(output.read_text())
            assert facts.get('native_main_close') and facts.get('main_close_cancel_preserves_dirty')
            assert facts.get('close_decision') == exit_choice and facts.get('close_final_frame') == 212
            assert facts.get('close_disk_matches_decision')
            facts.update(wall_seconds=perf_counter()-start, actual_continue_screen=True,
                         foreign_working_directory=bool(args.executable), checkout_environment_removed=bool(args.executable))
            with sqlite3.connect(root/'data/scriptfall.db') as db:
                settings = {key: json.loads(value) for key, value in db.execute('SELECT key,value_json FROM settings')}
                assert settings['programming_panel'] == 'Editor'
                assert (settings['programming_width'], settings['programming_height']) == (800, 500)
                assert db.execute('SELECT version FROM schema_version').fetchone()[0] == CURRENT_VERSION
                assert db.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
            facts['saved_preferences_current_schema_clean_quit'] = True
            if args.controller:
                application = Application.open(root/'data/scriptfall.db',log=lambda _:None)
                assert list(application.simulation.skills.slots) == facts['content_build']['slots']
                assert application.simulation.skills.ranks == facts['content_build']['ranks']
                assert application.simulation.skills.skill_points == facts['content_build']['points']
                application.close()
                facts['content_build_reload'] = True
                (args.output_dir/f'programming-{label}-{class_id}-build.png').write_bytes(script.with_name('build.png').read_bytes())
            if facts.get('phase3_fixture'):
                for name in ('dense-3','dense-4'):
                    (args.output_dir/f'programming-{label}-{class_id}-{name}.png').write_bytes(script.with_name(name+'.png').read_bytes())
            if facts.get('phase2_fixture'):
                for name in ('mauler', 'cantor', 'haste'):
                    (args.output_dir/f'programming-{label}-{class_id}-{name}.png').write_bytes(script.with_name(name+'.png').read_bytes())
                # A new application process must load the actual saved character.
                continuation = subprocess.run(command + common + ['--auto', '--frames', '1'],
                    cwd=cwd, env=env, capture_output=True, text=True, timeout=20)
                assert continuation.returncode == 0, continuation.stderr
                application = Application.open(root/'data/scriptfall.db', log=lambda _:None)
                restored = application.simulation
                assert restored.world.kind == 'town' and not restored.ai.brains
                assert not restored.snapshot().hazards
                assert not any(e.monster_id in ('crypt_mauler', 'ember_cantor') for e in restored.enemies)
                assert list(restored.skills.slots) == facts['content_build']['slots']
                assert restored.skills.ranks == facts['content_build']['ranks']
                application.close()
                facts['phase2_fresh_process_town_continuation'] = True
            for name in ('game', 'programming', 'programming-editor'):
                (args.output_dir/f'programming-{label}-{class_id}-{name}.png').write_bytes(script.with_name(name+'.png').read_bytes())
            target = args.output_dir/f'programming-{label}-{class_id}.json'
            target.write_text(json.dumps(facts, indent=2)+'\n')
            print(target, flush=True)


def main():
    import sys
    if '--help' in sys.argv or '-h' in sys.argv:
        return _run()
    from tools.native_events import preserved_clipboard
    with preserved_clipboard():
        _run()


if __name__ == '__main__':
    main()
