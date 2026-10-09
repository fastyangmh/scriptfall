"""Exercise a real native frozen executable from an empty foreign directory.

The public controller posts the ordinary host Quit event on completion. This
test does not mutate combat rules or accelerate time; allow several minutes.
"""
import argparse
from contextlib import closing
import json
import platform
import shutil
from pathlib import Path
import sqlite3
import subprocess
import tempfile
from time import perf_counter
from tools.source_identity import validate_candidate, candidate_identity


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); executable=args.executable.resolve()
    bundle=executable.parents[2]
    metadata=validate_candidate(bundle)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise FileExistsError(f'Refusing to overwrite packaged receipt: {args.output}')
    artifacts = args.output.with_name(args.output.stem + '-artifacts')
    artifacts.mkdir(exist_ok=False)
    with args.output.open('x') as receipt:
        receipt.write(json.dumps(dict(status='running', candidate_identity=metadata['candidate_identity'],
            source_identity=metadata['source_identity'])) + '\n')
    try:
        exercise(executable, args.output, metadata, artifacts)
    except BaseException as error:
        failure=dict(status='failed', error=f'{type(error).__name__}: {error}', artifacts=str(artifacts),
            candidate_identity=metadata['candidate_identity'], source_identity=metadata['source_identity'])
        args.output.write_text(json.dumps(failure, indent=2) + '\n')
        raise
    print(args.output)


