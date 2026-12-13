from enum import Enum

class AnimalType(Enum):
    UNKNOWN = "unknown"
    DOG = "dog"
    CAT = "cat"
    MOUSE = "mouse"


class Animal:
    def __init__(self, type: AnimalType | None = None) -> None:
        self._type: AnimalType = (
            AnimalType.UNKNOWN if type is None else type
        )

    @property
    def type(self) -> AnimalType:
        return self._type