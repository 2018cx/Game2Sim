"""Owner-side exact current full-day model runner. Inputs only public actions.
No reference policy imported or executed. Fixed batch receives public numbers
each call and real native pixels on explicit observe; actual full native raw.
"""
import argparse,base64,hashlib,json,os,pathlib,sys
p=argparse.ArgumentParser()
p.add_argument('--robot',choices=('stretch','tiago','leap'),required=True)
p.add_argument('--actions',type=pathlib.Path,required=True)
p.add_argument('--out',type=pathlib.Path,required=True)
p.add_argument('--seed',type=int,default=0)
p.add_argument('--all-images',action='store_true')
p.add_argument('--task',type=pathlib.Path,required=True)
p.add_argument('--expected',required=True)
p.add_argument('--model-label',required=True)
a=p.parse_args();a.actions=a.actions.resolve();a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=False)
root=a.task.resolve()
repo=pathlib.Path(__file__).resolve().parents[2];sys.path.insert(0,str(repo/'skills/game2sim/scripts'));import trials
assert trials.code_of(root,trials.load_task(root))==a.expected
sys.path.insert(0,str(root));os.chdir(root)
from env.market import Market,output
from env.agent import call
from env.scene import COLOR_NAMES
from env.rules import URGENT_DEADLINE
actions=json.loads(a.actions.read_text())
if not isinstance(actions,list) or len(actions)>900 or any(not isinstance(x,dict) or set(x)!= {'tool','args'} for x in actions):raise ValueError("bad or excessive public action list")
(a.out/'submitted-actions.json').write_text(json.dumps(actions,indent=2))
def persist(o,index):
 if 'png_b64' in o:
  raw=base64.b64decode(o.pop('png_b64'));fn=f'step-{index:03d}-{o["camera"]}.png';(a.out/fn).write_bytes(raw);o['image_file']=fn;o['image_sha256']=hashlib.sha256(raw).hexdigest()
 return o
with output(a.out/'actual-recording.jsonl.gz') as writer:
 m=Market(a.seed,recording=writer);native=m.observe
 state={'pixels':a.all_images}
 def observation(cam):
  if state['pixels']:
   result=native(cam)
   m.close()
   return result
  rule=m.rule
  return {"camera":cam,"image_omitted_for_fixed_batch":True,
    "proprioception":{"base_xy_m":m.base.round(4).tolist(),"base_yaw_rad":float(m.data.qpos[m.qpos_indices[2]]),"extension_lift_m":m.arm.round(4).tolist(),"joint_positions":m.data.qpos[m.qpos_indices].round(4).tolist()},
    "receiving_manifest":[COLOR_NAMES[i] for i in m.manifest],
    "register":{"clock_s":round(rule.seconds,3),"urgent_deadline_s":None if rule.open_time is None else rule.open_time+URGENT_DEADLINE,
      "urgent_ticket":"red","standard_ticket":"purple","stock_placements":len(rule.stocked),"day_clock":rule.day_clock,
      "store_open":rule.opened and not rule.closed,"customer_ready":sorted(rule.customer_ready),"customer_exited":sorted(rule.customer_exited),
      "customer_departed":sorted(rule.departed),"day_elapsed_s":round(rule.trading_seconds,3),"day_closed":rule.closed,
      "day_ledger":next((e for e in reversed(rule.events) if e['event']=='day_ledger'),None),
      "paid_tickets":["red" if i==0 else "purple" for i in sorted(rule.paid)],"pending_payment":None if rule.pending is None else ("red" if rule.pending==0 else "purple"),
      "card_button_travel_m":round(float(m.data.qpos[m.payment_detector.joint_qadr]),6),
      "receipts_cents":rule.receipts_cents,"complete":rule.completed,"ended":rule.over}}
 m.observe=observation
 history=[]
 try:
  for i,msg in enumerate(actions):
   if m.rule.over:break
   state['pixels']=a.all_images or msg['tool']=='observe'
   try:o=call(m,msg)
   except (TypeError,ValueError) as exc:o={'error':str(exc)}
   history.append(dict(index=i,command=msg,observation=persist(o,i)))
   (a.out/'public-feedback.json').write_text(json.dumps(history,indent=2))
  m.rule.stop()
 finally:
  m.write_frame()
  # Native final picture from actual terminal; do not manipulate state.
  try:
   state['pixels']=True
   persist(m.observe('nav'),len(history))
  except Exception as e:
   (a.out/'final-image-error.txt').write_text(str(e))
  m.close()
  actual=dict(robot=a.robot,model_label=a.model_label,runtime=a.expected,seed=a.seed,completed=m.rule.completed,timed_out=m.rule.timed_out,gross=m.rule.receipts_cents,
   seconds=m.rule.seconds,stocked=sorted(m.rule.stocked),paid=sorted(m.rule.paid),events=m.rule.events,start=m.start,
   day_closed=m.rule.closed,day_clock=m.rule.day_clock,sign_peak=m.day.peak_travel,sign_excursion=m.day.peak_excursion,motor_audit=m.motor_audit())
  (a.out/'private-actual-result.json').write_text(json.dumps(actual,indent=2))
  public={k:actual[k] for k in ('robot','model_label','runtime','seed','completed','timed_out','gross','seconds','day_closed','day_clock')}
  public['scored_subgoals']=[e for e in actual['events'] if e.get('scored_subgoal')]
  public['day_ledger']=next((e for e in actual['events'] if e['event']=='day_ledger'),None)
  public['batch_camera_mode']='all actual native pixels' if a.all_images else 'actual native pixels on explicit observe and final; public numbers every call'
  (a.out/'public-result.json').write_text(json.dumps(public,indent=2))
  print(json.dumps(public))
