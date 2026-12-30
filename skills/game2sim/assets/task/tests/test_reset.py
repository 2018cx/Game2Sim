"""The environment itself. GitHub has Python and nothing else, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec

SIMULATOR = "TODO"  # the name you import, such as mujoco or isaaclab


@unittest.skipUnless(find_spec(SIMULATOR.partition(".")[0]), f"needs {SIMULATOR}")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.trial import run  # imported here, so that this file loads without the simulator

        self.assertEqual(str(run("win", 0)["start"]), str(run("win", 0)["start"]))  # as text, because == gives one answer per number of an array

    # TODO let the level stand for a minute with the plan `nothing`. Nothing may move, break, or score.


if __name__ == "__main__":
    unittest.main()
