"""One-decision wall-contact rule A/B. Raw paired trajectories are reproducible evidence."""
import argparse,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.trial import run

def main(seed,out):
    out.mkdir(exist_ok=True,parents=True)
    report={};commands={}
    for key,rules in (("guard_on",()),("guard_off",("stain0_contact_required",))):
        path=out/f"air-swipe-{key}-{seed}.jsonl.gz"
        r=run("air_swipe",seed,rules,recording=path)
        assert not r["timed_out"],r
        data=r["events"];commands[key]=[e for e in data if e["event"]=="command"]
        counts={k:sum(e["event"]==k for e in data) for k in (
            "trash_collected","stain_removed","patch_painted","submit_button","incomplete_submission",
            "work_order_completed","diagnostic_proximity_only_stain")}
        with gzip.open(path,"rt") as f:
            raw_contact_count=0; final=None
            for line in f:
                s=json.loads(line); final=s
                raw_contact_count+=sum(set(c[:2])=={"cloth","stain0"} and c[-1]>=.10 for c in s["contacts"])
        assert raw_contact_count==0,(key,raw_contact_count)
        assert counts["submit_button"]==1 and counts["trash_collected"]==3 and counts["patch_painted"]==4,counts
        assert r["completed"]==bool(rules) and r["benchmark_score"]==(100 if rules else 90),(r["completed"],r["benchmark_score"],counts)
        assert counts["stain_removed"]==(3 if rules else 2) and counts["diagnostic_proximity_only_stain"]==bool(rules),counts
        assert counts["work_order_completed"]==bool(rules) and counts["incomplete_submission"]!=bool(rules),counts
        report[key]={"score":r["benchmark_score"],"completed":r["completed"],"seconds":r["seconds"],
                     "counts":counts,"stain0_sampled_real_contact_count":raw_contact_count,"rule_overrides":rules,
                     "end_progress":{"trash":final["trash"],"stains":final["stains"],"paint":final["paint"]}}
    assert commands["guard_on"]==commands["guard_off"],"commands differ unexpectedly"
    assert report["guard_on"]["seconds"]==report["guard_off"]["seconds"], report
    return {"seed":seed,"plan":"air_swipe","evidence":report,
            "note":"The reference attempts the same physically held cloth sweep at standoff, does all other work and presses the real button. Only the single stain0 contact criterion is relaxed in the counterfactual; public model entrypoints provide no override."}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--seed",type=int,default=101);p.add_argument("--out",type=Path,required=True)
    x=p.parse_args();print(json.dumps(main(x.seed,x.out),indent=2))
