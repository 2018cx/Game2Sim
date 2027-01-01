# Car Mechanic Simulator 2021: Airbox service with two spare-condition choices

The robot must open both retainers, remove the enclosing cover and worn filter, choose a suitable spare, restore the cover and retainers, and physically submit the job. Two otherwise identical service plans differ only in the choice of a 92% or 48% spare for an 80% work-order threshold. This tests the dependency sequence and procurement-condition decision, not a real vehicle maintenance procedure.

## Task

- Task ID: `car-mechanic-simulator-2021-airbox-service`.
- Ability: understanding mechanisms and job-order condition.
- Authors: Xiao Cui (@2018cx), contribution direction. AI-assisted implementation and QA disclosed in the work record; no human review or official acceptance claimed.
- [Numerical source rules and adaptations](RULES.md) and [provenance](ASSETS.md).
- Three independent physical action categories: friction grasp, physical controlled placement, and spring-retainer/test control press. Movement between fixtures is additional, not three artificial stages counted within grasp.

## Environment

PyBullet 3.2.7 DIRECT (CPU-only); Python 3.11, numpy and Pillow pinned. An original stationary industrial fixture on an original partial-vehicle engine-bay fixture in a textured enclosed workshop (raised hood, wheel/fender assembly, intake duct and cabinets) is manipulated by a five-axis Cartesian gantry with independently force-limited parallel jaws. The housing encloses the filter, the lid rests on real rigid supports, and its mechanical latch constraint prevents forced lifting until both retainers release. Grasp is friction-only and unsupported components fall under gravity. Contact detection uses 60 Hz for four samples. Reassembly activates the retainer constraint only if the lid is physically in position.

Random seeds 81–96 shift fixture, spare, parking, scrap and TEST coordinates and swap the two labeled spare conditions. The reference policy sees position to test feasibility. The policy-facing interface exposes only two camera pictures, gantry XYZ proprioception, the in-game-like spare condition inspection panel, locked states, clock, progress and order outcome. It does not return exact part positions, object IDs or hidden seed.

From the task folder launch `python -m env.trial --serve --seed 81`; JSONL request tools:
- `{"tool":"observe"}`: returns current public display, including two Base64 JPEGs.
- `{"tool":"move","x_m":0.1,"y_m":-0.2,"z_m":0.29}`: motor-controlled target, limits ±0.80, ±0.58, z 0.035–0.40 m.
- `{"tool":"grasp"}` or `{"tool":"release"}`: force-limited jaws.
- `{"tool":"wait","seconds":0.4}` or `{"tool":"quit"}`.
- The two yellow retainers are beside the airbox, nominal center (0,−0.25), x offset ±0.157 m. Physically close empty jaws, position the left jaw over the observed button, press down to tool z about 0.105 m, and lift. The TEST control at nominal (0.57,−0.27) uses the same physical skill. Spare trays nominally (0.20,0.29) and (0.50,0.29), lid parking (−0.57,0.15), old-filter tray (−0.26,0.34). Positions vary by seed. The upper resting grip for the lid is about 34 mm above its body center, on the collision-backed handle, to avoid contacting the parking pad.

## Run it

```bash
python -m pip install -r tasks/car-mechanic-simulator-2021-airbox-service/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/car-mechanic-simulator-2021-airbox-service --replay --seeds 81
python skills/game2sim/scripts/check_task.py tasks/car-mechanic-simulator-2021-airbox-service
```

The supported function interface is `env.trial:run(plan, seed, rules_off)`; other policies can add a callable to policies/plans.py.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `qualifying_spare` | 16/16 | 0 | 24.1 | 1 | 100 |
| Losing plan | `under_condition_spare` | 0/16 | 0 | 25.21 | 0 | 88.89 |
| Losing plan, tested rule off | `under_condition_spare` | 16/16 | 0 | 24.08 | 1 | 100 |
| Shortcut | `submit_untouched` | 0/16 | 0 | 2.41 | 0 | 0 |
<!-- /results -->

Videos: [passing service](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/f53a518622b18ca781be139fc2b3ceb3f8fcd3b0/airbox-win-81.mp4), [identical service with failing stock](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/f53a518622b18ca781be139fc2b3ceb3f8fcd3b0/airbox-lose-81.mp4). [Full recordings: every declared seed plus failure](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/f53a518622b18ca781be139fc2b3ceb3f8fcd3b0/airbox-recordings.tar.gz), [SHA256 manifest](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/f53a518622b18ca781be139fc2b3ceb3f8fcd3b0/airbox-manifest.json).

[Actual shop view](evidence/shop.png), [overview](evidence/overview.png), [wrist](evidence/wrist.png), [measured clip press](evidence/latch.png). Source-game gameplay comparison is not independently performed; part order and condition semantics are source-referenced. No actual car maintenance, deployed policy or pressure/airflow certification claimed.

## Work record

[Development notes](NOTES.md). GPT-6.2 Sol assisted original task implementation and reproducible evidence. No claimed hours of personal game play or physical repair work.

Exact evaluated runtime source is available as an [immutable Git bundle](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/f53a518622b18ca781be139fc2b3ceb3f8fcd3b0/airbox-source.bundle) (prerequisite upstream 3c397d0, evaluated commit e7908bdc). All published artifacts are covered by the [SHA-256 manifest](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/f53a518622b18ca781be139fc2b3ceb3f8fcd3b0/airbox-SHA256SUMS.txt).
