"""Independent cross-check of actual official results and complete captures."""
import csv,gzip,hashlib,json,math,sys
from pathlib import Path
from collections import Counter,defaultdict
base=Path(__file__).resolve().parents[1];root=Path(sys.argv[1])
rows=list(csv.DictReader((base/"results/trials.csv").open()))
assert len(rows)==64
assert len({r["code"] for r in rows})==1
by=defaultdict(dict)
proof={}
goals={"unlock_left","unlock_right","lid_parked","old_removed","spare_installed","lid_installed","lock_left","lock_right","order_complete"}
for r in rows:
 c=r["condition"];s=int(r["seed"]);assert s not in by[c]
 by[c][s]=r
 events=[json.loads(x) for x in (base/r["trace_ref"]).read_text().splitlines()]
 done=c in ("win","lose_rule_off")
 expected=100 if done else 800/9 if c=="lose" else 0
 assert int(r["completed"])==int(done) and not int(r["timed_out"])
 assert math.isclose(float(r["benchmark_score"]),expected,abs_tol=1e-6)
 cnt=Counter(e["event"] for e in events)
 if c!="shortcut":
  press=[e for e in events if e["event"]=="control_pressed"]
  assert len(press)==5 and all(e["deflection_m"]>.008 and e["contact_s"]>=.06 for e in press)
  assert goals-{"order_complete"}<=set(cnt)
  assert sum(cnt["order_complete"] for _ in range(1))==int(done)
  assert not cnt["incomplete_assembly_submission"]
 else:assert cnt["under_condition_submission"]==1 and cnt["control_pressed"]==1
 if c=="win":
  f=root/f"win-{s}.jsonl.gz"
  with gzip.open(f,"rt") as stream:ss=[json.loads(l) for l in stream]
  assert ss[0]["t"]==0 and abs(ss[-1]["t"]-float(r["seconds"]))<.001
  assert ss[-1]["source_score"]==1 and ss[-1]["benchmark_score"]==100
  assert ss[-1]["events"][-1]["event"]=="trial_end"
  assert any(x["held"] for x in ss) and any(x["contacts"] for x in ss)
  assert all(len(x["joints"])==9 and len(x["button_joints"])==3 for x in ss)
  proof[f.name]={"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"frames":len(ss),"seconds":float(r["seconds"])}
assert len(by)==4 and all(set(v)==set(range(81,97)) for v in by.values())
for s in range(81,97):assert len({v[s]["start"] for v in by.values()})==1
assert len({v["start"] for v in by["win"].values()})==16
print(json.dumps({"code":rows[0]["code"],"commit":rows[0]["commit"],"counts":{k:sum(int(r["completed"]) for r in v.values()) for k,v in by.items()},"recordings":proof,"win_times":[min(float(r["seconds"]) for r in by["win"].values()),max(float(r["seconds"]) for r in by["win"].values())]},indent=2))
