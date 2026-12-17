#!/usr/bin/env python3

from animal import Animal, AnimalType, Zoo

def execute(cmd):
    match cmd:
        case ["go", cmd]:
            print(f"going {cmd!r}")
        case {"item": "sword"}:
            print(f"pick up sword")
        case int(n) if n > 0:
            print(f"jumping {n} times")
        case _:
            print(f"unrecognized")


def main() -> None:
    zoo = Zoo()
    zoo.add_animal(Animal(animal_type=AnimalType.DOG))
    zoo.add_animal(Animal(animal_type=AnimalType.CAT))
    zoo.add_animal(Animal(animal_type=AnimalType.MOUSE))
    zoo.add_animal(Animal())

    print(f"{zoo.list_animals()}")

    animals_types: list[Animal] = []

    for animal in zoo:
        animals_types.append(animal._type.value)

    first_animal_type, *rest_animal_types = animals_types
    print(f"First animal type: {first_animal_type!r}, {len(rest_animal_types)} animal types not checked")

    nums = [3, 1, 4, 1, 5]
    print(f"Numbers: ", ",".join(str(x) for x in nums))
    sq_nums = [n * n for n in nums if n % 2]
    print(f"Squares odds: ", ",".join(str(x) for x in sq_nums))

    execute(["go", "west"])
    execute({"item": "sword"})
    execute(5)
    execute("what?")

if __name__ == "__main__":
    main()
