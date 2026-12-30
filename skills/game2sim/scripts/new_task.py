"""Start a task folder from the template.

    python new_task.py powerwash-simulator-panel
    python new_task.py my-game-crane --into somewhere/else

The ID is the catalog ID of the game and the part you build. For games of the catalog, the name of the
game, its ability, and the suggested robot are filled in. Needs Python 3.9 or later and nothing else.
"""

import argparse
import csv
import re
import shutil
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent


def look_up(task_id, near):
    """The catalog entry whose ID starts the task ID, and the IDs that begin with the same word."""
    for place in [near, *near.parents, *SKILL.parents]:
        if (place / "catalog.csv").exists():
            with (place / "catalog.csv").open(encoding="utf-8-sig", newline="") as file:
                table = csv.DictReader(file)
                if not {"id", "game", "ability"} <= set(table.fieldnames or []):
                    continue  # the catalog of another project
                rows = list(table)
            fits = [r for r in rows if task_id == r["id"] or task_id.startswith(r["id"] + "-")]
            close = [r["id"] for r in rows if r["id"].split("-")[0] == task_id.split("-")[0]]
            return max(fits, key=lambda r: len(r["id"]), default={}), close
    return {}, []


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task_id")
    parser.add_argument("--into", type=Path, default=Path("tasks"), help="where the folder goes (default: tasks)")
    asked = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", asked.task_id):
        sys.exit("Use lowercase letters, digits, and single hyphens, such as powerwash-simulator-panel.")
    folder = asked.into / asked.task_id
    if folder.exists():
        sys.exit(f"{folder} is already there.")
    known, close = look_up(asked.task_id, Path.cwd())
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
            path.write_bytes(text.encode("utf-8"))
    if known.get("ability") == "Basic manipulation":  # working slowly is enough, so there is no losing plan
        card = folder / "task.json"
        text = card.read_text(encoding="utf-8").replace('"lose": "lose", ', "")
        text = re.sub(r'"tested_rule": ".*?"', '"tested_rule": null', text)
        text = text.replace('"why_no_rule_off": ""', '"why_no_rule_off": "TODO why working slowly is enough here"')
        card.write_bytes(text.encode("utf-8"))
    print(f"{folder} is ready" + (f", filled in from the catalog entry {known['id']}." if known else "."))
    if not known:
        print("No catalog entry was found, so fill in the name of the game and the robot, and check the number of robots, which is set to 1.")
        if close:
            print(f"Did you mean {' or '.join(close)}? Then start the ID with it.")
    print("Start with RULES.md. Every TODO in the folder is something to fill in.")


if __name__ == "__main__":
    main()
