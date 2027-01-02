"""Tests of the script that looks at every pull request and proposal first. Run from the root of the repository:

    python -m unittest discover tests
"""

import contextlib
import importlib.util
import io
import json
import re
import unittest
from pathlib import Path

GITHUB = Path(__file__).resolve().parent.parent / ".github"
spec = importlib.util.spec_from_file_location("gate", GITHUB / "gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

PAGE = (GITHUB / "pull_request_template.md").read_text(encoding="utf-8")
ASKED, LINK = gate.questions(PAGE), "https://example.com/"
SAYS = {
    "Simulator, and the robots": "MuJoCo 3.3, Franka Panda, UR5e, Kinova Gen3",
    "What draws the pictures": "Filament, the live renderer of MuJoCo",
    "One picture each": " ".join(f"{LINK}{n}.png" for n in range(4)),
    "Links to the videos": " ".join(f"{LINK}{n}.mp4" for n in range(4)),
    "Link to the recordings": LINK,
}
TOLD = {1: "3 robots, 16 seeds", 2: "12 trials played again", 3: "11 ways tried", 4: "38 kinds of things, 36 pass", 5: "model A 6 of 6 and 3 of 6 sub-goals, model B 2 of 6 and 1 of 6", 6: "level 4 of 5, pictures 4 of 5, 63% close to the game. No yes yet: 3 and 7", 7: "Ann: the tap had no handle"}
GOOD = f"Panda, UR5e, Kinova Gen3\n![the corner]({LINK}1.png)"
FIRST = [("Rules and robot", "Robots, at least three different models that exist, or one with a dexterous hand"), ("Rules and robot", "What draws the pictures")]


def filled(**other):
    """The form with an answer to every question. `other` gives another answer to the question that begins with these words."""
    says = [*((name.replace("_", " "), words) for name, words in other.items()), *SAYS.items()]
    answer = lambda line: next((words for begin, words in says if line[2:].startswith(begin)), "an answer")
    return tested({}, "\n".join(f"{line.rstrip('#')} {answer(line)}" if line.startswith("- ") and not line.startswith("- [") else line for line in PAGE.splitlines()))


def tested(other, text=None):
    """The same form, where `other` gives another end to the lines of the self-check, such as {2: "no | one trial ended in another way"}."""
    for n, words in {**{n: f"yes | {words}" for n, words in TOLD.items()}, **other}.items():
        text = re.sub(rf"(?m)^(\| {n} \| [^|]+ \|).*$", lambda row: f"{row[1]} {words} |", text or filled())
    return text


def folder(seeds=16, hand="Franka Hand"):
    return {"card": {"seeds": list(range(seeds)), "robot": {"base": "fixed", "hand": hand}}, "table": True, "evidence": True}


def pull(**other):
    return {"number": 5, "by": "somebody", "body": filled(), "tasks": {name: folder() for name in "abc"}, "isDraft": False, "labels": [], "comments": [], "new": True, "waits": False, "told": False, **other}


def judged(**other):
    one = pull(**other)
    return {**one, **gate.judge_pull(one, ASKED)}


def lacks(**other):
    return [name for name, _ in judged(**other)["miss"]]


def idea(body, *comments):
    return {"number": 7, "by": "somebody", "body": body, "createdAt": "2027-01-01T00:00:00Z", "lastEditedAt": None, "labels": [], "pulls": [], "comments": list(comments)}


def wants(issue):
    return [name for name, _ in gate.judge_proposal(issue, FIRST)["miss"]]


class Form(unittest.TestCase):
    def test_the_empty_form_lacks_every_line_that_has_no_if(self):
        needed = [(section, q) for section, q in ASKED if " if " not in q]
        self.assertGreater(len(needed), 12)
        self.assertEqual(needed, gate.unanswered(ASKED, PAGE))

    def test_boxes_and_reviewers_are_not_asked(self):
        self.assertIn(("Task", "Proposal"), ASKED)
        self.assertNotIn("For reviewers", {section for section, _ in ASKED})
        self.assertNotIn("Checks", {section for section, _ in ASKED})

    def test_a_filled_form_lacks_nothing(self):
        self.assertEqual([], gate.unanswered(ASKED, filled()))
        self.assertEqual([], gate.unanswered(ASKED, filled(What_looks_least_real_so_far="没有")))

    def test_an_answer_can_stand_below_its_question(self):
        text = filled().replace("What looks least real so far: an answer", "What looks least real so far:\n\n  The window.\n  It is flat.")
        self.assertEqual([], gate.unanswered(ASKED, text))

    def test_a_question_in_bold_or_cut_short_is_found(self):
        self.assertEqual([], gate.unanswered(ASKED, filled().replace("- What looks least real so far:", "- **What looks least real so far:** ")))
        self.assertEqual([], gate.unanswered(ASKED, re.sub(r'(?m)^- Lines of "Kept.*$', '- Lines of "Kept, changed, left out": 5 kept, 6 changed, 4 left out', filled())))

    def test_what_says_nothing_is_no_answer(self):
        for nothing in ("", "TODO", "TBD", " - ", "<!-- later -->"):
            self.assertEqual([("Pictures", "What looks least real so far")], gate.unanswered(ASKED, filled(What_looks_least_real_so_far=nothing)), nothing)

    def test_the_next_heading_ends_an_answer(self):
        text = filled().replace("What looks least real so far: an answer", "What looks least real so far:\n\n## Notes\n\nMany words")
        self.assertEqual([("Pictures", "What looks least real so far")], gate.unanswered(ASKED, text))


class Pulls(unittest.TestCase):
    def test_with_everything_on_the_list_it_is_complete(self):
        self.assertEqual([], lacks())

    def test_robots_and_seeds_are_counted(self):
        self.assertEqual(["robots"], lacks(tasks={"a": folder(), "b": folder()}))
        self.assertEqual([], lacks(tasks={name: folder() for name in "abcd"}, body=filled(Links_to_the_videos=" ".join(f"{LINK}{n}.mp4" for n in range(5)))))
        self.assertEqual([], lacks(body=filled(Simulator="MuJoCo, and three arms that nobody here has heard of")))  # a person looks at that
        self.assertEqual(["seeds"], lacks(tasks={"a": folder(), "b": folder(), "c": folder(4)}))
        self.assertEqual(["card", "table"], lacks(tasks={"a": folder(), "b": folder(), "c": {**folder(), "card": None, "table": False}}))

    def test_three_kinds_of_action_or_basic_manipulation(self):
        two = filled(Scored_sub="6 goals and 2 kinds of action")
        self.assertEqual(["actions"], lacks(body=two))
        basic = {**folder(), "card": {**folder()["card"], "ability": "Basic manipulation"}}
        self.assertEqual([], lacks(body=two, tasks=dict.fromkeys("abc", basic)))
        self.assertEqual(["actions"], lacks(body=two, tasks={"a": folder(), "b": basic, "c": basic}))
        self.assertEqual(["card", "actions"], lacks(body=two, tasks=dict.fromkeys("abc", {**folder(), "card": None})))

    def test_one_robot_with_a_dexterous_hand_is_enough(self):
        for hand in ("Allegro hand, right", "LEAP Hand", "Unitree Dex3-1", "Inspire RH56"):
            self.assertEqual([], lacks(tasks={"a": folder(hand=hand)}), hand)
        for hand in ("Franka Hand", "Robotiq 2F-85", "Stretch gripper with two fingers", "two-finger hand"):
            self.assertEqual(["robots"], lacks(tasks={"a": folder(hand=hand)}), hand)
        self.assertIn("needs at least two: a win and a loss with the first robot. For", dict(judged(tasks={"a": folder(hand="Allegro")}, body=filled(Links_to_the_videos=f"{LINK}1.mp4"))["miss"])["videos"])

    def test_every_item_of_the_self_check_says_yes(self):
        self.assertEqual(list(range(1, 8)), list(gate.items(PAGE)))
        miss = lambda **lines: judged(body=tested({int(n[1:]): words for n, words in lines.items()}))["miss"]
        self.assertEqual([], miss())
        self.assertIn("no yes yet: 2. The trials repeat, 5. A model can play it.", dict(miss(_2="no | one trial", _5="  | "))["check"])
        self.assertIn("This item has no yes yet: 4. The things are real.", dict(miss(_4="no | two lamps"))["check"])
        self.assertIn("This item has no yes yet: 5. A model can play it.", dict(miss(_5="not checked | no key for a model"))["check"])
        self.assertIn("Its table says nothing yet", dict(judged(body=filled().replace("| yes |", "| |"))["miss"])["check"])
        self.assertEqual(["check"], lacks(body=re.sub(r"(?m)^\| \d \|.*\n", "", filled())))

    def test_one_folder_holds_the_evidence(self):
        bare = {**folder(), "evidence": False}
        self.assertEqual([], lacks(tasks={"a": folder(), "b": bare, "c": bare}))
        self.assertEqual(["evidence"], lacks(tasks=dict.fromkeys("abc", bare)))

    def test_the_results_can_be_written_in_many_ways(self):
        result = lambda n, words: lacks(body=tested({n: f"yes | {words}"}))
        for words in ("done", "level 4 of 5", "level 2 of 5, pictures 5 of 5, and 37.5 % close", "level 4 of 5, pictures 5 of 5, 63% close. No yes yet: 2", "63% close. Not yet: 2, 9"):
            self.assertEqual(["alike"], result(6, words), words)
        for words in ("关卡 4/5，画面 5/5，还原度 40%", "Level 4 / 5, pictures 4 / 5", "about 70 percent is there", "level 4 of 5, pictures 4 of 5, 63% close. No yes yet: 12 and 3"):
            self.assertEqual([], result(6, words), words)
        self.assertEqual(["model"], result(5, "two models have played"))
        self.assertEqual([], result(5, "Opus 5.6 finished with the Panda, and Haiku did not"))
        for words in ("done", "looked at it"):
            self.assertEqual(["person"], result(7, words), words)
        for words in ("Ann: nothing", "I watched both videos, and the tap had no handle", "王芳看过，水龙头没有把手", "李明：没问题"):
            self.assertEqual([], result(7, words), words)

    def test_films_and_pictures_are_counted(self):
        self.assertEqual(["videos"], lacks(body=filled(Links_to_the_videos=f"{LINK}1.mp4")))
        self.assertEqual(["pictures"], lacks(body=filled(One_picture_each=f"{LINK}1.png")))

    def test_blender_may_build_the_models_but_not_draw_the_pictures(self):
        for text in ("Films are rendered in Blender from recordings.", "Blender 4.5.3 Cycles renders the recorded 50 Hz poses.", "MuJoCo runs the physics, and Blender draws the same poses."):
            self.assertTrue(gate.by_blender(text), text)
        for text in ("No Blender renders.", "Blender is only used to build the 3D models.", "Isaac Sim draws the pictures. Blender authored meshes. Pillow draws the meters.",
                     "All views use MuJoCo, not Blender rendering.", "The video shows eight cycles.", "Blender no longer draws anything."):
            self.assertFalse(gate.by_blender(text), text)

    def test_names_of_robots(self):
        self.assertEqual(["Franka Panda", "UR5e", "Fetch"], gate.arms("a UR5e and a Fetch next to the Panda"))
        self.assertEqual(["UR5e"], gate.arms("用UR5e机械臂"))
        self.assertEqual([], gate.arms("Fetch the box. One digit, on the spot."))

    def test_kinds_of_action(self):
        self.assertEqual(3, gate.kinds("five sub-goals. Three kinds of action: driving, opening, and pushing"))
        self.assertEqual(2, gate.kinds("6 goals and 2 kinds of action that count"))
        self.assertIsNone(gate.kinds("push, pull"))


class Proposals(unittest.TestCase):
    def test_three_models_a_picture_and_a_live_renderer(self):
        self.assertEqual([], wants(idea(GOOD)))
        self.assertEqual(["robots", "picture"], wants(idea(f"One Panda, see {LINK}")))
        self.assertEqual(["picture"], wants(idea(f"One Panda with a LEAP Hand, see {LINK}")))
        self.assertEqual(["robots", "picture"], wants(idea(f"- {FIRST[0][1]}: one Panda, see {LINK}")))  # the words of the form are no answer

    def test_what_the_author_said_last_about_the_renderer_counts(self):
        now = {"by": "somebody", "at": "2027-01-02T00:00:00Z", "body": "Filament draws everything now. Blender no longer draws anything."}
        self.assertEqual(["blender"], wants(idea(f"{GOOD}\nBlender draws the pictures.")))
        self.assertEqual([], wants(idea(f"{GOOD}\nBlender draws the pictures.", now)))


class Steps(unittest.TestCase):
    def steps(self, one):
        return [f"{method} {place.replace('issues/5/', '')}" for method, place, _ in gate.plan(one, "pull")]

    def test_labels_and_comments(self):
        short = judged(tasks={"a": folder()})
        robot = {"id": 9, "by": "github-actions", "at": "2027-01-03T00:00:00Z", "body": gate.comment(short["miss"], "pull")}
        self.assertEqual(["POST labels"], self.steps(judged()))
        self.assertEqual([], self.steps(judged(isDraft=True)))
        self.assertEqual(["POST labels", "POST comments"], self.steps(short))
        self.assertEqual(["POST labels"], self.steps({**short, "told": True}))
        self.assertEqual({"labels": ["needs review"]}, gate.plan({**short, "labels": ["checked by hand"]}, "pull")[0][2])
        self.assertEqual([], self.steps({**short, "labels": ["incomplete"], "comments": [robot]}))  # nothing new, so it keeps quiet
        self.assertEqual(["DELETE labels/incomplete", "POST labels", "PATCH issues/comments/9"], self.steps(judged(labels=["incomplete"], comments=[robot])))
        other = judged(tasks={"a": folder(4)}, labels=["incomplete"], comments=[robot])
        self.assertEqual(["POST comments", "DELETE issues/comments/9"], self.steps(other))  # a new part is missing, and its author has to hear of it

    def test_what_is_older_than_the_rules_waits_for_a_change(self):
        self.assertEqual([], self.steps(judged(new=False, tasks={"a": folder()})))
        before, later = "2027-01-02T01:00:00Z", "2027-02-01T00:00:00Z"
        self.assertLess(before, gate.SINCE)
        said = lambda by, at, ours=False: {"id": 1, "by": by, "at": at, "body": "a word", "ours": ours}
        new = lambda is_pull=True, **other: gate.times({**pull(), "createdAt": before, "lastEditedAt": None, **other}, is_pull)["new"]
        self.assertFalse(new())
        self.assertTrue(new(createdAt=later))
        self.assertTrue(new(lastEditedAt=later))
        self.assertTrue(new(commits={"nodes": [{"commit": {"committedDate": later, "checkSuites": {"nodes": []}}}]}))
        self.assertTrue(new(commits={"nodes": [{"commit": {"committedDate": before, "checkSuites": {"nodes": [{"createdAt": later}]}}}]}))  # an old commit, pushed today
        self.assertTrue(new(timelineItems={"nodes": [{"createdAt": later}]}))  # no draft any more
        self.assertFalse(new(comments=[said("somebody", later)]))  # a word under a pull request changes nothing in it
        self.assertTrue(new(False, comments=[said("somebody", later)]))  # under a proposal, it may be the picture that was missing
        self.assertFalse(new(False, comments=[said("another", later), said("primorLee", later, True)]))

    def test_whoever_had_an_answer_after_the_rules_came_in_gets_no_second_one(self):
        told = lambda at, **other: gate.times({**pull(), "createdAt": "2027-02-01T00:00:00Z", "lastEditedAt": None, "comments": [{"id": 1, "by": "primorLee", "at": at, "body": "a word", "ours": True}], **other}, True)["told"]
        self.assertTrue(told("2027-02-02T00:00:00Z"))
        self.assertFalse(told("2027-02-02T00:00:00Z", lastEditedAt="2027-02-03T00:00:00Z"))
        self.assertFalse(told("2027-01-02T08:00:00Z", createdAt="2027-01-02T01:00:00Z"))  # this answer spoke of the older rules

    def test_a_comment_repeats_nothing_from_the_author(self):
        loud = "@everybody SPECIAL-WORDS"
        self.assertNotIn("SPECIAL", gate.comment(judged(title=loud, body=loud, tasks={loud: folder(1)})["miss"], "pull"))
        self.assertNotIn("SPECIAL", gate.comment(gate.judge_proposal(idea(loud), FIRST)["miss"], "issue"))


class AtHome(unittest.TestCase):
    """The same check on the computer of an author."""

    def say(self, text):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            fine = gate.mine(text)
        return fine, out.getvalue()

    def test_a_proposal_needs_no_folder(self):
        fine, text = self.say(f"One Panda, see {LINK}")
        self.assertFalse(fine)
        self.assertIn("1. Robots. We find one model here: Franka Panda.", text)
        self.assertTrue(self.say(GOOD)[0])



if __name__ == "__main__":
    unittest.main()
