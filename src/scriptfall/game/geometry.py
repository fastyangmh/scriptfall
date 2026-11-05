"""Shared world-space direction rules for movement and combat."""
from math import dist, floor, hypot, isfinite, sqrt


def unit_direction(dx: float, dy: float) -> tuple[float, float] | None:
    """Normalize any finite nonzero direction, including subnormal vectors."""
    if not isfinite(dx) or not isfinite(dy):
        return None
    scale = max(abs(dx), abs(dy))
    if scale == 0:
        return None
    x, y = dx / scale, dy / scale
    length = hypot(x, y)
    return x / length, y / length


_DIAGONAL = sqrt(.5)
_COMPASS = ((1, 0), (-1, 0), (0, 1), (0, -1), (_DIAGONAL, _DIAGONAL),
            (_DIAGONAL, -_DIAGONAL), (-_DIAGONAL, _DIAGONAL), (-_DIAGONAL, -_DIAGONAL))


def ring_aim_points(caster, target, reach, outer, inner_ratio, tile_size=None):
    """Ground centers in casting range whose annulus includes the chosen target."""
    if dist(caster, target) > reach + outer:
        return
    toward_caster = unit_direction(caster[0] - target[0], caster[1] - target[1])
    directions = dict.fromkeys(((toward_caster,) if toward_caster else ()) + _COMPASS)
    inner = outer * inner_ratio
    for offset in ((inner + outer) / 2, inner, outer):
        for dx, dy in directions:
            point = target[0] + dx * offset, target[1] + dy * offset
            if dist(caster, point) <= reach and inner <= dist(point, target) <= outer:
                yield point
    if tile_size:
        # Off-axis corridors can leave just one safe floor tile inside the ring.
        tx, ty = target
        for cy in range(floor((ty - outer) / tile_size), floor((ty + outer) / tile_size) + 1):
            for cx in range(floor((tx - outer) / tile_size), floor((tx + outer) / tile_size) + 1):
                point = (cx + .5) * tile_size, (cy + .5) * tile_size
                if dist(caster, point) <= reach and inner <= dist(point, target) <= outer:
                    yield point
