from enum import Enum
from dataclasses import dataclass, field
from typing import Iterator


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


@dataclass
class Zoo:
    _animals: list[Animal] = field(default_factory=list)

    def add_animal(self, animal: Animal) -> None:
        self._animals.append(animal)

    def list_animals(self) -> str:
        if not self._animals:
            return "Animals: none"
        types = ", ".join(animal._type.value for animal in self._animals)
        return f"Animals: {types}"

    def __iter__(self) -> Iterator[Animal]:
        return iter(self._animals)
