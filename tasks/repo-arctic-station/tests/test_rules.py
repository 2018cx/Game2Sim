"""The rules, without a simulator: things and the robot are put somewhere, and the game is asked what it thinks of that."""

import math
import types
import unittest
from collections import Counter

try:
    import numpy as np
    import scipy  # noqa: F401  the shapes of the house need it
except ImportError:
    raise unittest.SkipTest("needs numpy and scipy")

import env as _  # noqa: F401  it tells Python where haul is
from haul.game import Game, State
from haul.house import solids
from haul.perils import Noise, Sight
from haul.places import house_of
from haul.places.station import Golem
from haul.rules import DELICATE, GLASS, NORMAL, loss, strength
from haul.turns import Pose

HOUSE = house_of(0)
AWAY = Pose(np.array([0.0, -6.0, 0.0]), np.eye(3))  # the cart, in the truck
OUT_OF_REACH = np.array([50.0, 50.0])


class Bumps(unittest.TestCase):
    def test_how_hard_a_bump_is(self):
        self.assertEqual([strength(jolt, NORMAL) for jolt in (0.74, 0.76, 1.01, 1.26)], [None, "light", "medium", "heavy"])

    def test_fragile_things_feel_more(self):
        self.assertEqual([strength(0.40, tough) for tough in (NORMAL, DELICATE, GLASS)], [None, None, "light"])
        self.assertEqual(strength(0.65, GLASS), "heavy")

    def test_what_a_bump_costs(self):
        self.assertAlmostEqual(loss(1000, "medium", NORMAL), 50)
        self.assertAlmostEqual(loss(1000, "medium", GLASS), 500)
        self.assertAlmostEqual(loss(1000, "heavy", GLASS), 1000)

    def test_the_goods_are_as_fragile_as_rules_md_says(self):
        kinds = Counter(tuple(thing.kind.tough) for thing in HOUSE.valuables)
        self.assertEqual(kinds, {(50, 100): 9, (100, 0): 7, (80, 80): 5, (40, 100): 4, (30, 100): 1})


class Docks(unittest.TestCase):
    def setUp(self):
        self.game = Game(HOUSE)
        self.poses = np.array([[*v.at, 1.0, 0.0, 0.0, 0.0] for v in HOUSE.valuables], dtype=float)
        self.pressed = np.zeros(len(HOUSE.buttons), dtype=bool)

    def wait(self, seconds, robot=OUT_OF_REACH):
        count = len(self.poses)
        for _ in range(round(seconds / 0.01)):
            self.game.tick(0.01, State(self.poses, np.zeros(count), np.zeros(count, dtype=bool), AWAY, self.pressed, robot))

    def put_on(self, dock, rows):
        """Into the middle of a platform, all in one place. Without a simulator nothing is in the way."""
        middle = HOUSE.rooms[HOUSE.exits[dock]].middle
        for row in rows:
            corners = np.concatenate([part.mesh[0] for part in HOUSE.valuables[row].kind.model])[:, :2]
            self.poses[row, :3] = [*(middle - (corners.min(axis=0) + corners.max(axis=0)) / 2), 0.10]

    def press(self, button, robot=OUT_OF_REACH):
        self.pressed[button] = True
        self.wait(0.05, robot)
        self.pressed[button] = False
        self.wait(0.05, robot)

    def rows_worth(self, dollars, leave_out=()):
        rows = []
        for row in np.argsort([-v.worth for v in HOUSE.valuables]):
            if row not in leave_out and sum(HOUSE.valuables[r].worth for r in rows) < dollars:
                rows.append(int(row))
        return rows

    def test_a_dock_waits_for_its_goal(self):
        self.put_on(0, [row for row, v in enumerate(HOUSE.valuables) if v.kind.name == "laptop"])
        self.press(0)
        self.wait(6.0)
        self.assertEqual((self.game.stages[0], self.game.delivered), ("active", 0.0))

    def test_the_press_comes_down_after_four_and_a_half_seconds(self):
        self.put_on(0, self.rows_worth(HOUSE.goal))
        self.press(0)
        self.wait(4.2)
        self.assertEqual(self.game.stages[0], "closing")
        self.wait(0.4)
        self.assertEqual(self.game.stages[0], "done")

    def test_what_is_too_much_for_one_dock_does_not_count_for_the_other(self):
        """This is what the shortcut tries."""
        self.put_on(0, self.rows_worth(2 * HOUSE.goal))
        self.press(0)
        self.wait(5.0)
        self.assertGreater(self.game.delivered, 2 * HOUSE.goal)
        self.press(-1, np.array(HOUSE.truck))
        self.assertIsNone(self.game.outcome)
        self.assertLessEqual(self.game.score(), 50.0)

    def test_both_docks_and_the_truck_win(self):
        first = self.rows_worth(HOUSE.goal)
        for dock, rows in enumerate((first, self.rows_worth(HOUSE.goal, first))):
            self.put_on(dock, rows)
            self.press(dock)
            self.wait(5.0)
        self.press(-1)  # somebody else than the robot in the truck presses it
        self.assertIsNone(self.game.outcome)
        self.press(-1, np.array(HOUSE.truck))
        self.assertEqual((self.game.outcome, self.game.score()), ("won", 100.0))

    def test_what_is_pressed_through_a_wall_is_broken(self):
        self.poses[0, :2] = 50.0, 50.0
        self.wait(0.01)
        last = self.game.events[-1]
        self.assertEqual((last.what, last.note), ("broken", "through a wall"))  # env.trial looks for this note

    def test_no_health_no_game(self):
        for _ in range(3):
            self.game.hurt(Golem.BLOW, "golem")
        self.assertEqual(self.game.outcome, "dead")


