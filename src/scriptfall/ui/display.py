"""Fitted nearest-neighbor presentation and matching pointer coordinates."""
from dataclasses import dataclass
import pygame


GAME_WINDOW_BASE = (640, 360)
DEFAULT_UI_SCALE = 2


def game_window_size(ui_scale=DEFAULT_UI_SCALE):
    """Keep persisted scales 1–3; scale 2 opens the default 1280×720 window.

    This is a window-size preference, independent of the logical canvas pixel
    ratio. Fitted nearest-neighbor rendering preserves hard pixel edges.
    """
    if type(ui_scale) is not int or ui_scale not in (1, 2, 3):
        raise ValueError('window scale must be 1, 2 or 3')
    return tuple(value * ui_scale for value in GAME_WINDOW_BASE)


@dataclass(frozen=True)
class DisplayTransform:
    logical: tuple[int, int]
    window: tuple[int, int]

    @property
    def scale(self):
        return min(self.window[0] / self.logical[0], self.window[1] / self.logical[1])

    @property
    def rect(self):
        w, h = (max(1, int(value * self.scale)) for value in self.logical)
        return pygame.Rect((self.window[0] - w) // 2, (self.window[1] - h) // 2, w, h)

    def point(self, position):
        rect = self.rect
        if not rect.collidepoint(position):
            return None
        # Pixel rounding can give the two axes slightly different fitted scales.
        return ((position[0] - rect.x) * self.logical[0] / rect.width,
                (position[1] - rect.y) * self.logical[1] / rect.height)

    def draw(self, canvas, window, *, text_canvas=False):
        window.fill((8, 9, 15))
        # Downsampling the full-resolution gem editor with nearest-neighbour
        # drops entire single-pixel letter strokes at the 640×360 window size.
        if text_canvas and self.scale < 1:
            window.blit(pygame.transform.smoothscale(canvas, self.rect.size), self.rect)
        else:
            pygame.transform.scale(canvas, self.rect.size, window.subsurface(self.rect))
