"""Challenge the causal interpretation of the complete calibrated four-plan matrix."""
import argparse
import csv
import json
from pathlib import Path

from env.rules import URGENT_DEADLINE, TIME_LIMIT

def events(path):
    return [json.loads(l) for l in path.read_text().splitlines()]

def main(task):
    rows=list(csv.DictReader((task/"results/trials.csv").open()))
    keys={(r["condition"],int(r["seed"])):r for r in rows}
    conditions=("win","lose","lose_rule_off","shortcut")
    assert len(keys)==64==len(rows)
    assert set(keys)=={(p,i) for p in conditions for i in range(16)}
    findings=[]
    for seed in range(16):
        records={p:keys[p,seed] for p in conditions}
        assert len({r["start"] for r in records.values()})==1
        result={"seed":seed,"conditions":{}}
        for name,row in records.items():
            xs=events(task/row["trace_ref"])
            assert xs and all(a["t"]<=b["t"] for a,b in zip(xs,xs[1:]))
            assert abs(xs[-1]["t"]-float(row["seconds"]))<.01
            stocks=[x for x in xs if x["event"]=="shelf_stocked"]
            pays=[x for x in xs if x["event"]=="checkout_paid"]
            blocked=[x for x in xs if x["event"]=="direct_scan_blocked"]
            acted={x.get("action") for x in xs if x["event"]=="action"}
            scored=[x for x in xs if x.get("scored_subgoal")]
            semantic=[]
            if "drive" in acted: semantic.append("driving")
            if "grasp" in acted and any(x["event"]=="grip_contact" for x in xs): semantic.append("grasping")
            if {"place","release"}<=acted and stocks: semantic.append("placing")
            if "scan" in acted and pays: semantic.append("optical_scanning")
            assert not any(x["event"]=="checkout_credit_without_shelf" for x in xs)
            if name in ("win","lose_rule_off"):
                assert [x["sku"] for x in stocks]==list(range(6))
                assert all(x["slot"]==x["sku"] for x in stocks)
                assert [x["sku"] for x in pays]==[0,5]
                assert sum(x["cents"] for x in pays)==948
                assert not blocked and xs[-1]["event"]=="round_complete"
                assert row["completed"]=="1" and row["timed_out"]=="0"
                assert len(scored)==8 and len(semantic)>=3
                assert xs[-1]["t"]<TIME_LIMIT
                assert stocks[-1]["t"]<=pays[-1]["t"]
                if name=="win":
                    assert pays[0]["t"]<URGENT_DEADLINE and stocks[0]["t"]<pays[0]["t"]<stocks[1]["t"]
                else:
                    assert pays[0]["t"]>URGENT_DEADLINE and stocks[-1]["t"]<pays[0]["t"]
            else:
                assert not pays and xs[-1]["event"]=="urgent_customer_left"
                assert xs[-1]["t"]==URGENT_DEADLINE
                assert row["completed"]=="0" and row["timed_out"]=="1"
                if name=="shortcut":
                    assert any(x["sku"]==0 for x in blocked)
                else:
                    assert not blocked
            result["conditions"][name]={"terminal":xs[-1]["event"],"terminal_t":xs[-1]["t"],
                                         "stock_order":[x["sku"] for x in stocks],
                                         "receipt_times":{str(x["sku"]):x["t"] for x in pays},
                                         "blocked_scan_count":len(blocked),"scored_subgoals":len(scored),"semantic_action_types":semantic}
        findings.append(result)
    return {"exact_trial_rows":64,"deadline_s":URGENT_DEADLINE,"horizon_s":TIME_LIMIT,
            "same_seed_start_state_verified":True,"causal_ordering_verified":True,"seeds":findings}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    a.out.write_text(json.dumps(main(a.task),indent=2)+"\n")
    print("All 64 measured traces pass causal scheduling, detector, same-seed reset, and shortcut checks.")
