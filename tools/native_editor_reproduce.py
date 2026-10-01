"""Reproduce the historical title/Continue/F4 text-input regression on macOS.
Run on an unfixed checkout. Native Cocoa events enter letters/punctuation and
editing keys; the captured buffer and SDL events distinguish the failure.
Uses an isolated generated character, never personal data.
"""
import ctypes as C, json, pygame
objc=C.CDLL('/usr/lib/libobjc.A.dylib'); cg=C.CDLL('/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices')
objc.objc_getClass.argtypes=[C.c_char_p]; objc.objc_getClass.restype=C.c_void_p
objc.sel_registerName.argtypes=[C.c_char_p]; objc.sel_registerName.restype=C.c_void_p

def send(obj, selector, args=(), types=(), result=C.c_void_p):
    fn=C.CFUNCTYPE(result,C.c_void_p,C.c_void_p,*types)(('objc_msgSend',objc))
    return fn(obj,objc.sel_registerName(selector.encode()),*args)
cg.CGEventCreateKeyboardEvent.argtypes=[C.c_void_p,C.c_uint16,C.c_bool]; cg.CGEventCreateKeyboardEvent.restype=C.c_void_p
cg.CGEventKeyboardSetUnicodeString.argtypes=[C.c_void_p,C.c_ulong,C.POINTER(C.c_uint16)]
cg.CFRelease.argtypes=[C.c_void_p]

def native(text, keycode=0):
    app=send(objc.objc_getClass(b'NSApplication'),'sharedApplication')
    for down in (True,False):
        event=cg.CGEventCreateKeyboardEvent(None,keycode,down)
        raw=text.encode('utf-16-le'); buf=(C.c_uint16*(len(raw)//2)).from_buffer_copy(raw)
        cg.CGEventKeyboardSetUnicodeString(event,len(buf),buf)
        ns=send(objc.objc_getClass(b'NSEvent'),'eventWithCGEvent:',(event,),(C.c_void_p,))
        send(app,'sendEvent:',(ns,),(C.c_void_p,),None)
        cg.CFRelease(event)

import sys, tempfile
from pathlib import Path
from scriptfall.ui import app
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.application import Application
root=Path(tempfile.mkdtemp(prefix='scriptfall-editor-reproduction-'))
a=Application.open(root/'scriptfall.db',log=lambda _:None); a.close()
real_init=ProgrammingUI.__init__; real_get=pygame.event.get
panels=[]; frame=0; seen=[]
def init(self,*a,**kw):
    real_init(self,*a,**kw); panels.append(self)
ProgrammingUI.__init__=init
snippet="enemy = world.nearest_enemy()\n\nif enemy:\n    player.attack(enemy)"
def events():
    global frame
    if not panels:
        native('\r',36)
    else:
        frame+=1
        if frame==2: native('',118)
        if frame==5:
            for ch in snippet:
                native('\r' if ch=='\n' else ch,36 if ch=='\n' else 0)
            for ch in 'aA1 _=+*/%.,:;\'\"()[]{}<>!#\\': native(ch)
            native('',51); native('',117); native('',123); native('',124)
        if frame==10:
            result={'driver':pygame.display.get_driver(),'attempted':snippet,'buffer':panels[0].editor.text,'events':seen}
            Path('build/validation').mkdir(parents=True, exist_ok=True)
            Path('build/validation/editor-reproduction.json').write_text(json.dumps(result,indent=2)+'\n')
            return [pygame.event.Event(pygame.QUIT)]
    result=real_get()
    if panels: seen.extend({'type':pygame.event.event_name(e.type),'text':getattr(e,'text',None),'key':getattr(e,'key',None)} for e in result)
    return result
pygame.event.get=events
sys.argv=['scriptfall','--user-data',str(root),'--no-audio','--frames','40']
app.main()
print('Reproduction recorded',panels[0].editor.text[:100])
