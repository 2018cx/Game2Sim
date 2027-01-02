"""Actual model-specific physical sign, restock and held-scan. Test deliberate
floor drop versus legitimate correct tray support, no direct state changes."""
from env.market import Market,SAFE_Z
from policies.plans import sign_press,restock,pickup,station,at,confirm_checkout,checkout
from env.scene import SX,YROWS,SCAN,PACKS
import json,sys
mode=sys.argv[1]
m=Market(0)
try:
 sign_press(m);assert m.rule.opened
 restock(m,0)
 if mode=="legit":
  checkout(m,0)
 else:
  # TIAGo needs the same mechanically valid pickup geometry as the
  # reference checkout, otherwise the carton can drop before the reader and
  # the guard is not challenged. This selects real physical grasp via the
  # existing independent clone-native controller, not any hidden score.
  import policies.plans as plans
  if hasattr(plans,"checkout_motion"):
   from policies.mechanical_checkout import choose
   from env.market import GRIP_Z
   poses=((GRIP_Z-.020,.018),(GRIP_Z-.010,.010),(GRIP_Z,0.),(GRIP_Z-.015,.026),(GRIP_Z-.005,.018),(GRIP_Z-.020,.006))
   pose=choose(m,0,True,lambda trial,g:plans.checkout_motion(trial,0,True,g),poses)
   assert pose is not None,"no actual mechanically feasible scanner path"
   assert pickup(m,(SX,YROWS[0]),pose),"actual pickup failed"
  else:
   pickup(m,(SX,YROWS[0]))
  station(m,SCAN[:2]);at(m,SCAN[:2],SAFE_Z,"reach");at(m,SCAN[:2],SCAN[2],"scan")
  assert any(e["event"]=="checkout_scanned" for e in m.rule.events),"actual held scan not reached"
  m.grip(False);m.wait(.75);confirm_checkout(m)
 events=[e for e in m.rule.events if e["event"]!="action"]
 print(json.dumps(dict(mode=mode,paid=sorted(m.rule.paid),gross=m.rule.receipts_cents,pending=m.rule.pending,
   carton_xyz=m.xyz(0).tolist(),target=PACKS[0],actual_contact_pairs=[list(z) for z in m.contacts() if 'carton_0' in z],
   sign_peak=m.day.peak_travel,sign_excursion=m.day.peak_excursion,events=events),indent=2))
finally:m.close()
