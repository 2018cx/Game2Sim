import unittest
from env.rules import Game,DEADLINE,GOALS
class Rules(unittest.TestCase):
 def test_threshold(self):
  g=Game();g.submit(48,True);self.assertFalse(g.completed)
  g.submit(92,True);self.assertTrue(g.completed)
 def test_off_one_rule(self):
  g=Game(("job_minimum",));g.submit(48,False);self.assertFalse(g.completed)
  g.submit(48,True);self.assertTrue(g.completed)
 def test_requires_two_latches(self):
  g=Game();g.latch("left",True);g.submit(92,True);self.assertFalse(g.completed)
  g.latch("right",True);self.assertFalse(g.latch("left",False))
  g.latch("left",True);g.latch("right",True);g.submit(92,True);self.assertTrue(g.completed)
 def test_repeated_event_not_double_scored(self):
  g=Game();g.emit("old_removed");score=g.score;g.emit("old_removed");self.assertEqual(g.score,score)
 def test_timeout(self):
  g=Game();g.tick(DEADLINE);self.assertTrue(g.timed_out)

 def test_assembly_guard_off_isolated(self):
  g=Game(("job_assembly",));g.submit(48,False);self.assertFalse(g.completed)
  g=Game(("job_assembly",));g.submit(None,False);self.assertFalse(g.completed)
  g=Game(("job_assembly",));g.submit(92,False);self.assertTrue(g.completed)

 def test_full_sequence_unique_goals_are_eleven(self):
  g=Game()
  for k in GOALS:g.emit(k)
  self.assertEqual(len(GOALS),11)
  self.assertEqual(g.score,100.)
  g.emit("hood_opened");self.assertEqual(g.score,100.)
