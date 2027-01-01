"""Check official table, exact trace events and independent controls."""
import argparse,csv,gzip,json
from pathlib import Path
from env.rules import case
from env.trial import run
T=Path(__file__).parent
def read(p,compressed=False):
 with (gzip.open if compressed else open)(p,"rt") as f:return [json.loads(l) for l in f]
def validate(media=None):
 rows=list(csv.DictReader((T/"results/trials.csv").open()))
 assert len(rows)==64
 starts={i:set() for i in range(16)}
 for r in rows:
  seed=int(r["seed"]);cond=r["condition"];starts[seed].add(r["start"])
  events=read(T/r["trace_ref"]);success=cond in ("win","lose_rule_off")
  assert int(r["completed"])==success and not int(r["timed_out"]) and float(r["source_score"])==(100 if success else 0) and not r["prohibited_action"],r
  if success:
   assert events[-1]["guess"]==case(seed)[1] and events[-1]["corroborated"]
   assert len([e for e in events if e.get("scored_subgoal")])==8
   assert {"drive","grasp","place"}<={e["action"] for e in events if e["event"]=="action"}
  if cond=="lose":assert sum(e["event"]=="evidence_observed" for e in events)==0
  if media and (cond=="win" or (cond=="lose" and seed==0)):
   p=media/("loss-00.jsonl.gz" if cond=="lose" else f"win-{seed:02}.jsonl.gz")
   frames=read(p,True);assert [e for f in frames for e in f["events"]]==events
   assert len(frames)>=19*float(r["seconds"])
   assert frames[-1]["score"]==(100 if success else 0)
 assert all(len(v)==1 for v in starts.values()) and len({next(iter(v)) for v in starts.values()})==16
 print("64 official rows, retained genuine negative traces; exact 17 recording events verified" if media else "64 official rows")
def controls():
 from env.physics import FieldRobot
 out=[]
 for s in (1001,1002):
  r=run("colder_room",s);assert r["completed"];out.append({"kind":"new_seed","seed":s,"result":r["completed"],"seconds":r["seconds"]})
 shade_seed=next(s for s in range(16) if case(s)[1]=="Shade")
 r=run("guess",shade_seed,("require_evidence",));assert r["completed"] and any(e["event"]=="uncorroborated_credit" for e in r["events"])
 out.append({"kind":"guess_gate_off","seed":shade_seed,"result":True,"events":r["events"]})
 g=FieldRobot(7)
 g.drive(-.79,.12);g.arm_to(-.61,0,.97,"scan");g.wait(.3)
 assert not g.journal()["survey_c"]
 out.append({"kind":"no_thermometer","seed":7,"surveys":g.journal()["survey_c"]})
 g.close()
 (T/"results/controls.json").write_text(json.dumps(out,indent=2)+"\n")
 print(json.dumps(out))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--media",type=Path);p.add_argument("--controls",action="store_true");a=p.parse_args()
 controls() if a.controls else validate(a.media)
