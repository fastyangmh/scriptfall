"""Application-owned persistence; never exposed by the gameplay facade."""


class PersistenceError(ValueError):
    """A save cannot be safely read or written."""
