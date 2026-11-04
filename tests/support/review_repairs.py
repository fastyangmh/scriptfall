"""Reusable setup and drivers for review repairs tests."""
import pygame
import pytest
from scriptfall.ui.fonts import ui_font


@pytest.fixture
def font():
    pygame.font.init()
    yield ui_font(14)
    pygame.font.quit()


class RecordingFont:
    """Retain text identities for assertions against actual blit geometry."""
    def __init__(self, font):
        self.font = font
        self.texts = {}

    def render(self, text, *args):
        image = self.font.render(text, *args)
        self.texts[id(image)] = (image, text)
        return image

    def size(self, text):
        return self.font.size(text)

    def get_linesize(self):
        return self.font.get_linesize()


class RecordingSurface(pygame.Surface):
    def __init__(self, font):
        super().__init__((480, 270))
        self.font = font
        self.labels = []

    def blit(self, image, position, *args, **kwargs):
        if id(image) in self.font.texts:
            self.labels.append((self.font.texts[id(image)][1], pygame.Rect(position, image.get_size())))
        return super().blit(image, position, *args, **kwargs)
