# Factorio: finite-batch belt production — Clearpath Dingo-D + Franka Panda

## Task

Second physical embodiment of [the fixed Panda task](../factorio-belt-budget); one robot in each run. The referent is Factorio's base-game ore → plate → gear/belt recipe slice, not a Wube-authored level. One coal input and six iron ores must yield four shipped yellow belts. Reserve two plates for the final recipe; sending all six through gears leaves zero direct plates. Disabling just that ingredient requirement recovers the otherwise identical losing plan.

## Environment

The mobile robot combines a published Clearpath Dingo-D chassis and the published Franka Emika Panda arm with its native parallel hand. This is a simulation mount of commercially existing components, not a Clearpath product configuration. The original robot is fixed. The mobile robot starts outside effective reach and must drive in. Bullet models traction as a force-limited longitudinal drive and a bounded heading, retaining Dingo collision and wheel geometry rather than simulating each wheel drive. This is one local workcell, not a mobile navigation level.

- [Live workcell viewport](evidence/dingo-live-viewport.png), [native shop screenshot](evidence/dingo-docked.png), [physical friction grasp](evidence/dingo-real-grip.png), [wrist JPEG presented to policy](evidence/dingo-model-wrist.jpg)
- [720p second-robot win](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-dual-robot-20270102/factorio-dingo-win-41.mp4), [sixteen complete recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-dual-robot-20270102/factorio-dingo-recordings.tar.gz)
- [Trial rows and per-trial events](results/), [empty-cell measurements](evidence/empty-cell-measurements.json), [rules](RULES.md), [assets and capture](ASSETS.md)

## Run it

Python 3.11; pinned PyBullet 3.2.7, CPU DIRECT/TinyRenderer:

    cd tasks/factorio-belt-budget-dingo
    pip install -r env/requirements.txt
    python -m unittest discover -v
    python -m env.trial --seed 41 --plan reserve_plates
    python -m env.trial --seed 41 --plan all_gears
    python -m env.trial --seed 41 --plan all_gears --off belt_needs_plate
    python -m env.trial --seed 41 --plan raw_delivery
    python -m env.trial --seed 41 --serve
    python ../../skills/game2sim/scripts/check_task.py . --strict
    python ../../skills/game2sim/scripts/run_trials.py . --replay --endings

A win contains 14 scored subgoals: six plates, two gears, two belt batches and four shipments. The four action kinds are drive/dock, grasp, place and press a physical recipe spring. Lowering, pinching and lifting count as one grasp. The only hand constraint couples its opposing fingers; no item is attached or welded. Arm commands use a separate collision-less IK model and actual finite-effort joint targets in the 240 Hz live scene.

## Model interface

Serve mode starts with one observation and sends one after each JSONL action. Observations expose overview/wrist JPEGs, base x/yaw, joint positions, TCP, craft counts, shipped quota, clock and selector status; no hidden seeds, exact material locations, or grasp success labels. The replay's model panels are directly decoded from these API JPEGs.

| JSONL tool | Units and behavior |
|---|---|
| {"tool":"drive","x_m":-0.095,"yaw_rad":0} | Lane −0.26…−0.079 m and ±0.06 rad. Bounded translation and steering under live contact; returns attained pose. |
| {"tool":"move","x_m":0.4,"y_m":0.0,"z_m":0.235} | Cartesian target in metres; unreachable targets fail instead of teleporting. |
| {"tool":"grasp"} / {"tool":"release"} | Two friction fingers; each command spends 0.9 simulated seconds. |
| {"tool":"wait","seconds":0.5} / {"tool":"observe"} / {"tool":"quit"} | Wait integrates time. Looking and wall-clock deliberation do not advance the deterministic simulation. |

The scripted references may inspect simulated ground truth. No learned-policy result is claimed. Layout, seeds, rule, scores and timed horizon are identical to the first embodiment. All four primary conditions apply the same initial dock. See [NOTES.md](NOTES.md) for measured limits.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reserve_plates` | 16/16 | 0 | 136.19 | 4 | 100 |
| Losing plan | `all_gears` | 0/16 | 0 | 116.64 | 0 | 0 |
| Losing plan, tested rule off | `all_gears` | 16/16 | 0 | 135.06 | 4 | 100 |
| Shortcut | `raw_delivery` | 0/16 | 0 | 33.48 | 0 | 0 |
<!-- /results -->

## Work record

See [NOTES.md](NOTES.md) for the test fixtures, simulator measurements and human/AI attribution.
