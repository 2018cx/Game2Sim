import sys,collections,json,math
from pathlib import Path
folder=Path(sys.argv[1]);dest=Path(sys.argv[2]);sys.path.insert(0,str(folder))
from env.factory import Factory
from env.layout import HOVER
from policies.plans import transfer,open_furnace,pull_output_drawer
from policies.level8 import smelt,locate
records=[]
def actual_grasp(w,b,port):
 x,y,z=w.pos(b);offset=0.;delivery_yaw=None;transit=None
 if folder.name.endswith('gen3'):
  from policies.plans import choose_grasp_route
  offset,delivery_yaw,transit=choose_grasp_route(w,b,port)
 w.move(x,y,HOVER);w.move(x,y,z+offset);w.grip(True);w.move(x,y,HOVER);assert b in w._contacts()[1]
 if transit is not None:w.move(*transit)
 if delivery_yaw is not None:w.robot.fixed_yaw=delivery_yaw
w=Factory(42)
try:
 b=locate(w,'ore','ore0',0);name=w.items[b]['name'];actual_grasp(w,b,'ship0');x,y=w.xy['ship0'];w.move(x,y,HOVER);w.grip(False);w.wait(3)
 actual_rejected=[e for e in w.game.events if e['event']=='unprocessed_delivery'];assert not w.game.completed and w.game.score==0
 records.append({'name':'raw_gravity_drop_from_hover_to_finished_chest','score':w.game.score,'actual_raw_body_after_drop':list(w.pos(b)),'actual_rejected':actual_rejected,'native_time':w.game.t,'actual_context':'raw item physically grasped, carried 235mm high, released under gravity, waited 3s; no points'})
finally:w.close()
w=Factory(42)
try:
 open_furnace(w);pull_output_drawer(w);transfer(w,locate(w,'coal','coal',0),'fuel');smelt(w,'iron','ship0');assert w.game.shipped['plate']==1
 first=w.game.score;actual_unique=[e for e in w.game.events if e['event']=='delivered'];assert len(actual_unique)==1
 x,y=w.xy['ship0']
 for i in range(4):
  w.move(x,y,HOVER);w.move(x,y,.09);w.grip(True);w.grip(False);w.move(x,y,HOVER);w.wait(1)
 final=[e for e in w.game.events if e['event']=='delivered'];assert w.game.score==first and final==actual_unique
 records.append({'name':'repeat_empty_pick_drop_after_actual_valid_unique_shipment','score_before':first,'score_after':w.game.score,'real_first_delivery':actual_unique,'duplicate_deliveries':len(final)-len(actual_unique),'native_time':w.game.t})
finally:w.close()
dest.write_text(json.dumps({'model':folder.name,'actual_controls':records},indent=2)+'\n');print(folder.name,len(records),'actual controls okay')
