"""Integer enlargement and fitted downscaling with matching pointer coordinates."""
from dataclasses import dataclass
import pygame


@dataclass(frozen=True)
class DisplayTransform:
    logical: tuple[int, int]
    window: tuple[int, int]

    @property
    def scale(self):
        fit = min(self.window[0] / self.logical[0], self.window[1] / self.logical[1])
        return int(fit) if fit >= 1 else fit

    @property
    def rect(self):
        w, h = (max(1, int(value * self.scale)) for value in self.logical)
        return pygame.Rect((self.window[0] - w) // 2, (self.window[1] - h) // 2, w, h)

    def point(self, position):
        rect = self.rect
        if not rect.collidepoint(position):
            return None
        # Integer rounding can give the two axes slightly different downscales.
        return ((position[0] - rect.x) * self.logical[0] / rect.width,
                (position[1] - rect.y) * self.logical[1] / rect.height)

    def draw(self, canvas, window):
        window.fill((8, 9, 15))
        pygame.transform.scale(canvas, self.rect.size, window.subsurface(self.rect))
