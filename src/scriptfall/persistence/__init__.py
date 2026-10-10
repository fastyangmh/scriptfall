"""Application-owned persistence; never exposed by the gameplay facade."""


class PersistenceError(ValueError):
    """A save cannot be safely read or written."""


class MissingCharacterError(PersistenceError):
    """An explicitly addressed character no longer exists in this save."""

    def __init__(self, character_id: str, message: str = 'Character does not exist') -> None:
        self.character_id = character_id
        super().__init__(message)
