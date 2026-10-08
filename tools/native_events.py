"""Cocoa event helpers for trusted acceptance payloads, with no controller hooks.

These are native injected events, not physical-keyboard or IME acceptance.
The payload builder embeds this module for frozen hosts without importing tools.
"""
import ctypes as C

objc = C.CDLL('/usr/lib/libobjc.A.dylib')
cg = C.CDLL('/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices')
objc.objc_getClass.argtypes = [C.c_char_p]
objc.objc_getClass.restype = C.c_void_p
objc.sel_registerName.argtypes = [C.c_char_p]
objc.sel_registerName.restype = C.c_void_p
cg.CGEventCreateKeyboardEvent.argtypes = [C.c_void_p, C.c_uint16, C.c_bool]
cg.CGEventCreateKeyboardEvent.restype = C.c_void_p
cg.CGEventKeyboardSetUnicodeString.argtypes = [C.c_void_p, C.c_ulong, C.POINTER(C.c_uint16)]
cg.CGEventSetFlags.argtypes = [C.c_void_p, C.c_ulonglong]
cg.CGEventSetType.argtypes = [C.c_void_p, C.c_uint32]
cg.CFRelease.argtypes = [C.c_void_p]


def send(obj, selector, args=(), types=(), result=C.c_void_p):
    function = C.CFUNCTYPE(result, C.c_void_p, C.c_void_p, *types)(('objc_msgSend', objc))
    return function(obj, objc.sel_registerName(selector.encode()), *args)


def native(text, keycode=0, flags=0):
    """Send a complete key press with explicit native modifier press/release."""
    app = send(objc.objc_getClass(b'NSApplication'), 'sharedApplication')
    modifiers = [(mask, code, device) for mask, code, device in
                 ((1 << 16, 57, 0), (1 << 17, 56, 2), (1 << 18, 59, 1),
                  (1 << 19, 58, 32), (1 << 20, 55, 8)) if flags & mask]
    effective_flags = flags | sum(device for _, _, device in modifiers)

    def dispatch(code, down, event_flags, modifier=False):
        event = cg.CGEventCreateKeyboardEvent(None, code, down)
        try:
            cg.CGEventSetFlags(event, event_flags)
            if modifier:
                cg.CGEventSetType(event, 12)  # flagsChanged, including release
            else:
                raw = text.encode('utf-16-le')
                buffer = (C.c_uint16 * (len(raw) // 2)).from_buffer_copy(raw)
                cg.CGEventKeyboardSetUnicodeString(event, len(buffer), buffer)
            ns = send(objc.objc_getClass(b'NSEvent'), 'eventWithCGEvent:', (event,), (C.c_void_p,))
            send(app, 'sendEvent:', (ns,), (C.c_void_p,), None)
        finally:
            cg.CFRelease(event)

    for _, code, _ in modifiers:
        dispatch(code, True, effective_flags, True)
    for down in (True, False):
        dispatch(keycode, down, effective_flags)
    for _, code, _ in reversed(modifiers):
        dispatch(code, False, 0, True)


def preserve_clipboard():
    """Capture all pasteboard item representations; return an exact restore hook.

    Data remains in memory and is never logged. Call before any clipboard action;
    unsupported representations fail before the clipboard is changed.
    """
    board = send(objc.objc_getClass(b'NSPasteboard'), 'generalPasteboard')
    items = send(board, 'pasteboardItems')
    snapshot = []
    for index in range(send(items, 'count', result=C.c_ulong)):
        item = send(items, 'objectAtIndex:', (index,), (C.c_ulong,))
        types = send(item, 'types')
        representations = []
        for kind_index in range(send(types, 'count', result=C.c_ulong)):
            kind = send(types, 'objectAtIndex:', (kind_index,), (C.c_ulong,))
            name = send(kind, 'UTF8String', result=C.c_char_p)
            data = send(item, 'dataForType:', (kind,), (C.c_void_p,))
            if not data or name is None:
                raise RuntimeError('Cannot preserve a native clipboard representation')
            length = send(data, 'length', result=C.c_ulong)
            contents = C.string_at(send(data, 'bytes'), length)
            representations.append((name, contents))
        snapshot.append(representations)

    def restore():
        restored = []
        for representations in snapshot:
            item = send(send(objc.objc_getClass(b'NSPasteboardItem'), 'alloc'), 'init')
            for name, contents in representations:
                kind = send(objc.objc_getClass(b'NSString'), 'stringWithUTF8String:', (name,), (C.c_char_p,))
                data = send(objc.objc_getClass(b'NSData'), 'dataWithBytes:length:',
                            (contents, len(contents)), (C.c_char_p, C.c_ulong))
                if not send(item, 'setData:forType:', (data, kind), (C.c_void_p, C.c_void_p), C.c_bool):
                    raise RuntimeError('Cannot restore a native clipboard representation')
            restored.append(item)
        try:
            pointers = (C.c_void_p * len(restored))(*restored)
            objects = send(objc.objc_getClass(b'NSArray'), 'arrayWithObjects:count:',
                           (pointers, len(restored)), (C.POINTER(C.c_void_p), C.c_ulong))
            send(board, 'clearContents', result=C.c_long)
            if restored and not send(board, 'writeObjects:', (objects,), (C.c_void_p,), C.c_bool):
                raise RuntimeError('Cannot restore the native clipboard')
        finally:
            for item in restored:
                send(item, 'release', result=None)
    return restore


from contextlib import contextmanager


@contextmanager
def preserved_clipboard():
    """Restore even when a launcher times out or terminates its child process."""
    restore = preserve_clipboard()
    try:
        yield
    finally:
        restore()
