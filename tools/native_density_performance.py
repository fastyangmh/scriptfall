"""Source/frozen dense-frame probe without native keyboard automation overhead."""
from dataclasses import replace
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from scriptfall.application import Application
from tools.density_soak import initialized_state
from tools.density_scenarios import strategy, THEMES

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable',type=Path)
    parser.add_argument('--tier',type=int,choices=(10,),help='Paired normal-tier density probe; default is Trial 15')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();results=[]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    for theme in THEMES:
        for mode in ('closed','idle_editor'):
            with TemporaryDirectory(prefix='scriptfall-density-native-perf-') as directory:
                directory=Path(directory);data=directory/'data';data.mkdir()
                app=Application.open(data/'scriptfall.db',new=True,log=lambda _:None)
                state=initialized_state(app,name='warrior_defensive',trial=10 if args.tier else 15)
                # Unequip retaliation so the legal defensive hold retains threats.
                state=replace(state,gem_board=None,skill_slots=tuple('war_cry' if s=='retaliatory_guard' else s for s in state.skill_slots))
                app.repository.save(state);app.database.close()
                public=directory/'strategy.py';public.write_text(strategy('warrior_defensive',args.tier or 7,0 if args.tier else 15,theme,123).replace("'retaliatory_guard'","'war_cry'"))
                controller=directory/'controller.py';controller.write_text((ROOT/'tools/native_density_performance_controller.py').read_text())
                output=directory/'receipt.json'
                environment=dict(os.environ,SCRIPTFALL_DENSITY_STRATEGY=str(public),SCRIPTFALL_DENSITY_RESULT=str(output))
                environment.pop('SDL_VIDEODRIVER',None)
                command=[str(args.executable.resolve())] if args.executable else [sys.executable,'-m','scriptfall']
                if args.executable:
                    for key in ('PYTHONPATH','VIRTUAL_ENV','SCRIPTFALL_USER_DATA'):environment.pop(key,None)
                command+=['--user-data',str(data),'--script',str(controller),'--auto','--frames','300','--no-audio','--scale','2']
                if mode=='idle_editor':command.append('--editor')
                result=subprocess.run(command,cwd=directory if args.executable else ROOT,env=environment,capture_output=True,text=True,timeout=20)
                assert result.returncode==0,(result.stdout,result.stderr)
                receipt=json.loads(output.read_text());receipt.update(theme=theme,mode=mode,tier=args.tier or 7,trial=0 if args.tier else 15,windowed=True,scale=2,frames=300)
                assert receipt['placed'] and receipt['peak_visible']>=3 and receipt['dense_frames']>=150 and not receipt['script_errors'],receipt
                results.append(receipt);print(theme,mode,receipt['frame'],flush=True)
                args.output.write_text(json.dumps(dict(results=results,host_load=os.getloadavg(),
                    limitation='300-frame declared room probe per theme/mode; actual public strategy, no clear claim'),indent=2)+'\n')


if __name__=='__main__':main()
