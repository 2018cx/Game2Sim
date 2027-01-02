"""Stage logging only; uses exact candidate, not part of release."""
import json,time
from env.physics import FieldRobot
from policies import plans,physical_lookahead
m=FieldRobot(0)
f=m.rule.record
def record(name,**fields):
 f(name,**fields)
 if name not in ('action','grip_contact','grip_contact_lost'):
  print('LIVE',time.monotonic(),m.rule.seconds,name,json.dumps(fields),flush=True)
m.rule.record=record
clone=physical_lookahead.cloned_native
n=0
def traced_clone(*a,**kw):
 global n
 n+=1
 print('PREVIEW',time.monotonic(),m.rule.seconds,n,flush=True)
 return clone(*a,**kw)
physical_lookahead.cloned_native=traced_clone
try:
 plans.colder_room(m);m.rule.stop()
 print('FINAL',json.dumps({'seconds':m.rule.seconds,'completed':m.rule.complete,'timed_out':m.rule.timed_out,'journal':m.journal(),'events':m.rule.events}),flush=True)
finally:m.close()
