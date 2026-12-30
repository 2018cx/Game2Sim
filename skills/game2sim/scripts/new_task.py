"""Start a task folder from the template.

    python new_task.py powerwash-simulator-panel
    python new_task.py my-game-crane --into somewhere/else

The ID is the catalog ID of the game and the part you build. For games of the catalog, the name of the
game, its ability, and the suggested robot are filled in. Needs Python 3.9 and nothing else.
"""

import argparse
import csv
import re
import shutil
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent


def look_up(task_id, near):
    """The catalog entry whose ID starts the task ID, if there is a catalog above this folder."""
    for place in [near, *near.parents, *SKILL.parents]:
        if (place / "catalog.csv").exists():
            with (place / "catalog.csv").open(encoding="utf-8-sig", newline="") as file:
                rows = [r for r in csv.DictReader(file) if task_id == r["id"] or task_id.startswith(r["id"] + "-")]
            return max(rows, key=lambda r: len(r["id"]), default=None)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task_id")
    parser.add_argument("--into", type=Path, default=Path("tasks"), help="where the folder goes (default: tasks)")
    asked = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", asked.task_id):
        sys.exit("Use small letters, digits, and single hyphens, such as powerwash-simulator-panel.")
    folder = asked.into / asked.task_id
    if folder.exists():
        sys.exit(f"{folder} is already there.")
    known = look_up(asked.task_id, Path.cwd()) or {}
    fill = {
        "@ID@": asked.task_id,
        "@GAME@": known.get("game", "TODO name of the game"),
        "@ABILITY@": known.get("ability", "TODO one of the seven abilities, or Basic manipulation"),
        "@BASE@": known.get("base", "TODO wheeled or humanoid").lower().replace("todo", "TODO"),
        "@HAND@": known.get("hand", "TODO gripper or dexterous").lower().replace("todo", "TODO"),
        "@ROBOTS@": re.sub(r"\D", "", known.get("robots", "1")),
    }
    shutil.copytree(SKILL / "assets" / "task", folder, ignore=shutil.ignore_patterns("__pycache__"))
    for path in folder.rglob("*"):
        if path.is_file() and path.suffix in (".md", ".json", ".py"):
            text = path.read_text(encoding="utf-8")
            for mark, value in fill.items():
                text = text.replace(mark, value)
            path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{folder} is ready" + (f", filled in from the catalog entry {known['id']}." if known else ". The game is not in the catalog, so fill in its name and the robot."))
    print("Start with RULES.md. Every TODO in the folder is something to fill in.")


if __name__ == "__main__":
    main()
