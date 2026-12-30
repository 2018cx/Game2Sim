"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env.rules import NUMBERS, Game


class Rules(unittest.TestCase):
    def test_both_parcels_complete_the_level(self):
        game = Game()
        game.happen("placed", parcel="A")
        self.assertFalse(game.completed)
        game.happen("placed", parcel="B")
        self.assertTrue(game.completed)
        self.assertEqual(game.score, 2)

    def test_the_same_parcel_counts_once(self):
        game = Game()
        game.happen("placed", parcel="A")
        game.happen("taken away", parcel="A")
        game.happen("placed", parcel="A")
        self.assertEqual(game.score, 1)

    def test_the_level_ends_when_the_time_is_up(self):
        game = Game()
        game.tick(NUMBERS["time_limit"][1])
        self.assertTrue(game.timed_out)
        game.happen("placed", parcel="A")
        self.assertEqual(game.score, 0, "nothing counts after the end")

    def test_the_deadline_can_be_switched_off(self):
        game = Game(off=["deadline"])
        game.tick(10 * NUMBERS["time_limit"][1])
        self.assertFalse(game.over)

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(off=["dedline"])


if __name__ == "__main__":
    unittest.main()
