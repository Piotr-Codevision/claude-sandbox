#!/usr/bin/env python3

from animal import AnimalType, Animal

animals = []

animals.append(Animal(type=AnimalType.DOG))
animals.append(Animal(type=AnimalType.CAT))
animals.append(Animal())

print(f"Animals: {animals}")