def exercise(executable, output, metadata, artifacts):
    with tempfile.TemporaryDirectory(prefix='scriptfall-frozen-') as directory:
        root=Path(directory)
        try:
            # Read the example from the built bundle, never from the checkout.
            bundle=executable.parents[2]
            example=bundle/'Contents/Resources/scriptfall/resources/examples/08_full_bot.py'
            source=example.read_text().replace('RUN_LIMIT = 3','RUN_LIMIT = 1')
            source+='''\nimport pygame, sys, json\nfrom pathlib import Path\nPath(__file__).with_name('native-host.json').write_text(json.dumps(dict(frozen=bool(getattr(sys, 'frozen', False)), driver=pygame.display.get_driver(), platform=sys.platform, executable=sys.executable, python=sys.version)))\n_release_update = update\ndef update():\n    if world.completed_runs >= 1:\n        if not world.in_town():\n            world.exit_dungeon()\n            return\n        if player.skill_rank('arcane_flow') == 0:\n            player.learn_skill('arcane_flow')\n            return\n        if player.skill_rank('arcane_flow') == 1:\n            player.upgrade_skill('arcane_flow')\n            return\n        if player.skill_slots()[3] != 'arcane_flow':\n            player.equip_skill('arcane_flow', 3)\n            return\n        pygame.event.post(pygame.event.Event(pygame.QUIT))\n        return\n    _release_update()\n'''
            import os
            environment=dict(os.environ)
            for name in ('PYTHONPATH','VIRTUAL_ENV','SCRIPTFALL_USER_DATA'):
                environment.pop(name,None)
            start=perf_counter()
            launches = []
            def launch(*arguments):
                number = len(launches) + 1
                command = [str(executable), '--user-data', str(root/'data'), *arguments]
                launches.append(command)
                prefix = artifacts / f'launch-{number:02}'
                prefix.with_suffix('.json').write_text(json.dumps(dict(command=command, cwd=str(root)), indent=2)+'\n')
                try:
                    result=subprocess.run(command, cwd=root, env=environment, timeout=360,
                        capture_output=True, text=True)
                except subprocess.TimeoutExpired as error:
                    for name, value in (('stdout', error.stdout), ('stderr', error.stderr)):
                        if isinstance(value, bytes): value = value.decode('utf-8', errors='replace')
                        prefix.with_suffix('.' + name + '.txt').write_text(value or '')
                    raise
                prefix.with_suffix('.stdout.txt').write_text(result.stdout)
                prefix.with_suffix('.stderr.txt').write_text(result.stderr)
                assert result.returncode==0,(result.returncode,result.stdout,result.stderr)
                return result
            launch('--frames','3')
            assert 'Title ready; 0 saved characters' in (root/'data/logs/scriptfall.log').read_text()
            launch('--new','--class','mage','--frames','1')
            with closing(sqlite3.connect(root/'data/scriptfall.db')) as database:
                identity=database.execute('SELECT id FROM characters').fetchone()[0]
            script=root/'data/scripts'/identity/'player.py'
            assert script.is_file()
            script.write_text(source)
            result=launch('--play','--auto','--frames','16000')
            assert result.returncode==0,(result.returncode,result.stdout,result.stderr)
            native = json.loads(script.with_name('native-host.json').read_text())
            if native.get('frozen') is not True:
                raise ValueError(f'Expected frozen candidate host: {native}')
            if platform.system() == 'Darwin' and (native.get('driver') != 'cocoa' or native.get('platform') != 'darwin'):
                raise ValueError(f'Expected native Cocoa candidate host: {native}')
            shutil.copy2(script.with_name('native-host.json'), artifacts / 'native-host.json')
            with closing(sqlite3.connect(root/'data/scriptfall.db')) as database:
                character=database.execute('SELECT name,class_id,level,completed_runs FROM characters').fetchone()
                items=database.execute('SELECT count(*) FROM item_instances').fetchone()[0]
                assert database.execute('PRAGMA quick_check').fetchone()[0]=='ok'
                assert not database.execute('PRAGMA foreign_key_check').fetchall()
            assert character[1]=='mage' and character[3]>=1 and items>0,character
            assert script.read_text()==source
            with closing(sqlite3.connect(root/'data/scriptfall.db')) as database:
                def snapshot():
                    return {table:sorted(database.execute(f'SELECT * FROM {table}').fetchall(),key=repr)
                        for table in ('item_instances','item_affixes','inventory_slots','equipment_slots',
                                      'dungeon_runs','material_balances','legendary_unlocks','settings')}
                before=snapshot()
                build=database.execute('SELECT skill_build_json FROM characters WHERE id=?',(identity,)).fetchone()[0]
                build_state=json.loads(build)
                assert build_state['ranks']['arcane_flow']==2, build_state
                assert len(build_state['slots'])==4 and build_state['slots'][3]=='arcane_flow', build_state
            launch('--frames','3')
            assert 'Title ready; 1 saved characters' in (root/'data/logs/scriptfall.log').read_text()
            # --play uses the same active-character load as Continue. Title selection
            # itself is covered separately by release_smoke's native event harness.
            launch('--play','--frames','120')
            with closing(sqlite3.connect(root/'data/scriptfall.db')) as database:
                assert database.execute('SELECT id FROM characters').fetchone()[0]==identity
                assert database.execute('SELECT name,class_id,level,completed_runs FROM characters').fetchone()==character
                assert database.execute('SELECT skill_build_json FROM characters WHERE id=?',(identity,)).fetchone()[0]==build
                after=snapshot()
                for table in before:
                    assert after[table]==before[table],(table,before[table],after[table])
            assert script.read_text()==source
            log=(root/'data/logs/scriptfall.log').read_text()
            assert 'Host failure' not in log and 'Save load failed' not in log
            if candidate_identity(bundle) != metadata['candidate_identity']:
                raise ValueError('Candidate changed during packaged smoke')
            output.write_text(json.dumps(dict(status='passed',native_host=native,artifacts=str(artifacts),
                candidate_identity=metadata['candidate_identity'],
                source_identity=metadata['source_identity'],executable=str(executable),wall_seconds=perf_counter()-start,
                character=character,owned_items=items,foreign_working_directory=True,checkout_environment_removed=True,
                normal_quit=True,character_script=True,title_before_and_after=True,
                fresh_process_continue=True,continue_via_developer_shortcut=True,
                persistent_rows_unchanged=True,active_passive_build_fresh_process_preserved=True,skill_build=json.loads(build),logs=log),indent=2)+'\n')
        finally:
            shutil.copytree(root, artifacts / 'foreign-install', dirs_exist_ok=True)



if __name__=='__main__':main()
