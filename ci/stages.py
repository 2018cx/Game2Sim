import sys
from pathlib import Path
sys.path.insert(0,str(Path('tiago').resolve()))
from env.physics import FieldRobot
from policies import plans
from policies import physical_lookahead
from env.rules import INSTRUMENTS
m=FieldRobot(0)
orig_clone=physical_lookahead.cloned_native
def clone(r):
 q=orig_clone(r)
 if 0 not in r.rule.deployed:
  return q
 orig=q._drive
 def watched(x,y,yaw=None):
  a=orig(x,y,yaw)
  print('DEPTH-DRIVE',round(q.rule.seconds,3),'request',[round(x,4),round(y,4)],'actual',q.base.round(4).tolist(),'held',q.last_hold,'EMF',q.xyz(1).round(4).tolist(),'peak',round(q.peak_hand_tool_N,3),flush=True)
  return a
 q._drive=watched
 return q
physical_lookahead.cloned_native=clone
original_safe=physical_lookahead.physically_safe
def safe(q):
 result=original_safe(q)
 if q.rule.deployed:
  print('SAFE-ENVELOPE',result,'starts',q.rule.seconds,'torso',q.max_robot_speed[3],
        'finger_rates',q.max_robot_speed[11:13].tolist(),'finger_range',
        q.min_finger_position_m.tolist(),q.max_finger_position_m.tolist(),
        'force',q.peak_hand_tool_N,q.peak_hand_fixture_N,flush=True)
 return result
physical_lookahead.physically_safe=safe
for name in ('pickup','place'):
 orig=getattr(plans,name)
 def make(name,fn):
  def diag(q,i,value):
   if i==1:print('BEGIN',name,i,value,q.rule.seconds,q.base.tolist(),flush=True)
   a=fn(q,i,value)
   if i==1:print('RESULT',name,i,value,a,q.rule.seconds,q.last_hold,q.xyz(i).tolist(),q.rule.deployed,flush=True)
   return a
  return diag
 setattr(plans,name,make(name,orig))
try:
 plans.colder_room(m)
 print('FINAL',m.rule.seconds,m.rule.deployed,m.rule.complete,flush=True)
finally:m.close()
