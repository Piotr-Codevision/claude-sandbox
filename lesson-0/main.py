#!/usr/bin/env python3

from animal import Animal, AnimalType


def main() -> None:
    animals: list[Animal] = []

    animals.append(Animal(animal_type=AnimalType.DOG))
    animals.append(Animal(animal_type=AnimalType.CAT))
    animals.append(Animal(animal_type=AnimalType.MOUSE))
    animals.append(Animal())

    print(f"Animals: {animals}")


if __name__ == "__main__":
    main()
