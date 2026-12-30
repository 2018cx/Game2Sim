# Steps 5 to 7: Scores, plans, and tests

## Step 5: The score and the end

- Keep the score of the game as `source_score`. If it is too coarse to compare policies, add a `benchmark_score` of your own and report both.
- Report completion next to the average score. Points for parts of the goal can make a hard level look easy.
- Keep these apart: completed, lost by the rules, out of time by a rule of the game, out of time by a limit you added.
- If the game allows endless attempts, set a goal and a deadline, and use the same goal when you compare with the game.
- Compute the goal from what the level holds, so that it moves when the level changes.
- Check that the goal cannot be reached without the thing you test. Add up everything that can be had without it. The sum must stay below the goal.
- If the game has a time limit, scale it by the factor from step 3. Set a limit of your own last: run both plans without a limit, and put the limit between the slowest win and the fastest loss.
- Give every loss a reason in words, in the trace.

`run(plan, seed, rules_off)` in `env/trial.py` plays one trial from the seed alone. The same plan, seed, and code must give the same trial. Use one random generator per purpose, so that a plan that draws a number does not move the furniture. If the simulator does not repeat exactly, run several trials per seed with `--repeats` and say so.

Before any plan exists, run two short tests:

1. **Nobody acts.** Let the level stand for a minute. Nothing may move, break, score, or lose points.
2. **The robot stands still in front of each danger**, once with something in between. Each danger must warn, act, and cost exactly what the rules say.

## Step 6: The plans

| Plan | What it is for | How to write it |
|---|---|---|
| Winning | The level can be won | The plan that wins the game |
| Losing | The level tests what it should | The same skills with one different decision |
| Shortcut | The level cannot be cheated | Things the game does not allow and physics does |

- All plans call the same skills for driving, gripping, and placing. If one plan has its own way to grip, the comparison tests the grip.
- Put a time limit on every wait, chase, and retry in a plan.
- For the shortcut, try to throw, push along the floor, drop from a height, block a character, wedge something under a door, stand where nothing can reach, wait forever, and leave out the helper that the level is built around. If a cart, a tool, or a partner is the heart of the level, a plan without it has to do clearly worse. In our first example, carrying everything by hand turned out to be faster than using the cart.
- For careful handling, add players of different care. Give them errors in where they aim, how firmly they grip, and how fast they drive, and let physics decide what breaks. A perfect plan shows that a level can be won. Careless ones show whether it is hard.
- When you change friction, force, or mass, set the errors of the careless players again.
- If the task is meant for a model that uses tools or commands, let one plan use only those, and let it wait for as long as the model will think. It finds most faults of the tools before a model does.

The plans may know where everything is. They show that a level can be won, not that everything needed can be seen. Say so in the report.

## Step 7: The three checks

```bash
python SKILL/scripts/run_trials.py tasks/<task-id>
python SKILL/scripts/check_task.py tasks/<task-id> --write
```

| Check | Passes when | If it fails |
|---|---|---|
| 1. Compare the plans | The winning plan completes every trial, and the losing plan none | A win that fails: look at grasps, times, and blocked ways. A loss that completes: the level is too easy, or it does not test this decision |
| 2. Switch the tested rule off, same seeds | The losing plan completes the trials it lost | It lost for another reason. Read the trace of one trial |
| 3. Try the shortcut | It scores no more than the winning plan | Close the way in the scene, in the detector, or in the list of forbidden actions, and run all plans again |

- Tasks where working slowly is enough need check 1 with the winning plan only, and check 3. Write the reason into `why_no_rule_off` in `task.json`.
- If two abilities cannot be separated, or the difficulty lies in the task itself, as with two robots that must act together, test the parts one by one: one robot alone, each action alone.
- Switching one rule off can leave a second one that does the same. A door for two is a second rule of cooperation.
- A tie in check 3 can hide a forbidden way. List forbidden events in `prohibited_events`, so that the table shows them.
- `check_task.py` prints how the trials ended. The losing plan should end by the rule you test, and not by a dropped object or a blocked robot.

### Find the cause before you repair

1. Take one failed trial, and find the first moment at which it left the plan.
2. Name a time and a measured number. "It slid 1.5 cm at 41.2 s, when the base stopped" is a cause. "The grasp is unstable" is not.
3. Change one thing, and repeat this trial. Then run all of them.
4. Write a test that fails without the repair.

Record positions, joints, contacts, and events of every trial, so you can do this without playing it again.

### Seeds

- Declare the seeds in `task.json` before the final run. 16 per plan are enough to see a clear difference and too few for a close one.
- Check that the seeds change the trial. Three wins that are the same trial are one proof.
- Do not drop a seed because it fails. If a layout cannot be won, repair the generator, and draw all seeds again.

### More levels

Finish one level first. Then give each further level a difficulty that no other level has, and write it as one sentence per level. More rooms and more objects are not a new difficulty. The page [scaling.md](scaling.md) covers many layouts, many levels, and how to choose among them.

### Many trials

- Most games need no pictures to be played, so run the trials without a renderer.
- One simulator process per share: `--part 1/8` to `--part 8/8`, then `--merge`.
- Run from a frozen copy of the code, and print its version at the start. Do not change a folder that running trials read from.
- Look at how many trials and tests really ran, not only at the exit code.
- After each change to shared code, play a few old trials again and compare every number. `run_trials.py --replay` does this.
- Set a stop rule. After the last change, freeze the code and play the final table once. The report uses only these trials.

## Done when

- [ ] The three checks pass, or the README says which one does not and why.
- [ ] The trials end for the reasons they should.
- [ ] `--replay` gives the same numbers, or the README says how much they differ.
- [ ] You looked for a shortcut in earnest, and wrote down what you tried.
- [ ] The results table and a short recording are ready. **Show them and wait for a yes.**
