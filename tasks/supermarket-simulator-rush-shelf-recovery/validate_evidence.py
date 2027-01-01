"""Independently validate trial claims or generate separate audit controls."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import hashlib
import json
from pathlib import Path
import statistics

PACKAGE=Path(__file__).resolve().parent


def collect(control):
    label,plan,seed,off=control
    from env.trial import run
    v=run(plan,seed,off)
    ts=[x for x in v["events"] if x["event"]=="checkout_paid"]
    st=[x for x in v["events"] if x["event"]=="shelf_stocked"]
    return {"label":label,"plan":plan,"seed":seed,"rules_off":off,
            "completed":v["completed"],"timed_out":v["timed_out"],"seconds":v["seconds"],
            "receipt_usd":v["source_score"],"stock_count":len(st),
            "red_scan_s":next((x["t"] for x in ts if x["sku"]==0),None),
            "paid_tickets":len(ts),"event_names":[v["event"] for v in v["events"] if v["event"]!="action"],
            "terminal":v["events"][-1]}


def require(ok,why):
    if not ok:
        raise RuntimeError(why)


def generate():
    cases=[
        *(("deadline_calibration","urgent_first",s,("urgent_customer_deadline",)) for s in (9001,9002,9003)),
        *(("deadline_calibration","bulk_first",s,("urgent_customer_deadline",)) for s in (9001,9002,9003)),
        *(("interlock_off","direct_scan",s,("shelf_origin_interlock",)) for s in (0,6,15,9005)),
        *(("new_layout","urgent_first",s,()) for s in (1001,1002)),
        ("alternative","alternate",7,()),
        ("no_op","nothing",0,()),
        ("empty_scanner","empty_scanner",0,()),
        ("wrong_slot","wrong_slot",0,()),
    ]
    with ProcessPoolExecutor(max_workers=4) as pool:
        allrows=list(pool.map(collect,cases))
    for r in allrows:
        label=r["label"]
        if label in ("interlock_off","deadline_calibration","new_layout","alternative"):
            require(r["completed"] and r["receipt_usd"]==9.48,r)
        else:
            require(not r["completed"] and r["receipt_usd"]==0 and r["stock_count"]==0,r)
        if label=="interlock_off":
            require("checkout_credit_without_shelf" in r["event_names"] and r["stock_count"]==5,r)
        if label=="deadline_calibration":
            require(r["red_scan_s"]<34 if r["plan"]=="urgent_first" else r["red_scan_s"]>34,r)
    (PACKAGE/"results/controls.json").write_text(json.dumps(allrows,indent=2)+"\n")
    for row in allrows:
        print(row["label"],row["plan"],row["seed"],row["completed"],row["red_scan_s"],row["seconds"])


def read_jsonl(path,gzip_input=False):
    op=gzip.open if gzip_input else open
    with op(path,"rt",encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def verify(media):
    task=json.loads((PACKAGE/"task.json").read_text())
    table=list(csv.DictReader((PACKAGE/"results/trials.csv").open()))
    wanted={"win","lose","lose_rule_off","shortcut"}
    keyed={(entry["condition"],int(entry["seed"])):entry for entry in table if int(entry["seed"]) in task["seeds"]}
    require(set(keyed)=={(c,s) for c in wanted for s in task["seeds"]},"incomplete four-condition table")
    require(len({x["start"] for x in keyed.values()})==16,"not 16 distinct seeded starts")
    reds=[]
    last_time=[]
    for s in task["seeds"]:
        starts=set()
        for cond in sorted(wanted):
            r=keyed[cond,s]
            ev=read_jsonl(PACKAGE/r["trace_ref"])
            starts.add(r["start"])
            should_win=cond in ("win","lose_rule_off")
            require(bool(int(r["completed"]))==should_win,(s,cond))
            require(bool(int(r["timed_out"]))!=should_win,(s,cond))
            require(float(r["source_score"])==(9.48 if should_win else 0.0),(s,cond))
            require(not r["prohibited_action"],(s,cond))
            e={v["event"] for v in ev}
            require(ev[-1]["event"]==("round_complete" if should_win else "urgent_customer_left"),(s,cond,ev[-1]))
            if cond=="win":
                require(sum(bool(v.get("scored_subgoal")) for v in ev)==8,(s,cond,ev))
                actual_actions={v["action"] for v in ev if v["event"]=="action"}
                require({"drive","grasp","place","scan"}<=actual_actions,(s,cond,actual_actions))
                reds.append(next(v["t"] for v in ev if v["event"]=="checkout_paid" and v["sku"]==0))
                last_time.append(float(r["seconds"]))
            if cond=="shortcut":
                require("direct_scan_blocked" in e,(s,cond))
        require(len(starts)==1,s)
    if media:
        for cond,seed,name in [*(("win",s,f"win-{s:02d}.jsonl.gz") for s in task["seeds"]),("lose",0,"loss-00.jsonl.gz")]:
            r=keyed[cond,seed]
            recording=read_jsonl(media/name,True)
            ev=read_jsonl(PACKAGE/r["trace_ref"])
            require(recording[-1]["t"]==float(r["seconds"]),recording[-1]["t"])
            recovered=[item for frame in recording for item in frame["events"]]
            require(recovered==ev,(name,len(ev),len(recovered)))
            require("body_quat" in recording[-1] and "camera_axes" in recording[-1] and "contacts" in recording[-1],name)
            require(len(recording)>int(19*float(r["seconds"])),(name,len(recording)))
        for name in ("win.mp4","loss.mp4"):
            require((media/name).stat().st_size>100_000,name)
    print(json.dumps({"evaluation_rows":len(keyed),"conditions":dict.fromkeys(sorted(wanted),16),
                      "winning_red_scan_seconds":[min(reds),max(reds)],
                      "winning_termination_seconds":[min(last_time),max(last_time)],
                      "winning_median_seconds":statistics.median(last_time),
                      "full_recordings_checked":17 if media else 0},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--generate-controls",action="store_true")
    p.add_argument("--media",type=Path)
    a=p.parse_args()
    if a.generate_controls:
        generate()
    else:
        verify(a.media)


if __name__=="__main__":
    main()
