import json,sys,time
from env.market import Market
from policies import plans
plan=sys.argv[1] if len(sys.argv)>1 else "urgent_first"
seed=int(sys.argv[2]) if len(sys.argv)>2 else 0
rule_off=("urgent_customer_deadline",) if len(sys.argv)>3 and sys.argv[3]=="off" else ()
m=Market(seed,rule_off)
try:
 f=getattr(plans,plan);f(m);m.rule.stop()
 print(json.dumps(dict(plan=plan,seed=seed,completed=m.rule.completed,timed_out=m.rule.timed_out,seconds=m.rule.seconds,gross=m.rule.receipts_cents,events=m.rule.events,sign_peak=m.day.peak_travel,sign_excursion=m.day.peak_excursion,motor_audit=m.motor_audit()),indent=2))
finally:m.close()
