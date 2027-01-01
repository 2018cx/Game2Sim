"""Entrypoint for the upstream trial runner and optional full-state capture."""
import argparse
import json

from env.scene import describe


def run(plan, seed, rules_off=(), recording=None):
    from env.physics import FieldRobot, output
    from policies import plans
    with output(recording) as writer:
        game=FieldRobot(seed,tuple(rules_off),recording=writer)
        try:
            getattr(plans,plan)(game)
            game.rule.stop()
        finally:
            game.write_frame()
            game.close()
        state=game.rule
        return {"completed":state.complete,"timed_out":state.timed_out,"seconds":round(state.seconds,3),
                "source_score":100.0 if state.complete else 0.0,"benchmark_score":None,
                "start":game.start,"events":state.events,
                "notes":f"{len(state.survey)} room samples, {len(state.evidence)} calibrated evidence readings"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",default="colder_room")
    p.add_argument("--seed",type=int,default=0)
    p.add_argument("--off",action="append",default=[])
    p.add_argument("--record")
    p.add_argument("--events",action="store_true")
    args=p.parse_args()
    r=run(args.plan,args.seed,tuple(args.off),recording=args.record)
    events=r.pop("events")
    r.pop("start")
    if args.events:
        r["events"]=events
    else:
        r["terminal"]=events[-1]
    print(json.dumps(r,indent=2))


if __name__=="__main__":
    main()
