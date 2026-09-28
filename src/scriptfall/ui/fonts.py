"""System font roles; no operating-system font files are redistributed."""
import pygame


def ui_font(size=12):
    path = pygame.font.match_font('arial,dejavusans,liberationsans')
    font = pygame.font.Font(path, size) if path else programming_font(size)
    # Dense fixed UI rows need the visible ink to fit, including descenders.
    maximum = size - 1
    selected_size = size
    while font.render('Agyp_:;0', False, 'white').get_bounding_rect().height > maximum and selected_size > 8:
        selected_size -= 1
        font = pygame.font.Font(path, selected_size) if path else programming_font(selected_size)
    return font


def programming_font(size=12):
    # Menlo has a slashed zero and distinct I/l/1; Consolas serves Windows.
    for name in ('menlo', 'consolas', 'dejavusansmono', 'liberationmono', 'couriernew', 'monospace'):
        path = pygame.font.match_font(name)
        if path:
            font = pygame.font.Font(path, size)
            if len({metric[4] for metric in font.metrics('0O1lIWM.') if metric}) == 1:
                return font
    raise pygame.error('Install a monospace font such as DejaVu Sans Mono to use the editor')
