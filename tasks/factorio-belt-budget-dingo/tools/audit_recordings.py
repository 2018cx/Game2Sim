"""Check independently generated full-state evidence against official result rows."""
import csv, gzip, hashlib, json, sys
from pathlib import Path
from collections import Counter
task=Path(__file__).resolve().parents[1]
rows=list(csv.DictReader((task/"results/trials.csv").open()))
code={r["code"] for r in rows};assert len(rows)==64 and len(code)==1
target={"win":16,"lose":0,"lose_rule_off":16,"shortcut":0}
counts={c:sum(r["completed"]=="1" for r in rows if r["condition"]==c) for c in target}
assert counts==target and all(r["timed_out"]=="0" for r in rows)
assert len({(r["condition"],r["seed"],r["trial"]) for r in rows})==64
path=task/"downloads"/"recordings"
out={"official_code":next(iter(code)),"counts":counts,"recordings":{}}
for row in [r for r in rows if r["condition"]=="win"]:
    seed=int(row["seed"]); f=path/f"win-{seed}.jsonl.gz"
    with gzip.open(f,"rt") as g: frames=[json.loads(line) for line in g]
    t=[r["t"] for r in frames]; assert all(a<=b for a,b in zip(t,t[1:])) and t[0]==0
    assert abs(t[-1]-float(row["seconds"]))<.0011 and t[-1]>0
    assert abs(frames[0]["base_x_m_yaw_rad"][0]+.24)<.002
    assert abs(frames[-1]["base_x_m_yaw_rad"][0]+.095)<.004
    assert frames[-1]["benchmark_score"]==100 and frames[-1]["source_score"]==4
    all_events=[e for r in frames for e in r["events"]]
    evidence=[json.loads(x) for x in (task/row["trace_ref"]).read_text().splitlines()]
    assert all_events==evidence
    assert any(r["held"] and r["contacts"] for r in frames)
    assert max(b-a for a,b in zip(t,t[1:]))<=.0501
    counted_holds=0
    for fr in frames:
        for held in fr["held"]:
            fingers=set()
            for a,b,link_a,link_b,_,_,normal in fr["contacts"]:
                if normal<.03: continue
                if a=="clearpath_dingo_d_franka_panda" and b==held: fingers.add(link_a)
                if b=="clearpath_dingo_d_franka_panda" and a==held: fingers.add(link_b)
            assert {11,12} <= fingers,(seed,fr["t"],held,fingers)
            counted_holds+=1
    assert counted_holds>0
    def keymax(key,i):return max(abs(r[key][i]) for r in frames)
    r={"frames":len(frames),"seconds":t[-1],"held_frames":sum(bool(x["held"]) for x in frames),"opposed_contact_object_frames":counted_holds,
       "sha256":hashlib.sha256(f.read_bytes()).hexdigest(),
       "max_ideal_wheel_m_s":max(abs(fr["base_velocity_m_s_yaw_rad_s"][0])+0.2261616*abs(fr["base_velocity_m_s_yaw_rad_s"][1]) for fr in frames),
       "max_vx_m_s":keymax("base_velocity_m_s_yaw_rad_s",0),
       "max_wz_rad_s":keymax("base_velocity_m_s_yaw_rad_s",1),
       "max_force_N":keymax("base_motor_N_yaw_Nm",0),"max_yaw_torque_Nm":keymax("base_motor_N_yaw_Nm",1)}
    out["recordings"][seed]=r
out["total_full_state_frames"]=sum(x["frames"] for x in out["recordings"].values())
out["observed_absolute_peaks"]={k:max(r[k] for r in out["recordings"].values()) for k in ("max_vx_m_s","max_wz_rad_s","max_force_N","max_yaw_torque_Nm","max_ideal_wheel_m_s")}
assert out["observed_absolute_peaks"]["max_force_N"]<115.001
assert out["observed_absolute_peaks"]["max_yaw_torque_Nm"]<30.001
assert out["observed_absolute_peaks"]["max_ideal_wheel_m_s"]<1.3
print(json.dumps(out,indent=2))
