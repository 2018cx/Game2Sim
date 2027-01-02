# Car Mechanic Simulator 2021: Airbox service with two spare-condition choices

The robot must open both retainers, remove the enclosing cover and worn filter, choose a suitable spare, restore the cover and retainers, and physically submit the job. Two otherwise identical service plans differ only in the choice of a 92% or 48% spare for an 80% work-order threshold. This tests the dependency sequence and procurement-condition decision, not a real vehicle maintenance procedure.

## Task

- Task ID: `car-mechanic-simulator-2021-airbox-service-xarm6`.
- Ability: **Basic manipulation** (catalog scene: understanding mechanisms); nine scored sub-goals and one unambiguous non-grasp/placement action kind: physically pressing spring-retainer/control mechanisms. Half-point class; loss/rule-off additionally retained as stricter causal controls.
- Authors: Xiao Cui (@2018cx), contribution direction. AI-assisted implementation and QA disclosed in the work record; no human review or official acceptance claimed.
- [Numerical source rules and adaptations](RULES.md) and [provenance](ASSETS.md).
- Native finger grasp and placement are executed and recorded but are deliberately not counted as separate qualifying action kinds under the current length rule. The spring-retainer and TEST press count as the same action kind.

## Environment

PyBullet 3.2.7 DIRECT (CPU-only); Python 3.11, numpy and Pillow pinned. The same authored rigid engine-bay workshop and four-part fixture used by the Franka Panda variant is operated by the fixed-base **UFACTORY xArm6** with six native articulated axes, using the real named arm URDF and meshes supplied with the pinned PyBullet package. A physical 30 mm inertial metal flange attaches the real Franka Hand; two native force-limited prismatic fingers grip by friction. The installed model's original geometry, joints, and collision meshes remain active. Native joint motor commands and solver measurements are audited per axis. Arm solver velocity ceiling 2.40 rad/s, finger contact interlock 49 mm/s, commanded finger speed 47 mm/s, capped effort 16 N per finger. The spring and latch detection, numerical thresholds, objects, seeded positions, scoring, and failure conditions are identical to the fixed Panda task. Only model-specific placement, kinematic controller and safe approach parameters differ. The pinned xArm model has nonphysical inertia triangles for link2 and link3; a minimal deterministic physical principal-moment projection corrects these two tensors, with native mass, COM, collision geometry and kinematics unchanged. No actual hardware or factory-dynamics calibration is implied; a numerical receipt is in the source evidence.

Random seeds 81–96 shift fixture, spare, parking, scrap and TEST coordinates and swap the two labeled spare conditions. The reference policy sees position to test feasibility. The simulator clock pauses while the external caller thinks between tools; actions consume simulated time. The policy-facing interface exposes only two camera pictures, measured end-effector XYZ and all 8 real movable-joint positions, the in-game-like spare condition inspection panel, locked states, clock, progress and order outcome. It does not return exact part positions, object IDs or hidden seed.

From the task folder launch `python -m env.trial --serve --seed 81`; JSONL request tools:
- `{"tool":"observe"}`: returns current public display, including two Base64 JPEGs.
- `{"tool":"move","x_m":0.1,"y_m":-0.2,"z_m":0.29}`: motor-controlled target, limits ±0.65, ±0.58, z 0.035–0.48 m (command bounds, not a guarantee of IK reachability). The reference controller interpolates Cartesian waypoints with orientation held downward, solves Panda IK, and drives bounded joint position motors; all motion and contact occurs during simulation stepping.
- `{"tool":"grasp"}` or `{"tool":"release"}`: force-limited jaws.
- `{"tool":"wait","seconds":0.4}` or `{"tool":"quit"}`.
- The two yellow retainers are beside the airbox, nominal center (0,−0.25), x offset ±0.157 m. Physically close empty jaws, center the closed physical fingers above the observed button, press down to tool z about 0.081 m, and lift. The TEST control at nominal (0.43,−0.27) uses the same physical skill. Spare trays nominally (0.27,0.10) and (0.45,−0.09), lid parking (−0.45,−0.09), old-filter tray (−0.27,0.10). Positions vary by seed. The UFACTORY xArm6 is mounted at (0,0.175,0), so the trays sit within its reach. The upper resting grip for the lid is about 34 mm above its body center, on the collision-backed handle, to avoid contacting the parking pad.

## Run it

```bash
python -m pip install -r tasks/car-mechanic-simulator-2021-airbox-service-xarm6/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/car-mechanic-simulator-2021-airbox-service-xarm6 --replay --seeds 81
python skills/game2sim/scripts/check_task.py tasks/car-mechanic-simulator-2021-airbox-service-xarm6
```

The supported function interface is `env.trial:run(plan, seed, rules_off)`; other policies can add a callable to policies/plans.py.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `qualifying_spare` | 16/16 | 0 | 113.11 | 1 | 100 |
| Losing plan | `under_condition_spare` | 0/16 | 0 | 120.1 | 0 | 88.89 |
| Losing plan, tested rule off | `under_condition_spare` | 16/16 | 0 | 112.98 | 1 | 100 |
| Shortcut | `submit_untouched` | 0/16 | 0 | 13.19 | 0 | 0 |
<!-- /results -->

## Evidence

- [Whole original workshop](evidence/xarm6-shop.jpg), [airbox fixture](evidence/xarm6-airbox.jpg), [physical friction grasp](evidence/xarm6-held-lid.jpg) and [native policy wrist JPEG](evidence/xarm6-native-wrist.jpg).
- Video: [Winning replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-xarm6-win.mp4).
- [Full native 16-seed recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-xarm6-recordings.tar.gz), [per-tick audit receipts](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-xarm6-rate-receipts.tar.gz), [official checker](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-xarm6-official-check.txt), [source archive](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-xarm6-source.tar.gz) and [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-dual-robot-20270102/car-xarm6-SHA256SUMS.txt).
- [Scoped source-feature inventory](SCOPED-SOURCE-INVENTORY.md): the mechanical air-filter service is a composite influenced by the source game, not a complete original car order.

This robot shares the original procedural wall, cabinet, pegboard material changes and native light parameters with the other distinct arm models. No scene or rule geometry has changed.

## Work record

AI-assisted implementation and reproducible physical QA. See [development notes](NOTES.md). No hardware trial, source-game complete order equivalence or maintainer acceptance is claimed.
