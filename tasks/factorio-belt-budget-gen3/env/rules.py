"""Exploratory source-grounded Factorio Supply Challenge level 8 (1:10 unit scale).

Actual physical contact acceptance remains the Factory's only caller of accept.
"""
from collections import Counter,deque
from math import inf
import heapq
TIME_FACTOR=5.0
SMELT=3.2*TIME_FACTOR; GEAR=.5*TIME_FACTOR; BELT=.5*TIME_FACTOR
COAL_SECONDS=(4_000_000/90_000)*TIME_FACTOR
DEADLINE=300.0*TIME_FACTOR
DEMAND={'plate':4,'gear':3,'circuit':3,'science':1,'belt':2}
QUOTA=sum(DEMAND.values())
RECIPE_ORDER=('cable','circuit','science','belt')
# Source base-game quantities and nominal source seconds; physical factor applies uniformly.
RECIPES={
 'cable':({'copper_plate':1},'cable',2,.5),
 'circuit':({'plate':1,'cable':3},'circuit',1,.5),
 'science':({'copper_plate':1,'gear':1},'science',1,5.0),
 'belt':({'plate':1,'gear':1},'belt',2,.5),
}
SHIP_PORTS={'ship0':'plate','ship1':'gear','ship2':'circuit','ship3':'science','ore5':'belt'}
PORTS={'fuel':'coal','ore':{'ore','copper_ore'},'gear_in':'plate','belt_plate':'assembly','belt_gear':'assembly',**SHIP_PORTS}
class Game:
 def __init__(self,rules_off=()):
  self.rules_off=frozenset(rules_off); self.t=0.;self.fuel=0.;self.store=Counter();self.furnace_input=deque();self.assembly_inventory={r:Counter() for r in RECIPE_ORDER};self.produced=Counter();self.jobs=[];self.busy=set();self.outputs=Counter();self.delivered=0;self.shipped=Counter();self.current_recipe=None;self.belt_configured=False;self.events=[];self.consumed_ids=set();self.completed=self.timed_out=False
 @property
 def score(self):return 100.0*sum(min(self.shipped[k],v) for k,v in DEMAND.items())/QUOTA
 @property
 def source_score(self):return 80+max(0,300-self.t/TIME_FACTOR)*3.6 if self.completed else 0
 def emit(self,event,**values):self.events.append({'t':round(self.t,4),'event':event,**values})
 def accept(self,port,material,item):
  if item in self.consumed_ids or self.completed or self.timed_out:return False
  if port in SHIP_PORTS:
   if material!=SHIP_PORTS[port] or self.shipped[material]>=DEMAND[material]:
    self.emit('unprocessed_delivery',port=port,material=material,item=item);return False
   self.consumed_ids.add(item);self.shipped[material]+=1;self.delivered+=1;self.emit('delivered',port=port,material=material,item=item,total=self.delivered,material_total=self.shipped[material]);self.completed=all(self.shipped[k]>=n for k,n in DEMAND.items());return True
  if port=='fuel' and material=='coal':self.fuel+=COAL_SECONDS
  elif port=='ore' and material in {'ore','copper_ore'}:self.furnace_input.append(material)
  elif port=='gear_in' and material=='plate':self.store['gear_in']+=1
  elif port in ('belt_plate','belt_gear') and self.current_recipe is not None and material in RECIPES[self.current_recipe][0]:self.assembly_inventory[self.current_recipe][material]+=1
  else:self.emit('input_rejected',port=port,material=material,item=item);return False
  self.consumed_ids.add(item);self.emit('loaded',port=port,material=material,item=item,recipe=self.current_recipe if port.startswith('belt_') else None);self._schedule();return True
 def configure_belt(self):
  if self.completed or self.timed_out:return False
  if 'assembly' in self.busy:return False
  self.current_recipe=RECIPE_ORDER[0] if self.current_recipe is None else RECIPE_ORDER[(RECIPE_ORDER.index(self.current_recipe)+1)%len(RECIPE_ORDER)]
  self.belt_configured=self.current_recipe=='belt';self.emit('recipe_selected',recipe=self.current_recipe);self._schedule();return True
 def _start(self,machine,material,count,seconds,ingredients):
  self.busy.add(machine);heapq.heappush(self.jobs,(self.t+seconds,machine,material,count));self.emit('recipe_started',machine=machine,inputs=ingredients,selected_recipe=self.current_recipe if machine=='assembly' else None)
 def _schedule(self):
  if 'furnace' not in self.busy and self.furnace_input and self.fuel>=SMELT:
   raw=self.furnace_input.popleft();self.fuel-=SMELT;self._start('furnace','plate' if raw=='ore' else 'copper_plate',1,SMELT,{raw:1})
  if 'gear' not in self.busy and self.store['gear_in']>=2:
   self.store['gear_in']-=2;self._start('gear','gear',1,GEAR,{'plate':2})
  r=self.current_recipe
  if r and 'assembly' not in self.busy:
   ingredients,material,count,seconds=RECIPES[r];need=dict(ingredients)
   if r=='belt' and 'belt_needs_plate' in self.rules_off:need.pop('plate')
   inv=self.assembly_inventory[r]
   if all(inv[k]>=v for k,v in need.items()):inv.subtract(need);self._start('assembly',material,count,seconds*TIME_FACTOR,need)
 def advance(self,t):
  while self.jobs and self.jobs[0][0]<=t and not(self.completed or self.timed_out):
   due,machine,material,count=heapq.heappop(self.jobs)
   if due>DEADLINE:break
   self.t=due;self.busy.discard(machine);self.produced[material]+=count;self.outputs[material]+=count;self.emit('recipe_finished',machine=machine,material=material,count=count);self._schedule()
  self.t=min(t,DEADLINE)
  if t>=DEADLINE and not(self.completed or self.timed_out):self.timed_out=True;self.emit('benchmark_timeout',seconds=DEADLINE)
 def horizon(self):return self.jobs[0][0] if self.jobs else inf
