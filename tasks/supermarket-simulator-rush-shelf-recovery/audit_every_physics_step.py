"""Observe every exact 8 ms mj_step without altering the simulator or its rules."""
import argparse
import json
import math
from pathlib import Path
import runpy
import sys

LIMITS={"base_translation":.30,"lift":.15,"extension":.40,"base_yaw":109*math.pi/180}
JOINTS=("base_x","base_y","base_yaw","joint_lift","joint_arm_l0","joint_arm_l1","joint_arm_l2","joint_arm_l3")
RESET_TICKS=125

def check_trial(original,plan,seed,rules_off=(),recording=None):
    import mujoco
    import numpy as np
    raw=mujoco.mj_step
    state={"total_integration_ticks":0,"measured_episode_ticks":0,
           "peak_abs_speed":dict.fromkeys(LIMITS,0.),"peak_speed_when_bilaterally_held":dict.fromkeys(LIMITS,0.),
           "speeds_at_reset_peak":dict.fromkeys(LIMITS,0.),"peak_speed_t_s":dict.fromkeys(LIMITS,0.),
           "bilateral_hold_ticks":0,"native_positive_finger_geoms_checked":True}
    indices=[]; prev=None
    def observe(model,data,*args,**kwargs):
        nonlocal indices,prev
        value=raw(model,data,*args,**kwargs)
        state["total_integration_ticks"]+=1
        if not indices:
            indices=[model.jnt_dofadr[model.joint(j).id] for j in JOINTS]
            force_lo=model.actuator_forcerange[:,0].copy()
            force_hi=model.actuator_forcerange[:,1].copy()
            assert np.all(model.actuator_forcelimited)
            state["configured_generalized_force_lower"]=force_lo.tolist()
            state["configured_generalized_force_upper"]=force_hi.tolist()
            state["observed_force_min"]=np.full(len(force_lo),np.inf)
            state["observed_force_max"]=np.full(len(force_lo),-np.inf)
            state["force_bounds_ok"]=True
            state["geom_fingers"]=[model.geom(x).id for x in ("finger_left","finger_right")]
            state["geom_cartons"]=[model.geom(f"carton_{i}").id for i in range(6)]
            state["peak_observed_planar_acceleration_m_s2"]=0.
        f=data.actuator_force
        np.minimum(state["observed_force_min"],f,out=state["observed_force_min"])
        np.maximum(state["observed_force_max"],f,out=state["observed_force_max"])
        state["force_bounds_ok"] &= bool(np.all(f>=np.asarray(state["configured_generalized_force_lower"])-1e-6) and
                                        np.all(f<=np.asarray(state["configured_generalized_force_upper"])+1e-6))
        v=data.qvel
        vb=(v[indices[0]],v[indices[1]])
        vel={"base_translation":math.hypot(*vb),"base_yaw":abs(float(v[indices[2]])),
             "lift":abs(float(v[indices[3]])),"extension":abs(sum(float(v[i]) for i in indices[4:]))}
        if state["total_integration_ticks"]<=RESET_TICKS:
            for k,u in vel.items(): state["speeds_at_reset_peak"][k]=max(u,state["speeds_at_reset_peak"][k])
            prev=vb
            return value
        state["measured_episode_ticks"]+=1
        t=state["measured_episode_ticks"]*.008
        for k,u in vel.items():
            if u>state["peak_abs_speed"][k]:
                state["peak_abs_speed"][k]=u
                state["peak_speed_t_s"][k]=t
        if prev is not None:
            acc=math.hypot(vb[0]-prev[0],vb[1]-prev[1])/.008
            state["peak_observed_planar_acceleration_m_s2"]=max(acc,state["peak_observed_planar_acceleration_m_s2"])
        prev=vb
        left,right=state["geom_fingers"]
        seen={}
        for ct in data.contact:
            a,b=int(ct.geom1),int(ct.geom2)
            if b in (left,right):
                a,b=b,a
            if a in (left,right) and b in state["geom_cartons"]:
                seen[b]=seen.get(b,0) | (1 if a==left else 2)
        if 3 in seen.values():
            state["bilateral_hold_ticks"]+=1
            for k,u in vel.items():
                state["peak_speed_when_bilaterally_held"][k]=max(u,state["peak_speed_when_bilaterally_held"][k])
        return value
    mujoco.mj_step=observe
    try:
        result=original(plan,seed,rules_off,recording=recording)
    finally:
        mujoco.mj_step=raw
    assert state["measured_episode_ticks"]>0
    state["observed_force_min"]=state["observed_force_min"].tolist()
    state["observed_force_max"]=state["observed_force_max"].tolist()
    state["rated_velocity_limits"]=LIMITS
    state["episode_speed_bounds_ok"]=all(state["peak_abs_speed"][k]<=v for k,v in LIMITS.items())
    state["scope"]="All actual 8 ms MuJoCo steps of this observed simulation, including physical generalized actuator-force readings; reset speeds separate. This is not a real robot test."
    state["seed"]=seed;state["plan"]=plan;state["rules_off"]=list(rules_off)
    state["outcome"]={k:result[k] for k in ("completed","timed_out","seconds","source_score","notes")}
    assert abs(result["seconds"]-state["measured_episode_ticks"]*.008)<.001
    assert state["force_bounds_ok"] and state["episode_speed_bounds_ok"],state
    return result,state

def main():
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("--task",type=Path,required=True)
    p.add_argument("--replay-runner",type=Path)
    p.add_argument("--seeds",default="0",help="official replay seed specification")
    p.add_argument("--heldout",type=int,nargs="+")
    p.add_argument("--win-only",type=int,nargs="+")
    a=p.parse_args()
    sys.path.insert(0,str(a.task.resolve()))
    from env import trial
    original=trial.run
    def run(plan,seed,rules_off=(),recording=None):
        result,report=check_trial(original,plan,seed,rules_off,recording)
        with a.out.open("a") as f:f.write(json.dumps(report)+"\n")
        print(f"Per-tick audit seed={seed} plan={plan} rules_off={list(rules_off)} ticks={report['measured_episode_ticks']} speed={report['peak_abs_speed']}",flush=True)
        return result
    if a.replay_runner:
        trial.run=run
        sys.path.insert(0,str(a.replay_runner.resolve().parent))
        sys.argv=[str(a.replay_runner),str(a.task.resolve()),"--replay","--seeds",a.seeds]
        runpy.run_path(str(a.replay_runner),run_name="__main__")
    elif a.heldout:
        for seed in a.heldout:
            r=run("urgent_first",seed)
            assert r["completed"] and r["source_score"]==9.48 and not r["timed_out"]
    elif a.win_only:
        import csv
        table={int(row["seed"]):row for row in csv.DictReader((a.task/"results/trials.csv").open()) if row["condition"]=="win"}
        for seed in a.win_only:
            r=run("urgent_first",seed)
            ref=table[seed]
            assert r["completed"] and r["source_score"]==float(ref["source_score"]) and r["seconds"]==float(ref["seconds"])
            assert r["events"]==[json.loads(l) for l in (a.task/ref["trace_ref"]).read_text().splitlines()]
    else:
        p.error("choose exact replay, heldout, or declared win audit")

if __name__=="__main__": main()
