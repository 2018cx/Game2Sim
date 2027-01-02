"""Actual current source physical negative probes; no direct score mutation, no model plans."""
import sys,collections,json,math
from pathlib import Path
folder=Path(sys.argv[1]);out=Path(sys.argv[2]);sys.path.insert(0,str(folder));from env.factory import Factory
from env.layout import HOVER,SELECTOR
from policies.plans import transfer,pull_output_drawer,open_furnace
from policies.level8 import shortcut,select

def item(w,kind,origin):return next(b for b,a in w.items.items() if a['kind']==kind and a['origin']==origin)
def check_case(name,test):
 w=Factory(42)
 try:
  info=test(w);counts=collections.Counter(e['event'] for e in w.game.events);assert not w.game.completed and w.game.score==0, (name,w.game.score);return {'name':name,'actual_score':w.game.score,'completed':w.game.completed,'actual_elapsed_s':w.game.t,'actual_event_counts':counts,'evidence':info}
 finally:w.close()
def idle(w):w.wait(60);assert not w.game.produced and not w.game.current_recipe;return {'produced':dict(w.game.produced)}
def hover_empty(w):
 for tag in ('ship0','ship2','ore5'):
  x,y=w.xy[tag];w.move(x,y,HOVER);w.grip(True);w.grip(False)
 assert not w.game.shipped;return {'accepted':w.game.delivered}
def wrong_raw(w):
 shortcut(w);wrong=[e for e in w.game.events if e['event']=='unprocessed_delivery'];assert len(wrong)>=3;return {'actual_rejected_raw_inputs':wrong}
def no_fuel(w):
 pull_output_drawer(w);transfer(w,item(w,'ore','ore0'),'ore');w.wait(30);assert not w.game.produced and len(w.game.furnace_input)==1 and w.game.fuel==0;return {'queued_raw':list(w.game.furnace_input),'fuel':w.game.fuel,'produced':dict(w.game.produced)}
def selector_hover(w):
 x,y=SELECTOR;w.move(x+.02,y,HOVER);w.grip(True);w.wait(1);w.grip(False);assert not w.game.current_recipe;assert not any(e['event']=='selector_pressed' for e in w.game.events);return {'native_selector_travel':w.call('getJointState',w.selector,0)[0]}
def no_reagent(w):
 select(w,'belt');w.wait(10);assert not w.game.produced and not w.game.delivered;return {'selected_recipe':w.game.current_recipe,'produced':dict(w.game.produced)}
def held_above_intake(w):
 b=item(w,'ore','ore0');x,y,z=w.pos(b);offset=.010 if folder.name.endswith('gen3') else 0.;
 if folder.name.endswith('gen3'):
  from policies.plans import choose_grasp_route
  offset,dy,transit=choose_grasp_route(w,b,'ore')
 w.move(x,y,HOVER);w.move(x,y,z+offset);w.grip(True);w.move(x,y,HOVER);held=b in w._contacts()[1];assert held;x,y=w.xy['ore'];w.move(x,y,HOVER);w.wait(1);assert not w.game.furnace_input and not w.game.produced;return {'actual_held':held,'queued_raw':list(w.game.furnace_input),'target':'ore','native_tcp_m':w.robot.position()}
checks=[('stands_still',idle),('empty_jaws_ship_hover',hover_empty),('real_wrong_typed_raw_deliveries',wrong_raw),('physical_ore_without_fuel',no_fuel),('selector_without_physical_contact',selector_hover),('selected_recipe_without_materials',no_reagent),('actual_held_raw_above_intake',held_above_intake)];results=[]
for name,test in checks:
 try:r=check_case(name,test);results.append(r);print(name,'PASS',r['actual_event_counts'],flush=True)
 except Exception as e:results.append({'name':name,'error':str(e)});print(name,'FAIL',repr(e),flush=True)
out.write_text(json.dumps({'model':folder.name,'seed':42,'actual_cases':results},indent=2)+'\n');assert len(results)==len(checks) and not any('error' in r for r in results)
