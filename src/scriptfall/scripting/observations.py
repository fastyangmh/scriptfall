"""Reuse detached observations only while deferred script commands are staged."""
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Callable
from scriptfall.game.models import Snapshot


_observations: ContextVar[dict | None] = ContextVar('script_observations', default=None)


@contextmanager
def observation_batch():
    token = _observations.set({})
    try:
        yield
    finally:
        _observations.reset(token)


def observed_read(read: Callable[[], Snapshot]) -> Callable[[], Snapshot]:
    def snapshot():
        observations = _observations.get()
        if observations is None:
            return read()
        if read not in observations:
            observations[read] = read()
        return observations[read]
    return snapshot
