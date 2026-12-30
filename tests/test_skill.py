"""Tests of the scripts that come with the skill. Run from the root of the repository:

    python -m unittest discover tests
"""

import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "game2sim" / "scripts"
TOY = ROOT / "examples" / "parcels-toy"


def call(script, *words, cwd=ROOT):
    # Python writes its cache on most computers, so it does here too
    env = {name: value for name, value in os.environ.items() if name != "PYTHONDONTWRITEBYTECODE"}
    done = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, words)], cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


class Scripts(unittest.TestCase):
    def setUp(self):
        self.place = tempfile.TemporaryDirectory()
        self.addCleanup(self.place.cleanup)
        self.toy = Path(self.place.name) / "parcels-toy"
        shutil.copytree(TOY, self.toy, ignore=shutil.ignore_patterns("__pycache__"))
        self.change(seeds=[0, 1, 2])
        shutil.rmtree(self.toy / "results")

    def change(self, **more):
        card = self.toy / "task.json"
        card.write_text(json.dumps({**json.loads(card.read_text(encoding="utf-8")), **more}), encoding="utf-8")

    def swap(self, name, old, new):
        text = (self.toy / name).read_text(encoding="utf-8")
        self.assertIn(old, text)
        (self.toy / name).write_text(text.replace(old, new), encoding="utf-8")

    def play(self, *words):
        return call("run_trials.py", self.toy, *words)

    def check(self, *words):
        return call("check_task.py", self.toy, "--no-tests", *words)

    def table(self):
        return (self.toy / "results" / "trials.csv").read_text(encoding="utf-8")

    def test_the_example_passes(self):
        self.assertEqual(self.play()[0], 0)
        code, said = call("check_task.py", self.toy, "--write")
        self.assertEqual(code, 0, said)
        self.assertEqual(said.count("PASS"), 3, said)
        self.assertIn("| 3/3 |", (self.toy / "README.md").read_text(encoding="utf-8"))
        self.assertEqual(self.check()[0], 0, "the table in the README now agrees with the trials")

    def test_shares_give_the_same_table_as_one_run(self):
        self.play()
        whole = self.table()
        shutil.rmtree(self.toy / "results")
        for share in ("1/3", "2/3", "3/3"):
            self.assertEqual(self.play("--part", share)[0], 0)
        self.assertEqual(self.play("--merge")[0], 0)
        self.assertEqual(self.table(), whole)
        self.assertIn("0 trials to play", self.play()[1])

    def test_a_trial_that_breaks_down_is_no_loss_and_runs_again(self):
        self.swap("env/world.py", "def __init__(self, seed):", "def __init__(self, seed):\n        if seed == 1: raise RuntimeError('the arm is stuck')")
        code, said = self.play()
        self.assertNotEqual(code, 0)
        self.assertIn("4 trials crashed", said)
        self.assertIn("the arm is stuck", self.table())
        code, said = self.check()
        self.assertNotEqual(code, 0)
        self.assertIn("win: no result for seeds 1", said)
        self.swap("env/world.py", "raise RuntimeError('the arm is stuck')", "pass")
        self.assertIn("4 trials to play", self.play()[1])
        self.assertNotIn("the arm is stuck", self.table())

    def test_a_shortcut_that_pays_off_fails_the_third_check(self):
        self.swap("env/trial.py", 'world.speeds[name] < 0.05 and world.held != name', "True")
        self.swap("env/trial.py", "Held(start_s=STILL_S)", "Held()")
        self.swap("env/trial.py", "if change:", 'if change == "began":')
        self.play()
        code, said = self.check("--strict")
        self.assertNotEqual(code, 0)
        self.assertRegex(said, r"(it ties on|it scores more on) seeds")

    def test_another_cause_of_the_loss_fails_the_second_check(self):
        self.swap("policies/plans.py", "return carry_all(world, [CORNER, LOADING])", "return carry_all(world, [CORNER])")
        self.play()
        said = self.check()[1]
        self.assertIn("FAIL  With the tested rule off", said)
        self.assertIn("read their traces for another cause", said)

    def test_a_start_that_depends_on_the_plan_is_found(self):
        self.swap("env/trial.py", "place.World(seed)", "place.World(seed + (plan == 'long_way'))")
        self.play()
        self.assertIn("the same seed gives different starts", self.check()[1])

    def test_a_forbidden_action_is_found(self):
        self.change(prohibited_events=["placed"])
        self.play()
        said = self.check()[1]
        self.assertIn("the winning plan uses a prohibited action", said)

    def test_basic_manipulation_needs_no_losing_plan(self):
        self.change(plans={"win": "short_way", "shortcut": "drive_through"}, tested_rule=None, why_no_rule_off="working slowly is enough")
        self.play()
        code, said = self.check("--write")
        self.assertEqual(code, 0, said)
        self.assertIn("N/A   With the tested rule off", said)
        self.assertEqual(said.count("PASS"), 2, said)

    def test_things_that_must_not_be_public_are_found(self):
        self.play()
        self.check("--write")
        home = "/ho" + "me/"  # split, so that this file does not trip the same check
        (self.toy / "notes.md").write_text(f"run it in {home}ada/sim, write to ada@univer.sity.edu, or log in to 10.1.2.3", encoding="utf-8")
        (self.toy / "table.glb").write_bytes(b"glTF")
        (self.toy / "film.bin").write_bytes(b"0" * 11_000_000)
        code, said = self.check()
        self.assertNotEqual(code, 0)
        for what in ("a path on someone's computer", "an email address", "a network address", "table.glb is not listed", "film.bin is 11 MB"):
            self.assertIn(what, said)

    def test_results_of_older_code_are_found(self):
        git = lambda *words: subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.com", *words], cwd=self.toy, capture_output=True, check=True)
        git("init", "-q")
        git("add", ".")
        git("commit", "-q", "-m", "first version")
        self.play()
        code, said = self.check("--write")
        self.assertEqual(code, 0, said)
        self.swap("policies/plans.py", "return carry_all(world, [LOADING])", "return carry_all(world, [CORNER, LOADING])")
        said = self.check()[1]
        self.assertIn("the code has changed since the trials of version", said)
        self.assertIn("--again", self.play()[1], "the runner says that it keeps old trials")
        self.change(plans={"win": "long_way", "lose": "long_way", "shortcut": "drive_through"})
        self.assertIn("another plan than task.json for win", self.check()[1])

    def test_two_runs_do_not_write_one_table(self):
        (self.toy / "results").mkdir()
        (self.toy / "results" / "trials.lock").touch()
        code, said = self.play()
        self.assertNotEqual(code, 0)
        self.assertIn("Runs side by side need --part", said)

    def test_a_missing_section_is_found(self):
        self.swap("RULES.md", "## Kept, changed, left out", "## Other things")
        self.play()
        self.assertIn("RULES.md has no section 'Kept, changed, left out'", self.check("--write")[1])

    def test_a_scan_says_how_long_a_win_takes(self):
        code, said = call("scan_layouts.py", self.toy, "--seeds", "0-39")
        self.assertEqual(code, 0, said)
        self.assertIn("no layout has a problem", said)
        self.play("--only", "win")
        read = lambda name: csv.DictReader((self.toy / "results" / name).read_text(encoding="utf-8").splitlines())
        layouts, played = ({row["seed"]: row for row in read(name)} for name in ("layouts.csv", "trials.csv"))
        self.assertEqual((len(layouts), len(played)), (40, 3))
        for seed, row in played.items():
            self.assertAlmostEqual(float(layouts[seed]["seconds_to_win"]), float(row["seconds"]), delta=0.3)

    def test_a_scan_finds_faults_and_repeated_layouts(self):
        self.swap("env/rules.py", '"time_limit": (None, 38.0', '"time_limit": (None, 31.0')
        self.swap("env/world.py", "random.Random(seed)", "random.Random(seed % 30)")
        code, said = call("scan_layouts.py", self.toy, "--seeds", "0-39")
        self.assertNotEqual(code, 0)
        self.assertRegex(said, r"problem  nobody can win before the deadline: seeds \d")
        self.assertIn("seeds 0, 30 give the same layout", said)

    def test_a_new_folder_knows_the_catalog_and_lists_what_is_open(self):
        into = Path(self.place.name) / "tasks"
        code, said = call("new_task.py", "powerwash-simulator-panel", "--into", into)
        self.assertEqual(code, 0, said)
        card = json.loads((into / "powerwash-simulator-panel" / "task.json").read_text(encoding="utf-8"))
        self.assertEqual((card["game"], card["ability"], card["robot"]["base"], card["robot"]["robots"]), ("PowerWash Simulator", "Basic manipulation", "wheeled", 1))
        code, said = call("check_task.py", into / "powerwash-simulator-panel")
        self.assertNotEqual(code, 0)
        self.assertIn("open TODO", said)
        self.assertNotIn("the tests fail", said)
        self.assertNotEqual(call("new_task.py", "powerwash-simulator-panel", "--into", into)[0], 0, "it must not overwrite a folder")
        self.assertNotEqual(call("new_task.py", "Power Wash", "--into", into)[0], 0)

    def test_a_game_that_is_not_in_the_catalog_gets_a_folder_too(self):
        into = Path(self.place.name) / "tasks"
        code, said = call("new_task.py", "powerwash-panel", "--into", into)
        self.assertEqual(code, 0, said)
        self.assertIn("Did you mean powerwash-simulator?", said)
        card = json.loads((into / "powerwash-panel" / "task.json").read_text(encoding="utf-8"))
        self.assertTrue(card["game"].startswith("TODO"))


if __name__ == "__main__":
    unittest.main()
