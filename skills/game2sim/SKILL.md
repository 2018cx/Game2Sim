---
name: game2sim
description: Turns a mechanic from a video game into a robot task in a physics simulator. The goals, rules, levels, and scoring of the game stay, and a robot does by hand what the player did with buttons. Covers choosing a part of a game, writing down its rules with sources, picking the robot, physical actions and events, an original scene, scoring, plans that should win and lose, tests, growing one level into many layouts and levels, and the pull request to the Game2Sim repository. Use it when someone wants to build a robot benchmark, task, or simulation environment from a game or a game idea, to bring a game level into Isaac Lab, MuJoCo, or another simulator, to find out whether a game suits a robot, or to test or review such a task. Works with any game, any robot, and any physics simulator.
---

# Game2Sim

The game sets the task, and a robot does the work. Keep the goals, the rules, the levels, and the scoring. Replace the controls: what the player did with a button, the robot does with motion and contact.

```
in the game    a button     the game moves things            event   rule   score
in simulation  the robot    motion and contact move things   event   rule   score
```

The right half stays the same. Every step below protects it.

`SKILL` stands for the folder of this file.

## Before you start

Find out the following. Look in the request, the repository, and the computer first. Ask for the rest in one message, with your suggestion for each point.

1. The game, and the **one part** of it to build. One part is one interaction with its own outcome, such as "load parcels before the time is up".
2. The simulator and its version. Take what is installed if nobody has a preference.
3. The robot, if one is given. Otherwise step 2 finds it.
4. Where long jobs may run, and what must not run on this computer.
5. Whether the task goes into the Game2Sim repository. Then its proposal has to be confirmed before you build a lot, see [CONTRIBUTING](https://github.com/primorLee/Game2Sim/blob/main/CONTRIBUTING.md).

Then make the folder. Every `TODO` in it is something to fill in on the way.

```bash
python SKILL/scripts/new_task.py <game>-<part> --into tasks
```

## How to work

**Stop three times and show the person what you have.** Go on when they agree.

| When | What to show |
|---|---|
| After step 2 | One page: the part, its rules with sources, what makes it hard, the robot, the winning plan, the losing plan, the shortcut, and what you leave out |
| After the first pass through step 7 | The task built from plain boxes, its results table, and a short recording |
| Before you finish the look | One finished spot, seen through the robot's own camera |

**Boxes before looks.** Build the whole task from plain boxes, pass the checks, and make it look real afterward. A layout is cheap to change while it is made of boxes.

**One level before many.** Finish one from the rules to the report. Then grow it: seeds give new layouts, levels give new difficulties, and games give new rules.

**Every number has an origin.** Mark it as source, measured, or own choice. Do not fill a gap with a guess that looks like a fact.

**Nothing is staged.** Objects fall, slip, and break because physics makes them. Never script an accident or a success, never glue an object to a hand, and never move an object by setting its position during a trial.

**Measure, then change one thing.** When something fails, find the first moment at which it went wrong. Write down what you tried and what came out, so that nobody tries it again.

**Keep the state in files.** `NOTES.md` in the task folder says what is done, what is open, and what failed. Another person or assistant can go on from there without this conversation.

## The eight steps

### 1. Extract the rules and the goal

Read [references/rules.md](references/rules.md).

- Check that the part suits a robot: most of the work is done by hand, how well it is done changes the outcome, and it is still the same game without combat and impossible actions.
- Write each rule as an event and what it changes, with its number, unit, and source, in `RULES.md`.
- Record scoring, start, end, other characters, and what the player cannot do.
- Name the ability it tests. This gives you the plan that should win and the plan that should lose.
- Write the rules as code in `env/rules.py`, without any simulator, with one test per rule.

**Done when** the tests pass and both plans, played by the rules alone, end as they do in the game.

### 2. Choose the robot

Read [references/robot.md](references/robot.md).

- Take the simplest base, hand, and number of robots that can do the work.
- Measure what it can do before you design around it: reach, payload, grip width, speed, turning space.
- Decide what it sees and what it controls. It gets what a player could see, and nothing else.

**Done when** the robot can reach, hold, and carry every kind of object of the task in an empty scene. **Now stop and show the brief.**

### 3. Design the physical actions

Read [references/physics.md](references/physics.md).

- Replace every button by an action with contact, and name the event it should cause.
- Take or write a detector for each event, in `env/detect.py`. Detectors say what happened. Rules say what it costs.
- Fit sizes, times, and quantities to the robot. Scale all times by one factor. Keep the order of events and the intended difficulty.
- Test each action alone, many times, before you put them together.

**Done when** each action works in a small test scene, and each detector fires once when it should and never when it should not.

### 4. Build the scene

Read [references/scene.md](references/scene.md).

- Lay the scene out in plain boxes from code, with every random choice driven by the seed.
- Check that everything can be reached, that every passage is wide enough, and that nothing moves at the start.
- Make it look real only after step 7 has passed. Keep what is seen apart from what is touched, so the look can change and the results stay.
- Build or collect your own assets with licenses that allow sharing. Use nothing from the game.

**Done when** the same seed gives the same start, and a robot can finish the level without touching a wall.

### 5. Set the score and the end

Read [references/testing.md](references/testing.md), first part.

- Keep the score of the game. Add a second score only if the first is too coarse, and report both.
- Report completion on its own. Tell a loss by the rules apart from a timeout that you added.
- If the game has a time limit, scale it by the factor from step 3. Set a limit of your own last, from measured times: longer than the winning plan needs, shorter than the losing plan needs.

**Done when** `env/trial.py` plays one trial from a seed and returns completion, timeout, time, score, start, and events.

### 6. Write the plans

Read [references/testing.md](references/testing.md), second part.

- Write a winning plan, a losing plan, and a shortcut, in `policies/plans.py`.
- Let them share the same skills, such as drive, grip, and place. They differ in one decision.
- Let the losing plan lose because of that decision, and never because it handles things worse.
- For the shortcut, look for things the game does not allow but physics does: throwing, pushing along the floor, blocking a character, waiting forever.

**Done when** all three run through without help. For tasks where working slowly is enough, a winning plan and a shortcut are enough.

### 7. Test and report

Read [references/testing.md](references/testing.md), third part.

```bash
python SKILL/scripts/run_trials.py tasks/<task-id>
python SKILL/scripts/check_task.py tasks/<task-id> --write
```

- **Check 1.** The winning plan completes every trial, and the losing plan none.
- **Check 2.** With the tested rule switched off and the same seeds, the losing plan completes the trials it lost.
- **Check 3.** The shortcut scores no more than the winning plan. If it ties, read its trace.

When a check fails, read the trace of one failed trial before you change anything. Then go back to step 3 or 4. Report a check that still fails. **After the first pass, stop and show the results.**

**Done when** the numbers in the report come from the trial table, and nothing in the report was not run.

### 8. Prepare the submission

Read [references/report.md](references/report.md).

- Fill in `README.md`, `RULES.md`, and `ASSETS.md`. Say what is simplified and what was not tested.
- Record a whole trial from the view the game has, and one that fails.
- Run everything once more from a clean copy of the repository, with only the commands in the README.
- Run `check_task.py` until it reports no problem. Then open a draft pull request.

**Done when** someone who has never seen the task can reset it and repeat one row of the table.

## Then grow it

Read [references/scaling.md](references/scaling.md). Start when the first level has passed step 7.

- Scan a hundred layouts or more by program before you play any of them. Repair the generator when a layout has a problem, and do not drop the seed.
- Play the winning plan on seeds that nobody used while building, and report every result.
- Add levels that are each hard in a way no other level is.
- Keep the seeds for building, training, and testing apart.

```bash
python SKILL/scripts/scan_layouts.py tasks/<task-id> --seeds 0-159
```

**Done when** the scan finds no problem and the README gives the results on new seeds.

## Do not

- Copy models, textures, sounds, maps, or code from the game, or make a scene that looks like its artwork.
- Claim a result that nobody ran, or a match with the original game that nobody compared.
- Change a rule in silence so that a plan wins. Change the scene or the numbers, and write it down.
- Tell the policy things no player could know, such as exact positions or whether its grip holds.
- Put passwords, tokens, host names, or paths of your computer into the task folder.
- Download large files, spend money, or publish anything without asking the person first.

## Pages and files

| | |
|---|---|
| [references/rules.md](references/rules.md) | Finding a part, sources, the form of a rule, the seven abilities |
| [references/robot.md](references/robot.md) | Base, hand, number of robots, what to measure, what it sees |
| [references/physics.md](references/physics.md) | Actions, events, gripping, tools, time steps, fitting the numbers |
| [references/scene.md](references/scene.md) | Layout, seeds, assets, light, what is seen and what is touched |
| [references/testing.md](references/testing.md) | Scores, plans, the three checks, choosing levels, many trials |
| [references/report.md](references/report.md) | Recordings, films, the README, the pull request |
| [references/scaling.md](references/scaling.md) | More layouts from seeds, more levels, how to scan and sample them |
| [references/problems.md](references/problems.md) | What goes wrong most often, by symptom |
| `assets/task/` | The template of a task folder, copied by `new_task.py` |
| `scripts/` | `new_task.py`, `run_trials.py`, `check_task.py`, `scan_layouts.py`, for Python 3.9 or later with nothing to install |
