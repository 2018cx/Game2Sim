"""Read every actual post-solver Panda velocity; preserve raw tick data, including collisions."""
import argparse,collections,csv,gzip,json,math,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pybullet as p
from env.room import Room,ARM,FINGERS,HZ
from env.trial import run

LINKS=(*ARM,*FINGERS)
# Pinned Panda URDF joint limits, except Franka Hand manual's lower finger limit.
LIMITS=(2.175,2.175,2.175,2.175,2.610,2.610,2.610,.050,.050)
EPSILON=1e-4
CASE={
 "win":("win",()),"lose":("lose",()),"lose_rule_off":("lose",("requested_finish",)),
 "shortcut":("shortcut",()),"air_swipe":("air_swipe",()),
 "air_swipe_rule_off":("air_swipe",("stain0_contact_required",)),
}

def audit(case,seed,destination):
    plan,rules=CASE[case]
    ticks=0;above=[0]*9;material=[0]*9;maxima=[(0.,0,"reset")]*9;detail=[]
    contexts=collections.Counter();names=[];reported_steps=[]
    native=Room.call
    with gzip.open(destination/"native-rates-{}-{}.csv.gz".format(case,seed),"wt",compresslevel=1,newline="") as fh:
        writer=csv.writer(fh)
        def checked(self,n,*args,**kw):
            nonlocal ticks
            result=native(self,n,*args,**kw)
            if n!="stepSimulation":return result
            ticks+=1
            reported_steps.append(self.steps)
            joints=p.getJointStates(self.hand,LINKS,physicsClientId=self.id)
            assert len(joints)==len(LINKS)
            v=[j[1] for j in joints];action=self.action["tool"]
            if not names:
                names.extend(p.getJointInfo(self.hand,j,physicsClientId=self.id)[1].decode() for j in LINKS)
                writer.writerow(("solver_tick","action_clock_tick","action",*names))
            writer.writerow((ticks,self.steps,action,*v))
            hit=[]
            for i,(velocity,limit) in enumerate(zip(v,LIMITS)):
                q=abs(velocity);assert math.isfinite(q)
                if q>maxima[i][0]:maxima[i]=(q,ticks,action)
                if q>limit:above[i]+=1
                if q>limit+EPSILON:material[i]+=1;hit.append(i)
            if hit:
                contacts=p.getContactPoints(bodyA=self.hand,physicsClientId=self.id)
                context=tuple(sorted({min(c[3],c[4]) if c[1]==c[2] else c[3] for c in contacts if c[9]>.1}))
                for j in hit:contexts[(names[j],action,str(context))]+=1
                if len(detail)<20:
                    detail.append({"solver_tick":ticks,"clock_tick":self.steps,"action":self.action,
                                   "violating_joint_rates":{names[i]:v[i] for i in hit},
                                   "significant_contacts":[{"link":c[3],"other_body":c[2],"other_link":c[4],"force_n":c[9]}
                                                           for c in contacts if c[9]>.1]})
            return result
        with patch.object(Room,"call",checked):
            r=run(plan,seed,rules)
    # Exactly the 40 initialized settle ticks plus each 240 Hz action tick.
    assert reported_steps[:40]==[0]*40 and reported_steps[40:]==list(range(1,reported_steps[-1]+1))
    assert abs(reported_steps[-1]/HZ-r["seconds"])<=.000051
    measured={name:{"limit":limit,"maximum_absolute":maximum[0],"tick_of_maximum":maximum[1],
                    "action_of_maximum":maximum[2],"above_limit_ticks":n,"above_numeric_tolerance_ticks":bad}
              for name,limit,maximum,n,bad in zip(names,LIMITS,maxima,above,material)}
    return {"condition":case,"seed":seed,"solver_ticks":ticks,"rate_hz":HZ,"whole_trial_s":r["seconds"],
            "score":r["benchmark_score"],"completed":r["completed"],"timed_out":r["timed_out"],
        "state_events":[e for e in r["events"] if e["event"]!="command"],"limits_and_measured_rates":measured,
            "contact_related_excesses":{"/".join(k):n for k,n in contexts.items()},"first_excess_tick_examples":detail,
            "numerical_tolerance_in_native_rate_units":EPSILON,
            "total_genuine_over_limit_joint_ticks":sum(material)}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--seed",default=102,type=int)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--cases",default="win,lose,lose_rule_off,shortcut")
    ap.add_argument("--strict",action="store_true");a=ap.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    all_audits=[audit(c,a.seed,a.out) for c in a.cases.split(",")]
    print(json.dumps(all_audits,indent=2))
    if a.strict and any(r["total_genuine_over_limit_joint_ticks"] for r in all_audits):sys.exit(1)

if __name__=="__main__":main()
