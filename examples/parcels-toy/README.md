# Worked example: load two parcels before a deadline

This folder shows what a finished task looks like, and it runs on any computer in a few seconds. It has no physics, so it is not a benchmark. A real task puts a simulator in place of `env/world.py` and a robot that has to grip and carry in place of the moving point.

## Read it in this order

1. [RULES.md](RULES.md) holds every rule, its number, and where the number comes from.
2. [env/rules.py](env/rules.py) is the same in code. It knows nothing about a robot or a scene.
3. [env/detect.py](env/detect.py) turns motion into events, such as "this parcel lies still inside the area".
4. [env/trial.py](env/trial.py) plays one trial and reports it.
5. [policies/plans.py](policies/plans.py) holds a winning plan, a losing plan, and a shortcut. They share the same skills and differ in one decision.
6. [task.json](task.json) tells the scripts which plan is which.

## Task

- Ability: time pressure
- Decision being tested: which way to take with a parcel
- Changes to the rules of the game: there is no game behind it, see [RULES.md](RULES.md)

## Environment

- Simulator: none. `env/world.py` moves a point, and Python 3.9 or later is all it needs
- Robot: a point that moves at 1 m/s and takes 2 s to pick up a parcel and 2 s to set it down
- What a policy sees and controls: the plans read the true positions and set the next one
- Your own policy: add a function to [policies/plans.py](policies/plans.py) that takes the world and yields once per step, like `nothing`, which never moves. `python skills/game2sim/scripts/run_trials.py examples/parcels-toy --try nothing` plays it and leaves the results alone
- Start and seeds: a seed places both parcels. Seeds 0 to 15 are reported, and 16 to 159 set the time limit
- What is simplified: everything. A parcel cannot slip, tip, or break

## Run it

From the root of the repository:

```bash
python skills/game2sim/scripts/run_trials.py examples/parcels-toy --replay
python skills/game2sim/scripts/check_task.py examples/parcels-toy
```

A third script looks at many layouts without playing them. It finds that all 160 can be won in time, and it names the most typical ones:

```bash
python skills/game2sim/scripts/scan_layouts.py examples/parcels-toy --seeds 0-159
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `short_way` | 16/16 | 0 | 31.03 | 2 |  |
| Losing plan | `long_way` | 0/16 | 16 | 38 | 1 |  |
| Losing plan, tested rule off | `long_way` | 16/16 | 0 | 44.64 | 2 |  |
| Shortcut | `drive_through` | 0/16 | 16 | 38 | 0 |  |
<!-- /results -->

The losing plan times out on every seed. With the deadline off, it completes every seed, so the deadline is what makes it lose. The shortcut crosses the loading area with each parcel and scores nothing, because a parcel has to lie still. To show that the script is not just clumsy, we changed this rule for a test: a carried parcel counted as soon as it was inside the area, and it kept its point when it left. The shortcut then completed all 16 seeds before the deadline.

## Work record

- Human hours, assistant, and failed attempts: not recorded, because this folder only shows the files
- Known limits: no physics, no robot, and no game to compare with
