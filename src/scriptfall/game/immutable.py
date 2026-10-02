"""Memoized value hashes for frozen, non-slotted dataclasses."""
from dataclasses import fields


def value_hash(value):
    try:
        return value._value_hash
    except AttributeError:
        result = hash(tuple(getattr(value, field.name) for field in fields(value)
                            if (field.compare if field.hash is None else field.hash)))
        object.__setattr__(value, '_value_hash', result)
        return result


def value_state(value):
    # Python hash seeds differ between processes. Never serialize a memoized
    # hash, including when a deepcopy or pickle recreates a frozen object.
    state = value.__dict__.copy()
    state.pop('_value_hash', None)
    return state
