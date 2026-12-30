"""What the other scripts share: the trial table, its summary, and the three checks."""

import csv
import json
import os
from pathlib import Path

FIELDS = [
    "task_id", "commit", "simulator_build", "condition", "plan", "seed", "trial", "start",
    "completed", "timed_out", "seconds", "source_score", "benchmark_score",
    "prohibited_action", "trace_ref", "notes",
]
CONDITIONS = {
    "win": "Winning plan",
    "lose": "Losing plan",
    "lose_rule_off": "Losing plan, tested rule off",
    "shortcut": "Shortcut",
}


def load_task(folder):
    """The settings of a task, `task.json`."""
    return json.loads((Path(folder) / "task.json").read_text(encoding="utf-8"))


def conditions_of(task):
    """The conditions this task needs, each with its plan and the rules that are off."""
    plans, rule = task.get("plans", {}), task.get("tested_rule")
    wanted = {}
    if plans.get("win"):
        wanted["win"] = (plans["win"], ())
    if plans.get("lose"):
        wanted["lose"] = (plans["lose"], ())
        if rule:
            wanted["lose_rule_off"] = (plans["lose"], (rule,))
    if plans.get("shortcut"):
        wanted["shortcut"] = (plans["shortcut"], ())
    return wanted


def read_rows(path):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_rows(path, rows):
    order = {name: at for at, name in enumerate(CONDITIONS)}
    rows = sorted(rows, key=lambda r: (order.get(r["condition"], 99), int(r["seed"]), int(r["trial"])))
    more = dict.fromkeys(name for row in rows for name in row if name not in FIELDS)  # columns that somebody added
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_name(path.name + ".new")  # the old table stays until the new one is complete
    with new.open("w", encoding="utf-8", errors="backslashreplace", newline="") as file:
        table = csv.DictWriter(file, [*FIELDS, *more], lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    os.replace(new, path)


def yes(value):
    return str(value).strip().lower() in ("1", "true", "yes")


def crashed(row):
    """A trial that crashed is neither a win nor a loss."""
    return str(row["completed"]).strip() == ""


def add(rows, row):
    """Puts a row into a table kept by place. A trial that crashed has no result, so it replaces none."""
    place = (row["condition"], *key(row))
    if place not in rows or not crashed(row):
        rows[place] = row


def score(row):
    """The benchmark score if the task has one, otherwise the score of the game."""
    value = str(row.get("benchmark_score") or "").strip() or str(row.get("source_score") or "").strip()
    return float(value) if value else 0.0


def key(row):
    return int(row["seed"]), int(row["trial"])


def by_condition(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row["condition"], []).append(row)
    return groups


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else None


def summary(rows):
    """One line per condition, in Markdown."""
    show = lambda value: "" if value is None else f"{value:.2f}".rstrip("0").rstrip(".")
    lines = [
        "| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |",
        "|---|---|---|---|---|---|---|",
    ]
    groups = by_condition(rows)
    for name, title in CONDITIONS.items():
        group = [row for row in groups.get(name, []) if not crashed(row)]
        if not group:
            continue
        number = lambda field: mean(float(row[field]) for row in group if str(row[field]).strip())
        lines.append(
            f"| {title} | `{group[0]['plan']}` | {sum(yes(r['completed']) for r in group)}/{len(group)} "
            f"| {sum(yes(r['timed_out']) for r in group)} | {show(number('seconds'))} "
            f"| {show(number('source_score'))} | {show(number('benchmark_score'))} |"
        )
    return "\n".join(lines)


def endings(folder, rows):
    """How the trials of each condition ended, taken from the last event of each trace. It shows whether a plan
    lost for the reason it should lose for, or because the script or the grasp failed."""
    out = {}
    for row in rows:
        path = Path(folder) / row["trace_ref"]
        lines = path.read_text(encoding="utf-8").split("\n") if row["trace_ref"] and path.is_file() else []
        last = [line for line in lines if line.strip()][-1:]
        what = json.loads(last[0])["event"] if last else ("no event" if row["trace_ref"] else "crashed")
        counts = out.setdefault(row["condition"], {})
        counts[what] = counts.get(what, 0) + 1
    return out


def checks(task, rows):
    """The three checks. Returns (name, verdict, remarks), where verdict is True, False, or None if it does not apply."""
    groups = {name: [r for r in group if not crashed(r)] for name, group in by_condition(rows).items()}
    win, lose = groups.get("win", []), groups.get("lose", [])
    off, short = groups.get("lose_rule_off", []), groups.get("shortcut", [])
    done = lambda group: sum(yes(row["completed"]) for row in group)
    seeds = lambda group: ", ".join(str(row["seed"]) for row in group)
    basic = not task.get("plans", {}).get("lose")
    out = []

    remarks = []
    if not win:
        remarks.append("no trial of the winning plan")
    elif done(win) < len(win):
        remarks.append(f"the winning plan fails on seeds {seeds([r for r in win if not yes(r['completed'])])}")
    if not basic:
        if not lose:
            remarks.append("no trial of the losing plan")
        elif done(lose):
            remarks.append(f"the losing plan completes seeds {seeds([r for r in lose if yes(r['completed'])])}")
    title = "The plan completes every trial" if basic else "The winning plan completes every trial, and the losing plan none"
    out.append((title, not remarks, remarks))

    title = "With the tested rule off, the losing plan completes the trials it lost"
    if basic or not task.get("tested_rule"):
        out.append((title, None, [task.get("why_no_rule_off") or "say in task.json, under why_no_rule_off, why this does not apply"]))
    else:
        lost = {key(row) for row in lose if not yes(row["completed"])}
        still = [row for row in off if key(row) in lost and not yes(row["completed"])]
        missing = lost - {key(row) for row in off}
        remarks = []
        if not lose or not off:
            remarks.append("trials are missing")
        if missing:
            remarks.append(f"seeds {', '.join(str(seed) for seed, _ in sorted(missing))} were not replayed")
        if still:
            remarks.append(f"seeds {seeds(still)} still fail, so read their traces for another cause")
        out.append((title, not remarks, remarks))

    title = "The shortcut scores no more than the winning plan"
    best = {key(row): score(row) for row in win}
    higher = [row for row in short if key(row) in best and score(row) > best[key(row)]]
    ties = [row for row in short if key(row) in best and score(row) == best[key(row)]]
    remarks = [] if short and win else ["trials are missing"]
    if higher:
        remarks.append(f"it scores more on seeds {seeds(higher)}")
    passed = not remarks
    if ties:
        remarks.append(f"it ties on seeds {seeds(ties)}, so read those traces for something the game forbids")
    broken = sorted({row["prohibited_action"] for row in win + lose + off + short if row["prohibited_action"]})
    if broken:
        remarks.append("prohibited actions seen: " + ", ".join(broken))
    if any(row["prohibited_action"] and yes(row["completed"]) for row in win):
        passed = False
        remarks.append("the winning plan uses a prohibited action")
    out.append((title, passed, remarks))
    return out
