"""Deterministic run seeds that round-trip through the signed 64-bit save format."""

MIN_SEED = -(2**63)
MAX_SEED = 2**63 - 1


def checked_seed(value: int) -> int:
    """Reject unsupported explicit seeds before creating a character or dungeon."""
    if type(value) is not int:
        raise ValueError('dungeon seed must be an integer')
    if not MIN_SEED <= value <= MAX_SEED:
        raise ValueError(f'dungeon seed must be between {MIN_SEED} and {MAX_SEED}')
    return value


def seed_for_run(base_seed: int, entered_runs: int) -> int:
    """Keep ordinary base-plus-run seeds, wrapping only at the signed boundary."""
    checked_seed(base_seed)
    if type(entered_runs) is not int or entered_runs < 0:
        raise ValueError('entered run count must be a nonnegative integer')
    return MIN_SEED + (base_seed + entered_runs - MIN_SEED) % (2**64)
