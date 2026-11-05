"""Shared world-space direction rules for movement and combat."""
from math import hypot, isfinite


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
