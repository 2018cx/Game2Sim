"""Look at many layouts of a task without playing them: find the faulty ones and the most typical ones.

    python scan_layouts.py tasks/<task-id> --seeds 0-159

The task provides `describe(seed)` in the same file as `run`. It plans the layout without physics and
without pictures, and returns a dictionary:

    any name    a number that says how large or how hard the layout is, such as rooms or meters to drive
    problems    a list of short texts, such as "no place to stand in front of the shelf", or an empty list
    layout      everything the seed decided, to find seeds that give the same layout, or leave it out

Every seed becomes one row of results/layouts.csv. A layout with a problem makes the script end with an error.
Needs Python 3.9 or later and nothing else.
"""

import argparse
import csv
import importlib
import statistics
import sys
import time
from pathlib import Path

import trials
from run_trials import numbers


def by_distance(rows, names):
    """The seeds, the most typical first. Each number counts in units of its own spread."""
    far = dict.fromkeys((row["seed"] for row in rows), 0.0)
    for name in names:
        middle = statistics.median(row[name] for row in rows)
        spread = statistics.fmean(abs(row[name] - middle) for row in rows)  # mean() cuts whole numbers of numpy down
        if spread:
            for row in rows:
                far[row["seed"]] += abs(row[name] - middle) / spread
    return sorted(far, key=lambda seed: (far[seed], seed))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task", type=Path)
    parser.add_argument("--seeds", type=numbers, default=numbers("0-159"), help="for example 0-499 (default: 0-159)")
    asked = parser.parse_args()

    del sys.argv[1:]  # as in run_trials.py
    trials.write_any_letter()
    folder = asked.task.resolve()
    task = trials.load_task(folder)
    sys.path.insert(0, str(folder))
    place = importlib.import_module(task["trial"].partition(":")[0])
    if not hasattr(place, "describe"):
        sys.exit(f"{place.__name__} has no describe(seed). The page references/scaling.md says what it returns.")

    began, rows, same = time.perf_counter(), [], {}
    for seed in asked.seeds:
        try:
            told = dict(place.describe(seed))
        except Exception:
            print(f"problem  describe({seed}) breaks down:", flush=True)
            raise
        problems, layout = told.pop("problems", []), told.pop("layout", None)
        if layout is not None:
            same.setdefault(trials.digest(layout), []).append(seed)
        rows.append({"seed": seed, **told, "problems": "; ".join(problems)})
    seconds = time.perf_counter() - began

    names = [name for name in rows[0] if name not in ("seed", "problems")]
    path = folder / "results" / "layouts.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        table = csv.DictWriter(file, ["seed", *names, "problems"], lineterminator="\n")
        table.writeheader()
        table.writerows(rows)

    print(f"{task['id']}: {len(rows)} layouts in {seconds:.1f} s, one row each in results/layouts.csv\n")
    print("| Number | Least | Median | Most |\n|---|---|---|---|")
    for name in names:
        values = [row[name] for row in rows]
        print(f"| {name} | {min(values):g} | {statistics.median(values):g} | {max(values):g} |")
    print("\nclosest to the middle: seeds " + ", ".join(map(str, by_distance(rows, names)[:5])))
    for name in names:
        if len({row[name] for row in rows}) == 1:
            print(f"note     {name} is the same for every seed")
    for seeds in same.values():
        if len(seeds) > 1:
            print(f"note     seeds {', '.join(map(str, seeds))} give the same layout")
    found = {}
    for row in rows:
        for problem in filter(None, row["problems"].split("; ")):
            found.setdefault(problem, []).append(row["seed"])
    for problem, seeds in sorted(found.items(), key=lambda pair: -len(pair[1])):
        print(f"problem  {problem}: seeds {', '.join(map(str, seeds))}")
    if found:
        faulty = sum(bool(row["problems"]) for row in rows)
        sys.exit(f"\n{faulty} of {len(rows)} layouts have a problem. Repair the generator, and scan all seeds again.")
    print("no layout has a problem")


if __name__ == "__main__":
    main()
