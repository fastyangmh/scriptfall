"""Cached package assets; importing simulation never imports this module."""
from dataclasses import dataclass
from pathlib import Path
import json
import pygame
from scriptfall.paths import resource_path

ASSET_ROOT = resource_path('assets')


class AssetError(RuntimeError):
    pass


@dataclass(frozen=True)
class AnimationClip:
    frames: tuple[int, ...]
    fps: float
    loop: bool = True

    def frame(self, ticks: int) -> int:
        index = max(0, int(ticks * self.fps / 60))
        return self.frames[index % len(self.frames) if self.loop else min(index, len(self.frames) - 1)]


class Assets:
    def __init__(self, root: Path = ASSET_ROOT):
        self.root = root
        try:
            self.manifest = json.loads((root / 'manifest.json').read_text())
        except (OSError, ValueError) as error:
            raise AssetError(f'Scriptfall asset manifest unavailable: {root}') from error
        self.images, self.frames, self.sounds = {}, {}, {}
        self.clips = {name: AnimationClip(tuple(data['frames']), data['fps'], data['loop'])
                      for name, data in self.manifest['clips'].items()}

    def path(self, category, name):
        try:
            path = (self.root / self.manifest[category][name]).resolve()
            if not path.is_relative_to(self.root.resolve()):
                raise AssetError(f'Asset path escapes Scriptfall asset directory: {name}')
        except KeyError:
            raise AssetError(f'Unknown Scriptfall {category} asset: {name}') from None
        if not path.is_file():
            raise AssetError(f'Missing Scriptfall asset: {path}')
        return path

    def sprite(self, name):
        if name not in self.images:
            try:
                sprite = pygame.image.load(str(self.path('sprites', name)))
                self.images[name] = sprite.convert_alpha() if pygame.display.get_surface() else sprite
            except pygame.error as error:
                raise AssetError(f'Cannot decode Scriptfall sprite {name}: {error}') from error
        return self.images[name]

    def animation(self, name, state, direction, ticks):
        try:
            actor = self.manifest['actors'][name]
            frame = self.clips[state].frame(ticks)
            row = actor['states'].index(state)
            column = actor['directions'].index(direction) * 3 + frame
        except (KeyError, ValueError) as error:
            raise AssetError(f'Unknown animation: {name}/{state}/{direction}') from error
        key = name, state, direction, frame
        if key not in self.frames:
            w, h = actor['size']
            self.frames[key] = self.sprite(name).subsurface((column * w, row * h, w, h)).copy()
        return self.frames[key]

    def sound(self, name):
        if not pygame.mixer.get_init():
            return None
        if name not in self.sounds:
            self.sounds[name] = pygame.mixer.Sound(str(self.path('sounds', name)))
        return self.sounds[name]
