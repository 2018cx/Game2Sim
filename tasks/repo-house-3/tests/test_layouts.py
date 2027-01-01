"""Whether haul.scan finds what would make a game worthless. Good houses are spoiled on purpose here, one fault at a time."""

import unittest

try:
    import numpy as np
    import scipy  # noqa: F401  the shapes of the house need it
except ImportError:
    raise unittest.SkipTest("needs numpy and scipy")

import env as _  # noqa: F401  it tells Python where haul is
from haul.house import ROOM
from haul.places import house_of
from haul.scan import faults, numbers


def moved(thing, at):
    return thing._replace(at=tuple(map(float, at)))


class Faults(unittest.TestCase):
    def setUp(self):
        self.house = house_of(0)

    def test_a_house_as_it_is_has_none(self):
        self.assertEqual(faults(self.house), [])

    def test_a_room_without_a_doorway(self):
        cell = self.house.exits[0]
        for room in self.house.rooms.values():
            room.doors = {side: other for side, other in room.doors.items() if other != cell}
        self.assertIn("no way into the extraction", faults(self.house))

    def test_a_thing_outside_of_the_house(self):
        first = self.house.valuables[0]
        self.house.valuables[0] = moved(first, (500.0, 500.0, 0.0))
        self.assertIn(f"no place to stand in front of the {first.kind.name}", faults(self.house))

    def test_two_things_in_one_place(self):
        first, second = self.house.valuables[:2]
        self.house.valuables[1] = moved(second, first.at)
        self.assertIn(f"the {second.kind.name} stands in the {first.kind.name}", faults(self.house))

    def test_too_little_for_all_docks(self):
        self.house.goal = sum(thing.worth for thing in self.house.valuables) + 1
        self.assertIn("the goods cannot be shared out so that every dock gets enough", faults(self.house))

    def test_furniture_in_the_way_of_the_cart(self):
        room = next(room for room in self.house.rooms.values() if room.pieces)
        side = next(iter(room.doors))
        toward = {"n": (0, 1), "e": (1, 0), "s": (0, -1), "w": (-1, 0)}[side]
        room.pieces[0] = room.pieces[0]._replace(at=tuple(room.middle + np.array(toward) * ROOM / 4))
        self.assertIn(f"furniture in the way of the cart in the {room.kind}", faults(self.house))


class Numbers(unittest.TestCase):
    def test_they_are_those_of_the_first_house(self):
        house, told = house_of(0), numbers(house_of(0))
        self.assertEqual((told["rooms"], told["things"]), (len(house.rooms), len(house.valuables)))
        self.assertEqual(told["dollars_for_each_dock"], house.quota)


if __name__ == "__main__":
    unittest.main()
