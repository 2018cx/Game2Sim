"""Independent robot-specific acceptance controls."""
import unittest
import importlib.util

from env.layout import HOVER
if importlib.util.find_spec("pybullet"):
    from env.factory import Factory
    from env.mobile import DOCK_X,START_X,X_RANGE

@unittest.skipUnless(importlib.util.find_spec("pybullet"),"install the simulator for physics tests")
class DriveTest(unittest.TestCase):
    def place(self):
        s=Factory(41)
        self.addCleanup(s.close)
        return s

    def test_invalid_command_unchanged(self):
        s=self.place(); before=s.robot.base_state()[0][0]
        for x,yaw in ((X_RANGE[0]-.1,0),(9,0),(-.1,1),(float("nan"),0)):
            with self.assertRaises(ValueError): s.drive(x,yaw)
        self.assertEqual(s.robot.base_state()[0][0],before)
        self.assertEqual(s.steps,0)

    def test_drive_is_needed_for_far_station(self):
        s=self.place(); x,y=s.xy["ore4"]
        with self.assertRaisesRegex(ValueError,"unreachable"):
            s.robot.solve((x,y,HOVER))
        s.drive(DOCK_X)
        q=s.robot.solve((x,y,HOVER))
        self.assertEqual(len(q),7)

    def test_docking_unchanged_start_materials_and_rules(self):
        s=self.place(); before={v["name"]:s.pos(k) for k,v in s.items.items()}
        s.drive(DOCK_X)
        self.assertAlmostEqual(s.robot.base_state()[0][0]-START_X,.145,places=3)
        self.assertEqual(s.game.score,0)
        self.assertFalse(s.game.produced)
        for body, item in s.items.items():
            self.assertAlmostEqual(s.pos(body)[2],before[item["name"]][2],places=3)
        self.assertEqual([e["tool"] for e in s.game.events if e["event"]=="command"],["drive"])