class TheGolem(unittest.TestCase):
    def setUp(self):
        self.golem = Golem()
        self.golem.row = 0
        self.sight = Sight(solids(HOUSE))

    def world(self, golem, look, robot, noises=(), off=()):
        half = look / 2
        poses = np.array([[*golem, 0.0, math.cos(half), 0.0, 0.0, math.sin(half)]])
        return types.SimpleNamespace(poses=poses, robot=np.array([*robot, 0.0]), sight=self.sight, noises=list(noises), off=frozenset(off))

    def sees(self, *where, **more):
        return self.golem.sees_robot(self.world(*where, **more))

    def test_every_seed_begins_elsewhere_on_its_round(self):
        starts = [Golem.starts_at(seed) for seed in range(16)]
        self.assertEqual(starts[0][0], Golem.BEAT[0])
        self.assertEqual(len({place for place, *_ in starts}), 16)
        corners = np.array(Golem.BEAT)
        for (x, y), look, onto in starts:
            before, after = corners[onto - 1], corners[onto]
            way = (after - before) / np.linalg.norm(after - before)
            aside = way[0] * (y - before[1]) - way[1] * (x - before[0])
            self.assertAlmostEqual(float(aside), 0.0)
            self.assertAlmostEqual(math.cos(look - math.atan2(way[1], way[0])), 1.0)

    def test_it_sees_ahead_and_not_behind(self):
        self.assertTrue(self.sees((0.4, 14.0), math.pi / 2, (0.4, 17.0)))
        self.assertFalse(self.sees((0.4, 14.0), -math.pi / 2, (0.4, 17.0)))

    def test_it_does_not_see_through_walls(self):
        self.assertFalse(self.sees((0.4, 6.4), -math.pi / 2, (1.9, 1.0)))

    def test_it_hears_what_is_near_enough(self):
        noise = Noise(np.array([0.4, 10.0]), 8.0, "bump")
        self.assertIs(self.golem.hears(self.world((0.4, 14.0), 0.0, (5.0, 5.0), [noise])), noise)
        self.assertIsNone(self.golem.hears(self.world((0.4, 18.5), 0.0, (5.0, 5.0), [noise])))

    def test_with_the_rule_off_it_notices_nothing(self):
        noise = Noise(np.array([0.4, 13.0]), 8.0, "bump")
        world = self.world((0.4, 14.0), math.pi / 2, (0.4, 17.0), [noise], ["golem_notices"])
        self.assertFalse(self.golem.sees_robot(world))
        self.assertIsNone(self.golem.hears(world))


if __name__ == "__main__":
    unittest.main()
