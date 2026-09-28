import ctypes as _C, atexit as _exit
_carbon=_C.CDLL('/System/Library/Frameworks/Carbon.framework/Carbon')
_cf=_C.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
_carbon.TISCopyCurrentKeyboardInputSource.restype=_C.c_void_p
_carbon.TISCopyCurrentASCIICapableKeyboardInputSource.restype=_C.c_void_p
_carbon.TISSelectInputSource.argtypes=[_C.c_void_p]
_cf.CFRelease.argtypes=[_C.c_void_p]
_original=_carbon.TISCopyCurrentKeyboardInputSource()
_latin=_carbon.TISCopyCurrentASCIICapableKeyboardInputSource()
def _restore_input():
    if _original:
        _carbon.TISSelectInputSource(_original)
        _cf.CFRelease(_original)
    if _latin: _cf.CFRelease(_latin)
_exit.register(_restore_input)
assert _latin and _carbon.TISSelectInputSource(_latin)==0
