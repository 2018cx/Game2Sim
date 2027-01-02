# Car Mechanic Simulator 2021: Airbox service with two spare-condition choices

The robot must open both retainers, remove the enclosing cover and worn filter, choose a suitable spare, restore the cover and retainers, and physically submit the job. Two otherwise identical service plans differ only in the choice of a 92% or 48% spare for an 80% work-order threshold. This tests the dependency sequence and procurement-condition decision, not a real vehicle maintenance procedure.

## Task

- Task ID: `car-mechanic-simulator-2021-airbox-service`.
- Ability: **Basic manipulation** (catalog scene: understanding mechanisms); nine scored sub-goals and one unambiguous non-grasp/placement action kind: physically pressing spring-retainer/control mechanisms. Half-point class; loss/rule-off additionally retained as stricter causal controls.
- Authors: Xiao Cui (@2018cx), contribution direction. AI-assisted implementation and QA disclosed in the work record; no human review or official acceptance claimed.
- [Numerical source rules and adaptations](RULES.md) and [provenance](ASSETS.md).
- Native finger grasp and placement are executed and recorded but are deliberately not counted as separate qualifying action kinds under the current length rule. The spring-retainer and TEST press count as the same action kind.

## Environment

PyBullet 3.2.7 DIRECT (CPU-only); Python 3.11, numpy and Pillow pinned. An original stationary industrial fixture on an original partial-vehicle engine-bay fixture in a textured enclosed workshop (raised hood, wheel/fender assembly, intake duct and cabinets) is manipulated by the fixed-base **Franka Emika Panda**, using the unmodified named URDF/mesh assets bundled with PyBullet 3.2.7, seven revolute arm joints and two independently force-limited Panda Hand fingers. Native arm self-contact is active; only the fixed flange/hand overlap is filtered. The grip command is restricted to 47 mm/s and 16 N per finger with a 1 s travel period and native finger-slider synchronization. A conservative native speed interlock near fixed physical buttons and during stationary jaw actions bounds simulated contact transients to 49 mm/s; arm motions outside the interlock use a 2.10 rad/s native ceiling. Every actual solver tick is audited. The housing encloses the filter, the lid rests on real rigid supports, and its mechanical latch constraint prevents forced lifting until both retainers release. Grasp is friction-only and unsupported components fall under gravity. Contact detection uses 60 Hz for four samples. A pressed control cannot fire again until the finger clears the control and the control returns, preventing multiple presses from contact bounce during one sustained press. Reassembly activates the retainer constraint only if the lid is physically in position.

Random seeds 81–96 shift fixture, spare, parking, scrap and TEST coordinates and swap the two labeled spare conditions. The reference policy sees position to test feasibility. The simulator clock pauses while the external caller thinks between tools; actions consume simulated time. The policy-facing interface exposes only two camera pictures, measured end-effector XYZ and all nine real movable-joint positions, the in-game-like spare condition inspection panel, locked states, clock, progress and order outcome. It does not return exact part positions, object IDs or hidden seed.

From the task folder launch `python -m env.trial --serve --seed 81`; JSONL request tools:
- `{"tool":"observe"}`: returns current public display, including two Base64 JPEGs.
- `{"tool":"move","x_m":0.1,"y_m":-0.2,"z_m":0.29}`: motor-controlled target, limits ±0.65, ±0.58, z 0.035–0.48 m (command bounds, not a guarantee of IK reachability). The reference controller interpolates Cartesian waypoints with orientation held downward, solves Panda IK, and drives bounded joint position motors; all motion and contact occurs during simulation stepping.
- `{"tool":"grasp"}` or `{"tool":"release"}`: force-limited jaws.
- `{"tool":"wait","seconds":0.4}` or `{"tool":"quit"}`.
- The two yellow retainers are beside the airbox, nominal center (0,−0.25), x offset ±0.157 m. Physically close empty jaws, center the closed Panda fingers above the observed button, press down to tool z about 0.081 m, and lift. The TEST control at nominal (0.43,−0.27) uses the same physical skill. Spare trays nominally (0.27,0.10) and (0.45,−0.09), lid parking (−0.45,−0.09), old-filter tray (−0.27,0.10). Positions vary by seed. The Panda is mounted at (0,0.28,0), so the trays sit within its reach. The upper resting grip for the lid is about 34 mm above its body center, on the collision-backed handle, to avoid contacting the parking pad.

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
| Winning plan | `qualifying_spare` | 16/16 | 0 | 110.85 | 1 | 100 |
| Losing plan | `under_condition_spare` | 0/16 | 0 | 116.58 | 0 | 88.89 |
| Losing plan, tested rule off | `under_condition_spare` | 16/16 | 0 | 110.62 | 1 | 100 |
| Shortcut | `submit_untouched` | 0/16 | 0 | 12.12 | 0 | 0 |
<!-- /results -->

## Evidence

- [Whole original workshop](evidence/fixed-shop.jpg), [airbox fixture](evidence/fixed-airbox.jpg), [physical friction grasp](evidence/fixed-held-lid.jpg) and [native policy wrist JPEG](evidence/fixed-native-wrist.jpg).
- Videos: [Winning replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-fixed-panda-win.mp4), [shortcut replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-fixed-panda-shortcut.mp4).
- [Full native 16-seed recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-fixed-panda-recordings.tar.gz), [per-tick audit receipts](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-fixed-panda-rate-receipts.tar.gz), [official checker](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-fixed-panda-official-check.txt), [source archive](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-fixed-panda-source.tar.gz) and [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-fixed-panda-SHA256SUMS.txt).
- [Scoped source-feature inventory](SCOPED-SOURCE-INVENTORY.md): the mechanical air-filter service is a composite influenced by the source game, not a complete original car order.

This first robot shares the original procedural wall, cabinet, pegboard material changes and native light parameters with the two other distinct arm models. No scene or rule geometry has changed.

## Work record

AI-assisted implementation and reproducible physical QA. See [development notes](NOTES.md). No hardware trial, source-game complete order equivalence or maintainer acceptance is claimed.
