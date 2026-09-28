"""System font roles; no operating-system font files are redistributed."""
import pygame

UI_FONTS = ('arial', 'segoeui', 'helvetica', 'dejavusans', 'liberationsans', 'sans')
CODE_FONTS = ('menlo', 'consolas', 'dejavusansmono', 'liberationmono', 'couriernew', 'monospace')


def _system_font(size, *, monospace=False):
    preferred = CODE_FONTS if monospace else UI_FONTS
    installed = sorted(pygame.font.get_fonts())
    # Prefer remaining sans families for UI; inspect actual advances for code.
    if not monospace:
        installed.sort(key=lambda name: 'sans' not in name)
    seen = set()
    for name in (*preferred, *installed):
        path = pygame.font.match_font(name)
        if not path or path in seen:
            continue
        seen.add(path)
        try:
            font = pygame.font.Font(path, size)
        except (OSError, pygame.error):
            continue
        if monospace:
            metrics = font.metrics('0O1lIWM._[]{}()=;:')
            if any(metric is None for metric in metrics) or len({metric[4] for metric in metrics}) != 1:
                continue
        return font, path
    role = 'monospace' if monospace else 'UI'
    raise pygame.error(f'Install a readable system {role} font to use Scriptfall')


def ui_font(size=12):
    font, path = _system_font(size)
    # Dense fixed UI rows need the visible ink to fit, including descenders.
    maximum = size - 1
    selected_size = size
    while font.render('Agyp_:;0', False, 'white').get_bounding_rect().height > maximum and selected_size > 8:
        selected_size -= 1
        font = pygame.font.Font(path, selected_size)
    return font


def programming_font(size=12):
    # Menlo has a slashed zero and distinct I/l/1; Consolas serves Windows.
    return _system_font(size, monospace=True)[0]
