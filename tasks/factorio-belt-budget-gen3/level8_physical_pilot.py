"""Exploratory source-grounded full level-8 material-flow pilot, actual native Panda.

Never calls Game.accept or any body pose setter; all material transfer uses real native arm.
"""
import collections,json,sys
from pathlib import Path
from env.factory import Factory
from env.layout import HOVER
from env.rules import DEMAND,TIME_FACTOR,DEADLINE
from policies.plans import transfer,open_furnace,pull_output_drawer

def report(sim,label):
 print('PROGRESS',json.dumps({'label':label,'physical_s':round(sim.game.t,3),'score':sim.game.score,'recipe':sim.game.current_recipe,'produced':dict(sim.game.produced),'shipped':dict(sim.game.shipped),'stock_remaining':sim.stock_remaining},separators=(',',':')),flush=True)

def locate(sim,kind,origins,when=45):
 if isinstance(origins,str):origins={origins}
 for step in range(1+int(when/.5)):
  for b,p in sim.items.items():
   if p['kind']==kind and p['origin'] in origins:return b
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

def run(sim):
 open_furnace(sim);pull_output_drawer(sim)
 for _ in range(2):transfer(sim,locate(sim,'coal','coal',0),'fuel')
 report(sim,'native fuel, hatch and drawer')
 # Four direct iron shipments and three gears are mandatory source targets.
 for i in range(4):smelt(sim,'iron','ship0');report(sim,f'iron shipment {i+1}')
 for i in range(3):gear(sim,'ship1');report(sim,f'gear shipment {i+1}')
 # Supply Challenge L8 also requires actual copper-cable and electronic-circuit chain.
 for i in range(5):
  select(sim,'cable');smelt(sim,'copper','belt_plate')
  # Wait for actual output before changing current recipe. Distinct carrier IDs/handoff.
  locate(sim,'cable',{'belt_out0','belt_out1'},35)
  select(sim,'circuit')
  for j in range(2):transfer(sim,locate(sim,'cable',{'belt_out0','belt_out1'},25),'belt_gear')
  report(sim,f'cable pair {i+1} transferred')
 for i in range(3):
  smelt(sim,'iron','belt_plate')
  transfer(sim,locate(sim,'circuit',{'belt_out0','belt_out1'},20),'ship2')
  report(sim,f'circuit shipment {i+1}')
 # One automation science pack, from genuine copper plate + genuine gear.
 select(sim,'science');gear(sim,'belt_gear');smelt(sim,'copper','belt_plate')
 transfer(sim,locate(sim,'science',{'belt_out0','belt_out1'},50),'ship3');report(sim,'science shipment')
 # Final yellow transport belts, one authentic plate + one gear -> two.
 select(sim,'belt');gear(sim,'belt_gear');smelt(sim,'iron','belt_plate')
 for i in range(2):transfer(sim,locate(sim,'belt',{'belt_out0','belt_out1'},25),'ore5');report(sim,f'belt shipment {i+1}')
 assert sim.game.completed and all(sim.game.shipped[k]==v for k,v in DEMAND.items())

if __name__=='__main__':
 seed=int(sys.argv[1]) if len(sys.argv)>1 else 41
 sim=Factory(seed)
 try:
  error=None
  try:run(sim)
  except Exception as e:error=type(e).__name__+': '+str(e);print('PILOT_FAILURE',error,flush=True)
  sim.game.emit('trial_end',completed=sim.game.completed,notes=error or 'Physical scaled supply-challenge prototype completed the actual material targets.')
  result={'seed':seed,'completed':sim.game.completed,'timed_out':sim.game.timed_out,'error':error,'physical_s':sim.game.t,'source_s':sim.game.t/TIME_FACTOR,'source_score':sim.game.source_score,'benchmark_score':sim.game.score,'produced':dict(sim.game.produced),'shipped':dict(sim.game.shipped),'stock_remaining':sim.stock_remaining,'event_counts':dict(collections.Counter(e['event'] for e in sim.game.events)),'events':sim.game.events}
  Path(f'level8-native-pilot-{seed}.json').write_text(json.dumps(result,indent=2)+'\n');print('FINAL',json.dumps({k:v for k,v in result.items() if k!='events'}),flush=True)
 finally:sim.close()
