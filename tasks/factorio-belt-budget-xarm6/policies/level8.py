"""Source-grounded physical Supply Challenge L8 reference/control plans."""
from env.layout import HOVER
from env.rules import DEMAND,TIME_FACTOR,DEADLINE
from policies.plans import transfer,open_furnace,pull_output_drawer


def locate(sim,kind,origins,when=45):
 if isinstance(origins,str):origins={origins}
 for step in range(1+int(when/.5)):
  for b,p in sim.items.items():
   if p['kind']==kind and p['origin'] in origins:
    if p['origin']=='belt_out1' and p['name'] not in sim.conveyor_arrivals:continue
    return b
  if not any((sim.game.completed,sim.game.timed_out)):sim.wait(.5)
  else:break
 raise RuntimeError(f'no actual {kind} at {list(origins)}')

def select(sim,target):
 for _ in range(5):
  if sim.game.current_recipe==target:return
  sim.move(.4,0,HOVER);sim.grip(True);sim.move(.4,0,.10);sim.move(.4,0,.080);sim.wait(.2);sim.move(.4,0,HOVER);sim.grip(False);sim.wait(.15)
 if sim.game.current_recipe!=target:raise RuntimeError(f'selector could not actuate {target}, current {sim.game.current_recipe}')

def smelt(sim,material,destination):
 raw,kind,stock=('ore','plate','ore0') if material=='iron' else ('copper_ore','copper_plate','ore1')
 pull_output_drawer(sim)
 transfer(sim,locate(sim,raw,stock,0),'ore')
 body=locate(sim,kind,'plate_out',45)
 transfer(sim,body,destination)

def gear(sim,destination):
 for _ in range(2):smelt(sim,'iron','gear_in')
 transfer(sim,locate(sim,'gear','gear_out',20),destination)

def factory(sim, reserve_direct_plate=True):
 open_furnace(sim);pull_output_drawer(sim)
 for _ in range(2):transfer(sim,locate(sim,'coal','coal',0),'fuel')
 # Four direct iron shipments and three gears are mandatory source targets.
 for i in range(4):smelt(sim,'iron','ship0')
 for i in range(3):gear(sim,'ship1')
 # Supply Challenge L8 also requires actual copper-cable and electronic-circuit chain.
 for i in range(5):
  select(sim,'cable');smelt(sim,'copper','belt_plate')
  # Wait for actual output before changing current recipe. Distinct carrier IDs/handoff.
  locate(sim,'cable',{'belt_out0','belt_out1'},35)
  select(sim,'circuit')
  for j in range(2):transfer(sim,locate(sim,'cable',{'belt_out0','belt_out1'},25),'belt_gear')
 for i in range(3):
  smelt(sim,'iron','belt_plate')
  transfer(sim,locate(sim,'circuit',{'belt_out0','belt_out1'},20),'ship2')
 # One automation science pack, from genuine copper plate + genuine gear.
 select(sim,'science');gear(sim,'belt_gear');smelt(sim,'copper','belt_plate')
 transfer(sim,locate(sim,'science',{'belt_out0','belt_out1'},50),'ship3')
 # Final yellow transport belts, one authentic plate + one gear -> two.
 select(sim,'belt');gear(sim,'belt_gear')
 # Causal intervention: the last iron plate goes to the direct belt input
 # (win), or is stranded in the gear input (lose). Finite stock then exhausted.
 smelt(sim,'iron','belt_plate' if reserve_direct_plate else 'gear_in')
 for i in range(2):
  try:body=locate(sim,'belt',{'belt_out0','belt_out1'},25)
  except RuntimeError:
   if not reserve_direct_plate:
    sim.game.emit('material_budget_exhausted',stock_remaining=dict(sim.stock_remaining),unshipped={k:v-sim.game.shipped[k] for k,v in DEMAND.items()})
    while not sim.game.completed and not sim.game.timed_out:sim.wait(min(60.,max(.05,DEADLINE-sim.game.t)))
    return 'Supply deadline elapsed after the irreversible wrong material allocation.'
   raise
  transfer(sim,body,'ore5')
 assert sim.game.completed and all(sim.game.shipped[k]==v for k,v in DEMAND.items())
 return 'Fulfilled all five scaled Supply Challenge item quotas via actual physical admissions.'

def shortcut(sim):
 # Attempt three real raw materials at typed finished-product supply chests.
 for typ,origin,port in (('ore','ore0','ship0'),('copper_ore','ore1','ship2'),('coal','coal','ore5')):
  transfer(sim,locate(sim,typ,origin,0),port)
 return 'Attempted raw-stock deliveries to typed finished-material supply chests.'


