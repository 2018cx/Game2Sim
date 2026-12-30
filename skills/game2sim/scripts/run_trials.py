"""Play every plan of a task on every seed and record one row per trial.

    python run_trials.py tasks/<task-id>                       all conditions, all seeds of task.json
    python run_trials.py tasks/<task-id> --only win --seeds 0-3
    python run_trials.py tasks/<task-id> --replay --seeds 0-2  play again and compare with the table
    python run_trials.py tasks/<task-id> --part 2/8            one share of the work, for one of 8 machines
    python run_trials.py tasks/<task-id> --merge               put the shares together

The task provides `run(plan, seed, rules_off)` at the place named in task.json under "trial".
It plays one trial and returns a dictionary:

    completed        True or False
    timed_out        True if the clock ended the trial
    seconds          time that passed in the simulation
    source_score     the score by the rules of the game
    benchmark_score  your own score, or leave it out
    start            anything that describes the start, such as the poses of all objects after the reset
    events           a list of dictionaries, each with "t" (seconds) and "event" (a name)
    notes            anything worth knowing, or leave it out

Trials that are already in the table are skipped, so a run that was stopped can go on.
Needs Python 3.9 and nothing else.
"""

import argparse
import hashlib
import importlib
import json
import subprocess
import sys
import traceback
from pathlib import Path

import trials

SAME = ["start", "completed", "timed_out", "seconds", "source_score", "benchmark_score", "prohibited_action"]


def numbers(text):
    """'0-3,7' becomes [0, 1, 2, 3, 7]."""
    out = []
    for piece in text.split(","):
        first, _, last = piece.partition("-")
        out += range(int(first), int(last or first) + 1)
    return out


def commit_of(folder):
    git = lambda *words: subprocess.run(["git", "-C", str(folder), *words], capture_output=True, text=True)
    head = git("rev-parse", "--short", "HEAD")
    if head.returncode:
        return "no-git"
    # results change with every trial, so they do not count as a change of the code
    changed = git("status", "--porcelain", "--", ".", ":(exclude)results").stdout.strip()
    return head.stdout.strip() + ("-changed" if changed else "")


def play(run, task, job, commit):
    """One trial. Returns its row and its trace. A trial that breaks down has no result, so it is played again later."""
    condition, plan, off, seed, trial = job
    row = dict.fromkeys(trials.FIELDS, "")
    row.update(task_id=task["id"], commit=commit, simulator_build=task.get("simulator", ""),
               condition=condition, plan=plan, seed=seed, trial=trial)
    try:
        told = run(plan, seed, off)
        events, start = told.get("events", []), told.get("start")
        forbidden = [e["event"] for e in events if e["event"] in task.get("prohibited_events", [])]
        trace = "".join(json.dumps(e) + "\n" for e in events)
        said = json.dumps(start, sort_keys=True, default=str).encode()
        row.update(
            start="" if start is None else hashlib.sha256(said).hexdigest()[:10],
            completed=int(bool(told["completed"])), timed_out=int(bool(told["timed_out"])),
            seconds=round(told["seconds"], 3), source_score=round(told["source_score"], 6),
            benchmark_score="" if told.get("benchmark_score") is None else round(told["benchmark_score"], 6),
            prohibited_action=forbidden[0] if forbidden else "",
            trace_ref=f"results/traces/{condition}-{seed}-{trial}.jsonl", notes=told.get("notes", ""),
        )
        return {name: str(value) for name, value in row.items()}, trace
    except Exception as wrong:
        traceback.print_exc()
        row["notes"] = f"error: {type(wrong).__name__}: {wrong}"
        return {name: str(value) for name, value in row.items()}, ""


