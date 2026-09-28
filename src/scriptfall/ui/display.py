"""One integer scale/letterbox transform for rendering and inverse pointer input."""
from dataclasses import dataclass
import pygame


@dataclass(frozen=True)
class DisplayTransform:
    logical: tuple[int, int]
    window: tuple[int, int]

    @property
    def scale(self):
        return max(1, min(self.window[0] // self.logical[0], self.window[1] // self.logical[1]))

    @property
    def rect(self):
        w, h = (value * self.scale for value in self.logical)
        return pygame.Rect((self.window[0] - w) // 2, (self.window[1] - h) // 2, w, h)

    def point(self, position):
        if not self.rect.collidepoint(position):
            return None
        return ((position[0] - self.rect.x) / self.scale, (position[1] - self.rect.y) / self.scale)

    def draw(self, canvas, window):
        window.fill((8, 9, 15))
        target = window.subsurface(self.rect.clip(window.get_rect()))
        if target.get_size() == self.rect.size:
            pygame.transform.scale(canvas, self.rect.size, target)
        else:
            window.blit(pygame.transform.scale(canvas, self.rect.size), self.rect)
