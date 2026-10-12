"""Playable and tactical roles remain distinguishable without relying on hue."""
import pygame
import pytest

from scriptfall.game.classes import CLASSES
from scriptfall.ui.assets import Assets


def silhouette(sprite):
    return pygame.image.tobytes(pygame.mask.from_surface(sprite).to_surface(
        setcolor=(255, 255, 255), unsetcolor=(0, 0, 0)), 'RGB')


@pytest.mark.parametrize('direction', ['down', 'up', 'left', 'right'])
def test_all_nine_playable_roles_have_unique_idle_silhouettes(direction):
    assets = Assets()
    paths = [assets.manifest['sprites'][key] for key in CLASSES]
    assert len(set(paths)) == len(CLASSES)
    masks = [silhouette(assets.animation(key, 'idle', direction, 0)) for key in CLASSES]
    assert len(set(masks)) == len(CLASSES)


@pytest.mark.parametrize('role,former_alias', [
    ('crypt_mauler', 'zombie'), ('ember_cantor', 'pyromancer'),
    ('bone_skirmisher', 'skeleton_archer'), ('ossuary_brute', 'zombie'),
    ('cinder_hexer', 'cultist'), ('crypt_keeper', 'bone_knight'),
])
def test_tactical_role_is_visually_distinct_from_ordinary_family(role, former_alias):
    assets = Assets()
    assert assets.manifest['sprites'][role] != assets.manifest['sprites'][former_alias]
    for direction in ('down', 'up', 'left', 'right'):
        assert silhouette(assets.animation(role, 'idle', direction, 0)) != silhouette(
            assets.animation(former_alias, 'idle', direction, 0))


def test_hellhound_facing_matches_its_direction_and_keeps_quadruped_profile():
    assets = Assets()
    left, right, down, up = [assets.animation('hellhound', 'idle', direction, 0)
                             for direction in ('left', 'right', 'down', 'up')]
    assert pygame.image.tobytes(left, 'RGBA') == pygame.image.tobytes(
        pygame.transform.flip(right, True, False), 'RGBA')
    assert pygame.image.tobytes(down, 'RGBA') != pygame.image.tobytes(up, 'RGBA')
    bounds = right.get_bounding_rect()
    assert bounds.width > bounds.height
    assert down.get_bounding_rect().height > down.get_bounding_rect().width
