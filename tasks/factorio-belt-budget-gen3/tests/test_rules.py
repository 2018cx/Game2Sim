import unittest
from env.rules import Game,SMELT,GEAR,BELT,DEADLINE,DEMAND,TIME_FACTOR,RECIPES

def select(g, recipe):
 for _ in range(5):
  if g.current_recipe==recipe:return
  assert g.configure_belt()
 raise AssertionError(recipe)

class Rules(unittest.TestCase):
 def test_iron_and_copper_smelting_needs_fuel_and_time(self):
  g=Game();self.assertTrue(g.accept('ore','ore','iron'));self.assertTrue(g.accept('ore','copper_ore','copper'));g.advance(15);self.assertFalse(g.produced)
  self.assertTrue(g.accept('fuel','coal','coal'));g.advance(15+SMELT-.001);self.assertFalse(g.produced)
  g.advance(15+SMELT);self.assertEqual(g.produced['plate'],1);self.assertNotIn('copper_plate',g.produced)
  g.advance(15+2*SMELT);self.assertEqual(g.produced['copper_plate'],1);self.assertFalse(g.accept('ore','ore','iron'))
 def test_two_plates_make_one_gear(self):
  g=Game();self.assertTrue(g.accept('gear_in','plate','p1'));g.advance(1);self.assertFalse(g.produced)
  self.assertTrue(g.accept('gear_in','plate','p2'));g.advance(1+GEAR);self.assertEqual(g.produced['gear'],1);self.assertEqual(g.store['gear_in'],0)
 def test_assembly_selected_recipe_and_separate_inputs(self):
  g=Game();self.assertFalse(g.accept('belt_gear','gear','bad'));self.assertFalse(g.accept('belt_plate','plate','bad2'))
  select(g,'cable');self.assertTrue(g.accept('belt_plate','copper_plate','cp'));self.assertFalse(g.configure_belt());g.advance(.5*TIME_FACTOR);self.assertEqual(g.produced['cable'],2)
  select(g,'circuit');self.assertTrue(g.accept('belt_gear','cable','c1'));self.assertTrue(g.accept('belt_gear','cable','c2'));self.assertTrue(g.accept('belt_plate','plate','p1'));g.advance(20);self.assertEqual(g.produced['circuit'],0)
  self.assertTrue(g.accept('belt_gear','cable','c3'));g.advance(20+.5*TIME_FACTOR);self.assertEqual(g.produced['circuit'],1);self.assertEqual(g.assembly_inventory['circuit']['cable'],0)
 def test_science_uses_gear_and_copper(self):
  g=Game();select(g,'science');self.assertTrue(g.accept('belt_plate','copper_plate','c1'));g.advance(7);self.assertEqual(g.produced['science'],0)
  self.assertTrue(g.accept('belt_gear','gear','g1'));g.advance(7+5*TIME_FACTOR-.001);self.assertEqual(g.produced['science'],0);g.advance(7+5*TIME_FACTOR);self.assertEqual(g.produced['science'],1)
 def test_plate_and_gear_produce_two_yellow_belts(self):
  g=Game();select(g,'belt');self.assertTrue(g.accept('belt_gear','gear','g1'));g.advance(1);self.assertEqual(g.produced['belt'],0)
  self.assertTrue(g.accept('belt_plate','plate','p1'));g.advance(1+BELT);self.assertEqual(g.produced['belt'],2);self.assertEqual(g.assembly_inventory['belt']['gear'],0);self.assertEqual(g.assembly_inventory['belt']['plate'],0)
 def test_one_rule_intervention_only_removes_belt_plate(self):
  g=Game(('belt_needs_plate',));select(g,'belt');self.assertFalse(g.accept('ship0','ore','raw'))
  self.assertTrue(g.accept('belt_gear','gear','g1'));g.advance(BELT);self.assertEqual(g.produced['belt'],2)
  select(g,'circuit');self.assertTrue(g.accept('belt_gear','cable','c1'));self.assertTrue(g.accept('belt_gear','cable','c2'));self.assertTrue(g.accept('belt_gear','cable','c3'));g.advance(40);self.assertEqual(g.produced['circuit'],0)
 def test_all_five_typed_quotas_and_source_exact_score(self):
  g=Game();g.advance(100*TIME_FACTOR);self.assertFalse(g.accept('ship0','ore','wrong'));self.assertEqual(g.events[-1]['event'],'unprocessed_delivery')
  for material,port in (('plate','ship0'),('gear','ship1'),('circuit','ship2'),('science','ship3'),('belt','ore5')):
   for i in range(DEMAND[material]):self.assertTrue(g.accept(port,material,f'{material}{i}'))
   if material!='belt':self.assertFalse(g.completed)
  self.assertTrue(g.completed);self.assertEqual(g.score,100);self.assertEqual(g.source_score,80+200*3.6);self.assertFalse(g.accept('ore5','belt','extra'));self.assertEqual(g.delivered,13)
 def test_real_source_deadline_requires_actual_completion(self):
  g=Game();self.assertEqual(DEADLINE,300*TIME_FACTOR);g.advance(DEADLINE-.001);self.assertFalse(g.timed_out);g.advance(DEADLINE+.1);self.assertTrue(g.timed_out);self.assertFalse(g.completed);self.assertEqual(g.source_score,0);self.assertEqual(g.events[-1]['event'],'benchmark_timeout');self.assertFalse(g.accept('ship0','plate','late'))
