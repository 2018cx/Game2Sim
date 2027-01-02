import unittest
from env.rules import Game,SIM_LIMIT
def full(g,c):
 for i in range(3):g.discard(i);g.clear(i)
 for i in range(4):g.finish(i,c)
class Rules(unittest.TestCase):
 def test_full(self):
  g=Game("sage");full(g,"sage");g.submit();self.assertTrue(g.completed);self.assertEqual(g.score,100)
 def test_wrong_color(self):
  g=Game("sage");full(g,"ochre");g.submit();self.assertFalse(g.completed);self.assertEqual(g.score,60)
 def test_rule_off(self):
  g=Game("sage",["requested_finish"]);full(g,"ochre");g.submit();self.assertTrue(g.completed);self.assertEqual(g.score,100)
 def test_same_events_do_not_add(self):
  g=Game("sage");full(g,"sage");full(g,"sage");self.assertEqual(g.goals,10)
 def test_no_work(self):
  g=Game("sage");g.submit();self.assertEqual(g.score,0);self.assertFalse(g.completed)
 def test_missing_step(self):
  g=Game("sage");full(g,"sage");g.paint.pop(2);g.submit();self.assertFalse(g.completed)
 def test_timeout(self):
  g=Game("sage");g.tick(SIM_LIMIT);g.submit();self.assertTrue(g.timed_out);self.assertFalse(g.completed)
 def test_unknown_rule(self):
  with self.assertRaises(ValueError):Game("sage",["bad"])
