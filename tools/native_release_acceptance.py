"""Final native packaged title/Continue, clipboard and persistence acceptance.
Uses only isolated build/v010-acceptance/clean-data.
Run from the project root after building the stable app.
"""
import ctypes as C
import json, os
from pathlib import Path
import sqlite3, subprocess, time
root=Path.cwd(); bundle=root/'dist/Scriptfall-macOS-0.1.0/Scriptfall.app'; exe=bundle/'Contents/MacOS/Scriptfall'
data=root/'build/v010-acceptance/clean-data'; assert not data.exists(), 'Use a fresh isolated acceptance directory'; data.mkdir(parents=True)
env=dict(os.environ);env['SCRIPTFALL_NATIVE_HELPER']=str(root/'tools/native_editor_acceptance.py')
for name in ('PYTHONPATH','VIRTUAL_ENV','SCRIPTFALL_USER_DATA'):env.pop(name,None)
def launch(*args):subprocess.run([str(exe),'--user-data',str(data),'--no-audio',*args],cwd=data,env=env,check=True,timeout=60)
launch('--frames','3'); assert 'Title ready; 0 saved characters' in (data/'logs/scriptfall.log').read_text()
launch('--new','--auto','--frames','2')
with sqlite3.connect(data/'scriptfall.db') as db:identity=db.execute('SELECT id FROM characters').fetchone()[0]
script=data/'scripts'/identity/'player.py';starter=script.read_bytes()
controller = (root/'tools/native_clipboard_acceptance.py').read_text()
controller = controller.replace("native('q', 12)\n        for event in real_get():\n            panel.handle(event, runtime, game)\n        assert panel.editor.text == 'q'", "for character in 'enemy = world.nearest_enemy()':\n            native(character)\n            for event in real_get():\n                panel.handle(event, runtime, game)\n        assert panel.editor.text == 'enemy = world.nearest_enemy()'\n        results['native_python_typing'] = True")
controller = controller.replace("results['normal_typing'] = True\n        shortcut(panel, 'z', 6)", "results['normal_typing'] = True\n        for _ in 'enemy = world.nearest_enemy()':\n            shortcut(panel, 'z', 6)")
assert "results['native_python_typing']" in controller
script.write_text(controller)
# A native title launch. Post only Return from the separate host process.
p=subprocess.Popen([str(exe),'--user-data',str(data),'--no-audio','--frames','400'],cwd=data,env=env)
cg=C.CDLL('/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices')
cg.CGEventCreateKeyboardEvent.argtypes=[C.c_void_p,C.c_uint16,C.c_bool];cg.CGEventCreateKeyboardEvent.restype=C.c_void_p
cg.CGEventPostToPid.argtypes=[C.c_int,C.c_void_p];cg.CFRelease.argtypes=[C.c_void_p]
for i in range(10):
 time.sleep(.5)
 if p.poll() is not None:break
 for down in (True,False):
  event=cg.CGEventCreateKeyboardEvent(None,36,down);cg.CGEventPostToPid(p.pid,event);cg.CFRelease(event)
 if script.with_suffix('.json').exists():break
p.wait(timeout=30)
if not script.with_suffix('.json').exists():
 print('External title Return did not reach target; running direct Continue acceptance.')
 launch('--play','--auto','--frames','65')
 native_title=False
else:native_title=True
assert native_title, 'Native title Continue acceptance did not pass'
evidence=json.loads(script.with_suffix('.json').read_text());assert evidence['normal_typing'] and evidence['external_paste'] and evidence['version']=='0.1.0'
saved=script.read_bytes();launch('--frames','3');launch('--play','--editor','--no-auto','--frames','3');assert script.read_bytes()==saved
with sqlite3.connect(data/'scriptfall.db') as db:assert db.execute('SELECT id FROM characters').fetchone()[0]==identity
assert not list(bundle.rglob('*.db'))
evidence.update(fresh_title=True,new_character=True,starter_script=bool(starter),fresh_process_continue=True,saved_script_byte_preserved=True,title_continue_native=native_title,continue_via_developer_shortcut=not native_title,user_data_outside_bundle=True)
(root/'docs/v010-clean-clipboard.json').write_text(json.dumps(evidence,indent=2)+'\n')
print({k:v for k,v in evidence.items() if k!='native_keys'})
