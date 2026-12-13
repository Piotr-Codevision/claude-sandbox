from enum import Enum


class AnimalType(Enum):
    UNKNOWN = "unknown"
    DOG = "dog"
    CAT = "cat"
    MOUSE = "mouse"


class Animal:
    def __init__(self, animal_type: AnimalType | None = None) -> None:
        self._type: AnimalType = (
            AnimalType.UNKNOWN if animal_type is None else animal_type
        )

    @property
    def type(self) -> AnimalType:
        return self._type

    def __repr__(self) -> str:
        return f"Animal(type={self._type})"
