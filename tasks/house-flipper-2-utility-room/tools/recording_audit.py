"""Validate the direct 64-trial controls and every byte-readable full recording."""
import argparse,csv,gzip,hashlib,json,math,re
from pathlib import Path
from zipfile import ZipFile

CLI=argparse.ArgumentParser()
CLI.add_argument("recordings",type=Path)
CLI.add_argument("expected_code",help="official full runtime hash from trials.py")
p=CLI.parse_args()
root=Path(__file__).resolve().parents[1]
expected={"win":(1,100,""),"lose":(0,60,"wrong_finish_submission"),
          "lose_rule_off":(1,100,""),"shortcut":(0,0,"incomplete_submission")}
with (root/"results/trials.csv").open(newline="") as fp:
 rows={(row["condition"],int(row["seed"])):row for row in csv.DictReader(fp)}
assert set(rows)=={(c,s) for c in expected for s in range(101,117)},set(rows)
for (condition,seed),row in rows.items():
 completion,score,prohibited=expected[condition]
 assert row["code"]==p.expected_code and row["timed_out"]=="0",row
 assert int(row["completed"])==completion and float(row["benchmark_score"])==score,row
 assert float(row["source_score"])==completion and row["prohibited_action"]==prohibited,row
runs=[]
with ZipFile(p.recordings) as z:
 assert z.testzip() is None
 assert len(z.namelist())==17 and set(z.namelist())=={*(f"win-{s}.jsonl.gz" for s in range(101,117)),"lose-102.jsonl.gz"}
 for name in sorted(z.namelist()):
  condition,seed=re.fullmatch(r"(win|lose)-(\d+)\.jsonl\.gz",name).groups()
  row=rows[(condition,int(seed))]
  end=[];n=0;prior=-1.;held=0
  with gzip.GzipFile(fileobj=z.open(name)) as fi:
   for b in fi:
    s=json.loads(b);t=s["t"]
    assert t>=prior and len(s["joints"])==9 and set(s["camera"])=={"overview","wrist","shop"}
    assert len(s["poses"])==6 and math.isfinite(t)
    prior=t;n+=1;held+=bool(s["held"])
    end.extend(e for e in s["events"] if e["event"]=="trial_end")
  assert n>=1000 and held and len(end)==1,(name,n,held,end)
  assert abs(t-float(row["seconds"]))<=.00051 and abs(end[0]["t"]-t)<.00051,(name,t,row["seconds"],end)
  assert int(s["source_score"])==int(row["source_score"]) and float(s["benchmark_score"])==float(row["benchmark_score"])
  assert end[0]["completed"]==bool(int(row["completed"]))
  runs.append({"recording":name,"frames":n,"held_payload_frames":held,"terminal_time_s":t,"score":s["benchmark_score"]})
print(json.dumps({"code":p.expected_code,"official_trials":len(rows),"recordings_zip_sha256":hashlib.file_digest(p.recordings.open("rb"),"sha256").hexdigest(),"recordings":runs},indent=2))
