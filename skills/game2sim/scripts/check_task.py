"""Check a task folder before a review: files, trial table, the three checks, and things that must not be public.

    python check_task.py tasks/<task-id>            report
    python check_task.py tasks/<task-id> --write    also put the results table into README.md

A problem in the folder makes the script end with an error. One of the three checks that does not pass is
reported, but it is not an error, because a negative result is a result. Use --strict to count it as one.
Needs Python 3.9 or later and nothing else.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

import trials

NEEDED = ["README.md", "RULES.md", "ASSETS.md", "task.json", "env", "policies", "tests", "results/trials.csv"]
TEXT = {".md", ".py", ".json", ".jsonl", ".csv", ".txt", ".yaml", ".yml", ".toml", ".sh", ".ps1", ".cfg", ".ini", ".usda", ".urdf", ".xml", ".mjcf"}
MEDIA = {".usd", ".usda", ".usdc", ".usdz", ".glb", ".gltf", ".obj", ".fbx", ".stl", ".dae", ".blend", ".png", ".jpg", ".jpeg", ".hdr", ".exr", ".wav", ".mp3", ".ogg", ".mp4"}
SECTIONS = {"README.md": ["Task", "Environment", "Run it", "Results", "Work record"], "RULES.md": ["Rules", "Kept, changed, left out", "Scoring, start, and end"]}
SKIP = {".git", "__pycache__", ".venv", "venv", "node_modules"}
BIG_MB = 10
MARKS = ("<!-- results -->", "<!-- /results -->")
PRIVATE = {
    "a path on someone's computer": r"(?:[A-Za-z]:[\\/]+Users[\\/]+|/home/|/Users/)(?!<|\$|you\b|user\b|name\b)[\w.-]+",
    "an email address": r"\b(?!git@)[\w.+-]+@(?!example\.)[\w-]+\.(?:[\w-]+\.)*[a-z]{2,}\b",
    "a network address": r"(?<![\d.])(?<!==)(?!127\.|0\.0\.0\.0)(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?!0\b)(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])",
    "an access token": r"\b(?:gh[pousr]_\w{20,}|github_pat_\w{20,}|hf_\w{20,}|sk-[\w-]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[\w-]{10,})",
    "a private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "a password": r"(?i)\b(?:password|passwd|secret|api_key)\b\s*[:=]\s*['\"][^'\"<{$]{4,}['\"]",
}


def look_at_files(folder, problems, remarks):
    files = [p for p in folder.rglob("*") if p.is_file() and not SKIP & set(p.relative_to(folder).parts)]
    assets = (folder / "ASSETS.md").read_text(encoding="utf-8") if (folder / "ASSETS.md").exists() else ""
    for path in files:
        name, size = path.relative_to(folder).as_posix(), path.stat().st_size / 1e6
        if size > BIG_MB:
            problems.append(f"{name} is {size:.0f} MB. Put it in a release or an archive and link it")
        if path.suffix.lower() in MEDIA and path.name not in assets and path.parent.name + "/" not in assets:
            problems.append(f"{name} is not listed in ASSETS.md")
        if path.suffix.lower() in TEXT and size < BIG_MB:
            text = path.read_text(encoding="utf-8", errors="replace")
            for what, pattern in PRIVATE.items():
                found = re.search(pattern, text)
                if found:
                    line = text.count("\n", 0, found.start()) + 1
                    problems.append(f"{name}:{line} seems to hold {what}")
            if path.suffix in (".md", ".json", ".py", ".txt") and "TODO" in text:
                line = text.count("\n", 0, text.index("TODO")) + 1
                problems.append(f"{name}:{line} still has {text.count('TODO')} open TODO")


def look_at_sections(folder, problems):
    for name, wanted in SECTIONS.items():
        if (folder / name).exists():
            text = (folder / name).read_text(encoding="utf-8")
            there = {line.lstrip("#").strip().lower() for line in text.splitlines() if line.startswith("#")}
            missing = [title for title in wanted if title.lower() not in there]
            if missing:
                problems.append(f"{name} has no section {', '.join(repr(title) for title in missing)}")


def look_at_rows(folder, task, rows, problems, remarks):
    wanted = trials.conditions_of(task)
    other = sorted({r["condition"] for r in rows if r["plan"] != wanted[r["condition"]][0]})
    if other:
        problems.append(f"the table holds another plan than task.json for {', '.join(other)}. Play the trials again")
    for commit in sorted({r["commit"] for r in rows if not r["commit"].endswith("-changed") and r["commit"] != "no-git"}):
        try:
            since = subprocess.run(["git", "-C", str(folder), "diff", "--quiet", commit, "--", "env", "policies"], capture_output=True).returncode
        except OSError:  # git is not installed
            break
        if since == 1:
            problems.append(f"the code has changed since the trials of version {commit}. Play them again with run_trials.py --again")
    groups = trials.by_condition(rows)
    for condition in wanted:
        group = groups.get(condition, [])
        missing = sorted(set(task["seeds"]) - {int(r["seed"]) for r in group if not trials.crashed(r)})
        if missing:
            problems.append(f"{condition}: no result for seeds {', '.join(map(str, missing))}")
    broken = [f"{r['condition']} {r['seed']}" for r in rows if trials.crashed(r)]
    if broken:
        problems.append("trials crashed and need another run: " + ", ".join(broken))
    extra = sorted({int(r["seed"]) for r in rows} - set(task["seeds"]))
    if extra:
        problems.append(f"results for seeds that task.json does not declare: {', '.join(map(str, extra))}")
    starts = {}
    for row in rows:
        if row.get("start"):
            starts.setdefault(row["seed"], set()).add(row["start"])
    if not starts and rows:
        remarks.append("run() does not return the start, so nobody can tell whether two plans began from the same state")
    differ = [seed for seed, found in starts.items() if len(found) > 1]
    if differ:
        problems.append(f"the same seed gives different starts on seeds {', '.join(differ)}")
    commits = {r["commit"] for r in rows}
    if len(commits) > 1:
        remarks.append("the rows come from different versions of the code: " + ", ".join(sorted(commits)))
    if any(c.endswith("-changed") or c == "no-git" for c in commits):
        remarks.append("some rows come from code that was not committed, so run the final trials after a commit")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task", type=Path)
    parser.add_argument("--write", action="store_true", help="put the results table into README.md")
    parser.add_argument("--strict", action="store_true", help="a check that does not pass is an error too")
    parser.add_argument("--no-tests", action="store_true", help="do not run the tests of the task")
    asked = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    folder, problems, remarks = asked.task.resolve(), [], []
    if not folder.is_dir():
        sys.exit(f"{asked.task} is not a folder")

    problems += [f"{name} is missing" for name in NEEDED if not (folder / name).exists()]
    look_at_files(folder, problems, remarks)
    look_at_sections(folder, problems)
    verdicts, rows = [], trials.read_rows(folder / "results" / "trials.csv")
    if (folder / "task.json").exists():
        task = trials.load_task(folder)
        if task.get("id") != folder.name:
            problems.append(f"task.json says {task.get('id')!r}, and the folder is called {folder.name!r}")
        rows = [r for r in rows if r["condition"] in trials.conditions_of(task)]  # rows of a plan that was taken out say nothing
        look_at_rows(folder, task, rows, problems, remarks)
        verdicts = trials.checks(task, rows) if rows else []

    readme = folder / "README.md"
    if rows and readme.exists():
        text = readme.read_text(encoding="utf-8")
        if all(mark in text for mark in MARKS):
            before, rest = text.split(MARKS[0], 1)
            table, after = rest.split(MARKS[1], 1)
            if asked.write:
                text = f"{before}{MARKS[0]}\n{trials.summary(rows)}\n{MARKS[1]}{after}"
                readme.write_bytes(text.encode("utf-8"))
            elif table.strip() != trials.summary(rows).strip():
                problems.append("the results table in README.md differs from results/trials.csv. Run this again with --write")
        else:
            problems.append(f"README.md has no place for the results. Add the lines {MARKS[0]} and {MARKS[1]}")

    if not asked.no_tests and list((folder / "tests").glob("test*.py")):
        tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=folder, capture_output=True, text=True)
        if tests.returncode:
            problems.append("the tests fail:\n" + "\n".join("    " + line for line in tests.stderr.strip().splitlines()[-15:]))

    print(f"{folder.name}\n")
    if rows:
        print(trials.summary(rows) + "\n")
    for title, passed, notes in verdicts:
        print({True: "PASS  ", False: "FAIL  ", None: "N/A   "}[passed] + title)
        for note in notes:
            print("        " + note)
    if verdicts:
        print()
    for condition, counts in trials.endings(folder, rows).items():
        print(f"ended    {condition}: " + ", ".join(f"{what} × {count}" for what, count in sorted(counts.items(), key=lambda c: -c[1])))
    for note in remarks:
        print("note     " + note)
    for problem in problems:
        print("problem  " + problem)
    failed = [title for title, passed, _ in verdicts if passed is False]
    if problems or (asked.strict and failed):
        sys.exit(f"\n{len(problems)} problems in the folder, " + (f"{len(failed)} checks do not pass." if verdicts else "and the three checks have not run yet."))
    print("\nThe folder is ready for a review." + (f" {len(failed)} checks do not pass, so say why in README.md." if failed else ""))


if __name__ == "__main__":
    main()