def compare(folder, old, row, trace):
    """What differs between a recorded trial and the same trial played again."""
    differ = [f"{name} was {old[name] or 'empty'}, is {row[name] or 'empty'}" for name in SAME if old[name] != row[name]]
    path = folder / old["trace_ref"]
    if path.is_file():
        before, now = path.read_text(encoding="utf-8").splitlines(), trace.splitlines()
        for at in range(max(len(before), len(now))):
            pair = [lines[at] if at < len(lines) else "nothing" for lines in (before, now)]
            if pair[0] != pair[1]:
                differ.append(f"the traces part at event {at + 1}: was {pair[0]}, is {pair[1]}")
                break
    return differ


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task", type=Path)
    parser.add_argument("--only", help="conditions to run, separated by commas: " + ", ".join(trials.CONDITIONS))
    parser.add_argument("--seeds", type=numbers, help="for example 0-15 or 3,8")
    parser.add_argument("--repeats", type=int, default=1, help="trials per seed, for simulators that do not repeat exactly")
    parser.add_argument("--replay", action="store_true", help="play trials of the table again, compare, and write nothing")
    parser.add_argument("--part", help="K/N runs one of N shares")
    parser.add_argument("--merge", action="store_true", help="put the shares together and stop")
    parser.add_argument("--again", action="store_true", help="play trials again that are already in the table")
    asked = parser.parse_args()

    folder = asked.task.resolve()
    task = trials.load_task(folder)
    results = folder / "results"
    table = results / "trials.csv"
    if asked.merge:
        parts = sorted(results.glob("trials.part-*.csv"))
        rows = {(r["condition"], *trials.key(r)): r for path in [table, *parts] for r in trials.read_rows(path)}
        trials.write_rows(table, rows.values())
        for path in parts:
            path.unlink()
        print(f"{len(parts)} shares, {len(rows)} trials in {table.name}\n\n{trials.summary(list(rows.values()))}")
        return

    wanted = trials.conditions_of(task)
    if asked.only:
        unknown = set(asked.only.split(",")) - set(wanted)
        if unknown:
            sys.exit(f"task.json has no plan for {', '.join(sorted(unknown))}. It has {', '.join(wanted)}.")
        wanted = {name: wanted[name] for name in asked.only.split(",")}
    seeds = asked.seeds if asked.seeds is not None else task["seeds"]
    todo = [(c, plan, off, s, t) for s in seeds for t in range(asked.repeats) for c, (plan, off) in wanted.items()]
    finished = {(r["condition"], *trials.key(r)): r for r in trials.read_rows(table) if not trials.crashed(r)}
    place_of = lambda job: (job[0], job[3], job[4])
    if asked.part:
        share, _, shares = asked.part.partition("/")
        todo = todo[int(share) - 1 :: int(shares)]
        table = results / f"trials.part-{share}-of-{shares}.csv"
        finished.update({(r["condition"], *trials.key(r)): r for r in trials.read_rows(table) if not trials.crashed(r)})
    if asked.replay:
        todo = [job for job in todo if place_of(job) in finished]
    elif not asked.again:
        todo = [job for job in todo if place_of(job) not in finished]

    sys.path.insert(0, str(folder))
    place, _, name = task["trial"].partition(":")
    run = getattr(importlib.import_module(place), name)
    commit = commit_of(folder)
    print(f"{task['id']}: {len(todo)} trials to play, code {commit}")

    if asked.replay:
        changed = 0
        for job in todo:
            row, trace = play(run, task, job, commit)
            differ = compare(folder, finished[place_of(job)], row, trace)
            changed += bool(differ)
            print(f"  {job[0]:14} seed {job[3]:<4} " + ("\n" + " " * 27).join(differ or ["the same"]), flush=True)
        if changed or not todo:
            sys.exit(f"\n{changed} of {len(todo)} trials differ." if todo else "\nThe table holds none of these trials.")
        print(f"\nAll {len(todo)} trials came out the same.")
        return

    broken = 0
    (results / "traces").mkdir(parents=True, exist_ok=True)
    for job in todo:
        row, trace = play(run, task, job, commit)
        if row["trace_ref"]:
            (folder / row["trace_ref"]).write_text(trace, encoding="utf-8", newline="\n")
        rows = {(r["condition"], *trials.key(r)): r for r in trials.read_rows(table)}
        rows[place_of(job)] = row
        trials.write_rows(table, rows.values())
        broken += trials.crashed(row)
        outcome = "broke down" if trials.crashed(row) else ("completed" if trials.yes(row["completed"]) else "not completed")
        print(f"  {job[0]:14} seed {job[3]:<4} {outcome:14} score {trials.score(row):g}", flush=True)
    print("\n" + trials.summary(trials.read_rows(table)))
    if broken:
        sys.exit(f"\n{broken} trials broke down. Fix the cause and start this again to play only those.")


if __name__ == "__main__":
    main()
