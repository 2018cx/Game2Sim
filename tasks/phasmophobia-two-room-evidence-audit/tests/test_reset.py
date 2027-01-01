import unittest,importlib.util
from env.scene import build_layout,describe
class TestReset(unittest.TestCase):
 def test_layouts(self):
  self.assertEqual(build_layout(4),build_layout(4));self.assertNotEqual(build_layout(4),build_layout(5))
  for i in range(160):self.assertEqual(describe(i)["problems"],[])
 @unittest.skipUnless(importlib.util.find_spec("mujoco"),"physics dependency not installed")
 def test_reset_and_force(self):
  from env.physics import FieldRobot
  a,b=FieldRobot(2),FieldRobot(2);self.assertEqual(a.start,b.start)
  a.data.ctrl[0]=1.02;a.mj.mj_forward(a.model,a.data)
  self.assertAlmostEqual(float(a.data.actuator_force[0]),700.,places=6);a.close();b.close()
