"""Exercise a real native frozen executable from an empty foreign directory.

The public controller posts the ordinary host Quit event on completion. This
test does not mutate combat rules or accelerate time; allow several minutes.
"""
import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
from time import perf_counter


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); executable=args.executable.resolve()
    with tempfile.TemporaryDirectory(prefix='scriptfall-frozen-') as directory:
        root=Path(directory)
        # Read the example from the built bundle, never from the checkout.
        bundle=executable.parents[2]
        example=bundle/'Contents/Resources/scriptfall/resources/examples/08_full_bot.py'
        source=example.read_text().replace('RUN_LIMIT = 3','RUN_LIMIT = 1')
        source+='''\nimport pygame\n_release_update = update\ndef update():\n    if world.completed_runs >= 1:\n        if not world.in_town():\n            world.exit_dungeon()\n            return\n        if player.skill_rank('arcane_flow') == 0:\n            player.learn_skill('arcane_flow')\n            return\n        if player.skill_rank('arcane_flow') == 1:\n            player.upgrade_skill('arcane_flow')\n            return\n        if player.skill_slots()[3] != 'arcane_flow':\n            player.equip_skill('arcane_flow', 3)\n            return\n        pygame.event.post(pygame.event.Event(pygame.QUIT))\n        return\n    _release_update()\n'''
        import os
        environment=dict(os.environ)
        for name in ('PYTHONPATH','VIRTUAL_ENV','SCRIPTFALL_USER_DATA'):
            environment.pop(name,None)
        start=perf_counter()
        def launch(*arguments):
            result=subprocess.run([str(executable),'--user-data',str(root/'data'),*arguments],
                cwd=root,env=environment,timeout=360,capture_output=True,text=True)
            assert result.returncode==0,(result.returncode,result.stdout,result.stderr)
            return result
        launch('--frames','3')
        assert 'Title ready; 0 saved characters' in (root/'data/logs/scriptfall.log').read_text()
        launch('--new','--class','mage','--frames','1')
        with sqlite3.connect(root/'data/scriptfall.db') as database:
            identity=database.execute('SELECT id FROM characters').fetchone()[0]
        script=root/'data/scripts'/identity/'player.py'
        assert script.is_file()
        script.write_text(source)
        result=launch('--play','--auto','--frames','16000')
        assert result.returncode==0,(result.returncode,result.stdout,result.stderr)
        with sqlite3.connect(root/'data/scriptfall.db') as database:
            character=database.execute('SELECT name,class_id,level,completed_runs FROM characters').fetchone()
            items=database.execute('SELECT count(*) FROM item_instances').fetchone()[0]
            assert database.execute('PRAGMA quick_check').fetchone()[0]=='ok'
            assert not database.execute('PRAGMA foreign_key_check').fetchall()
        assert character[1]=='mage' and character[3]>=1 and items>0,character
        assert script.read_text()==source
        with sqlite3.connect(root/'data/scriptfall.db') as database:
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
        with sqlite3.connect(root/'data/scriptfall.db') as database:
            assert database.execute('SELECT id FROM characters').fetchone()[0]==identity
            assert database.execute('SELECT name,class_id,level,completed_runs FROM characters').fetchone()==character
            assert database.execute('SELECT skill_build_json FROM characters WHERE id=?',(identity,)).fetchone()[0]==build
            after=snapshot()
            for table in before:
                assert after[table]==before[table],(table,before[table],after[table])
        assert script.read_text()==source
        log=(root/'data/logs/scriptfall.log').read_text()
        assert 'Host failure' not in log and 'Save load failed' not in log
        args.output.write_text(json.dumps(dict(executable=str(executable),wall_seconds=perf_counter()-start,
            character=character,owned_items=items,foreign_working_directory=True,checkout_environment_removed=True,
            normal_quit=True,character_script=True,title_before_and_after=True,
            fresh_process_continue=True,continue_via_developer_shortcut=True,
            persistent_rows_unchanged=True,active_passive_build_fresh_process_preserved=True,skill_build=json.loads(build),logs=log),indent=2)+'\n')
    print(args.output)


if __name__=='__main__':main()
