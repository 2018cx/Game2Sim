# Car Mechanic Simulator 2021: Airbox service with two spare-condition choices

The robot must physically open the service bonnet, pull both retainers, remove the enclosing cover and worn filter, choose a suitable spare, restore the cover and retainers, physically press the support-release pin to let the bonnet close, and physically submit the job. Two otherwise identical service plans differ only in the choice of a 92% or 48% spare for an 80% work-order threshold. This tests the dependency sequence and procurement-condition decision, not a real vehicle maintenance procedure.

## Task

- Task ID: `car-mechanic-simulator-2021-airbox-service-iiwa`.
- Ability: **Understanding mechanisms; long-horizon.** Each of the 16 exact native winning traces verifies 11 physical scored subgoals and 3 distinct non-grasp/place action kinds: opening the native hinged bonnet, pulling constrained retained sliders, pressing the native TEST/pin.
- Authors: Xiao Cui (@2018cx), contribution direction. AI-assisted implementation and QA disclosed in the work record; no human review or official acceptance claimed.
- [Numerical source rules and adaptations](RULES.md) and [provenance](ASSETS.md).
- Native grasp and placement are not counted. Distinct verified qualifying actions are opening a physical revolute bonnet, pulling retained native sliders through a finite guide against passive detent, and pressing a separate sprung TEST control. Reclosing and reseating are not counted as additional kinds.

## Environment

PyBullet 3.2.7 DIRECT (CPU-only); Python 3.11, numpy and Pillow pinned. The same authored rigid engine-bay workshop and four-part fixture used by the Franka Panda variant is operated by the fixed-base **KUKA LBR iiwa 14 R820** with seven native articulated axes, using the real named arm URDF and meshes supplied with the pinned PyBullet package. A physical 30 mm inertial metal flange attaches the real Franka Hand; two native force-limited prismatic fingers grip by friction. The installed model's original geometry, joints, and collision meshes remain active. Native joint motor commands and solver measurements are audited per axis. Arm solver velocity ceiling 1.29 rad/s, finger contact interlock 49 mm/s, commanded finger speed 47 mm/s, capped effort 16 N per finger. The spring and latch detection, numerical thresholds, objects, seeded positions, scoring, and failure conditions are identical to the fixed Panda task. Only model-specific placement, kinematic controller and safe approach parameters differ.

Random seeds 81–96 shift fixture, spare, parking, scrap and TEST coordinates and swap the two labeled spare conditions. The reference policy sees position to test feasibility. The simulator clock pauses while the external caller thinks between tools; actions consume simulated time. The policy-facing interface exposes only two camera pictures, measured end-effector XYZ and all 9 real movable-joint positions, the in-game-like spare condition inspection panel, locked states, clock, progress and order outcome. It does not return exact part positions, object IDs or hidden seed.

From the task folder launch `python -m env.trial --serve --seed 81`; JSONL request tools:
- `{"tool":"observe"}`: returns current public display, including two Base64 JPEGs.
- `{"tool":"move","x_m":0.1,"y_m":-0.2,"z_m":0.29}`: motor-controlled target, limits ±0.65, ±0.58, z 0.035–0.48 m (command bounds, not a guarantee of IK reachability). The native KUKA inverse-kinematics controller interpolates Cartesian waypoints, deliberately cants the wrist for the physical support pin, and drives bounded joint position motors; all motion and contact occurs during simulation stepping.
- `{"tool":"grasp"}` or `{"tool":"release"}`: force-limited jaws.
- `{"tool":"wait","seconds":0.4}` or `{"tool":"quit"}`.
- The bonnet rotates on a physical hinge. Grasp its actual handle and follow the hinge arc. With the bonnet open, the two retainers at nominal x offsets ±0.157 m from the airbox must be physically pulled along their guides, not pushed as buttons. Re-seat them after cover replacement. Physically press the separate TEST control only after closing the bonnet. The fixed robot and seeded placement coordinates differ only by the stated model mounting pose; see env/layout.py. The lid handle sits about 34 mm above the cover body center.

## Run it

```bash
python -m pip install -r tasks/car-mechanic-simulator-2021-airbox-service-iiwa/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/car-mechanic-simulator-2021-airbox-service-iiwa --replay --seeds 81
python skills/game2sim/scripts/check_task.py tasks/car-mechanic-simulator-2021-airbox-service-iiwa
```

The supported function interface is `env.trial:run(plan, seed, rules_off)`; other policies can add a callable to policies/plans.py.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `qualifying_spare` | 16/16 | 0 | 209.23 | 1 | 100 |
| Losing plan | `under_condition_spare` | 0/16 | 0 | 214.85 | 0 | 90.91 |
| Losing plan, tested rule off | `under_condition_spare` | 16/16 | 0 | 208.88 | 1 | 100 |
| Shortcut | `submit_untouched` | 0/16 | 0 | 10.51 | 0 | 0 |
<!-- /results -->

## Evidence

64 exact native trials; all 16 winning raw traces independently verified (runtime 0aee1682bb), with 11 goals and 3 qualifying action kinds on each. 2,473,252 measured native solver ticks, zero observed exact R820/Hand joint-rate, configured actuator-effort and fixture-limit exceedances. Official strict all three causal checks and 15 native tests pass.

- [Full actual native recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/iiwa-recordings.tar.gz)
- [Native winning 720p video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/iiwa-win.mp4)
- [Full per-trial native receipts, independent raw-event witnesses, exact R820 manufacturer verification, strict output and decoded media proof](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/iiwa-native-receipts.tar.gz)
- [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/iiwa-SHA256SUMS)


## Work record

AI-assisted implementation and reproducible physical QA. See [development notes](NOTES.md). No hardware trial, source-game complete order equivalence or maintainer acceptance is claimed.
