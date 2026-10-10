"""System font roles; no operating-system font files are redistributed."""
from functools import lru_cache
import pygame

UI_FONTS = ('arial', 'segoeui', 'helvetica', 'dejavusans', 'liberationsans', 'sans')
CODE_FONTS = ('menlo', 'consolas', 'dejavusansmono', 'liberationmono', 'couriernew', 'monospace')
UNICODE_FONTS = ('arialunicode', 'notosanscjk', 'notosanscjksc', 'microsoftyahei',
                 'hiraginosansgb', 'hiraginosans', 'pingfang', 'songti')


@lru_cache(maxsize=4096)
def _glyph_signature(font, character):
    surface = font.render(character, True, 'white')
    bounds = surface.get_bounding_rect()
    return bounds.size, pygame.image.tobytes(surface.subsurface(bounds), 'RGBA')


@lru_cache(maxsize=4096)
def glyph_supported(font, character):
    """Reject the rendered missing glyph even when SDL reports valid metrics."""
    if character.isspace():
        return True
    try:
        if font.metrics(character)[0] is None:
            return False
        signature = _glyph_signature(font, character)
        if not signature[0][0] or not signature[0][1]:
            return False
        # Noncharacters have no assigned glyph; their rendered replacement is a
        # better coverage check than metrics, which can describe that replacement.
        return all(signature != _glyph_signature(font, missing)
                   for missing in ('\uffff', '\U0010ffff'))
    except (ValueError, pygame.error):
        return False


def menu_font_candidates():
    """Yield installed fonts only; loading failures are handled by the caller."""
    seen = set()
    for name in (*UNICODE_FONTS, *sorted(pygame.font.get_fonts())):
        path = pygame.font.match_font(name)
        if path and path not in seen:
            seen.add(path)
            yield path


def resolve_menu_font(base, text):
    """Choose one font for measurement and rendering, or identify missing glyphs."""
    characters = frozenset(character for character in text if not character.isspace())
    missing = frozenset(character for character in characters if not glyph_supported(base, character))
    if not missing:
        return base, None, missing
    selected, selected_path = base, None
    for path in menu_font_candidates():
        try:
            font = pygame.font.Font(path, max(8, base.get_height()-2))
            unavailable = frozenset(character for character in characters if not glyph_supported(font, character))
        except (OSError, ValueError, pygame.error):
            continue
        if len(unavailable) < len(missing):
            selected, selected_path, missing = font, path, unavailable
            if not missing:
                break
    return selected, selected_path, missing


def readable_menu_text(text, missing):
    return ''.join(f'[U+{ord(character):04X}]' if character in missing else character for character in text)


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


def preset_name_font(size=12):
    """Use an installed broad-coverage font for Unicode preset labels."""
    for name in ('arialunicode', 'notosanscjk', 'notosanscjksc', 'microsoftyahei',
                 'hiraginosansgb', 'songti'):
        path = pygame.font.match_font(name)
        if path:
            font = pygame.font.Font(path, size)
            while size > 8 and font.render('Agyp防禦', False, 'white').get_bounding_rect().height > 11:
                size -= 1
                font = pygame.font.Font(path, size)
            return font
    return ui_font(size)
