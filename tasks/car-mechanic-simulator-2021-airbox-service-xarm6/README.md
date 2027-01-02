> **Isolated expanded-action candidate: not simulated, not submitted.** This experimental version materially changes the physical bonnet and retainers. The old published Basic task results below are historical only and do not validate this version. Fresh physical model tests and three-model exact evidence are required.

# Car Mechanic Simulator 2021: Airbox service with two spare-condition choices

The robot must physically open the service bonnet, pull both retainers, remove the enclosing cover and worn filter, choose a suitable spare, restore the cover and retainers, physically press the support-release pin to let the bonnet close, and physically submit the job. Two otherwise identical service plans differ only in the choice of a 92% or 48% spare for an 80% work-order threshold. This tests the dependency sequence and procurement-condition decision, not a real vehicle maintenance procedure.

## Task

- Task ID: `car-mechanic-simulator-2021-airbox-service-xarm6`.
- Ability: **Understanding mechanisms** (candidate only); 11 intended scored sub-goals and three physically distinct non-grasp actions (opening the native hinged bonnet, pulling native prismatic snap retainers, pressing the TEST control). Whether those actions are successful in every winning trace remains to be tested.
- Authors: Xiao Cui (@2018cx), contribution direction. AI-assisted implementation and QA disclosed in the work record; no human review or official acceptance claimed.
- [Numerical source rules and adaptations](RULES.md) and [provenance](ASSETS.md).
- Native grasp and placement are not counted. Intended distinct qualifying actions are opening a physical revolute bonnet, pulling retained native sliders through a finite guide against passive detent, and pressing a separate sprung TEST control. Reclosing and reseating are not counted as additional kinds.

## Environment

PyBullet 3.2.7 DIRECT (CPU-only); Python 3.11, numpy and Pillow pinned. The same authored rigid engine-bay workshop and four-part fixture used by the Franka Panda variant is operated by the fixed-base **UFACTORY xArm6** with six native articulated axes, using the real named arm URDF and meshes supplied with the pinned PyBullet package. A physical 30 mm inertial metal flange attaches the real LEAP Hand: 16 independently actuated native revolute joints, with genuine opposed thumb/digit friction contact required. See NATIVE-ROBOT.md. The installed model's original geometry, joints, and collision meshes remain active. Native joint motor commands and solver measurements are audited per axis. Arm solver velocity ceiling 2.40 rad/s, conservative contact-zone native cap 0.6 rad/s, commanded finger speed 1.1 rad/s, capped effort 0.42 Nm per articulated hand joint. The spring and latch detection, numerical thresholds, objects, seeded positions, scoring, and failure conditions are identical to the fixed Panda task. Only model-specific placement, kinematic controller and safe approach parameters differ. The pinned xArm model has nonphysical inertia triangles for link2 and link3; a minimal deterministic physical principal-moment projection corrects these two tensors, with native mass, COM, collision geometry and kinematics unchanged. No actual hardware or factory-dynamics calibration is implied; a numerical receipt is in the source evidence.

Random seeds 81–96 shift fixture, spare, parking, scrap and TEST coordinates and swap the two labeled spare conditions. The reference policy sees position to test feasibility. The simulator clock pauses while the external caller thinks between tools; actions consume simulated time. The policy-facing interface exposes only two camera pictures, measured end-effector XYZ and all 8 real movable-joint positions, the in-game-like spare condition inspection panel, locked states, clock, progress and order outcome. It does not return exact part positions, object IDs or hidden seed.

From the task folder launch `python -m env.trial --serve --seed 81`; JSONL request tools:
- `{"tool":"observe"}`: returns current public display, including two Base64 JPEGs.
- `{"tool":"move","x_m":0.1,"y_m":-0.2,"z_m":0.29}`: motor-controlled target, limits ±0.65, ±0.58, z 0.035–0.48 m (command bounds, not a guarantee of IK reachability). The reference controller interpolates Cartesian waypoints with orientation held downward, solves actual xArm6 IK, and drives bounded joint position motors; all motion and contact occurs during simulation stepping.
- `{"tool":"grasp"}` or `{"tool":"release"}`: force-limited articulated fingers.
- `{"tool":"wait","seconds":0.4}` or `{"tool":"quit"}`.
- The bonnet rotates on a physical hinge. Grasp its actual handle and follow the hinge arc. With the bonnet open, the two retainers at nominal x offsets ±0.157 m from the airbox must be physically pulled along their guides, not pushed as buttons. Re-seat them after cover replacement. Physically press the separate TEST control only after closing the bonnet. The fixed robot and seeded placement coordinates differ only by the stated model mounting pose; see env/layout.py. The lid handle sits about 34 mm above the cover body center.

## Run it

```bash
python -m pip install -r tasks/car-mechanic-simulator-2021-airbox-service-xarm6/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/car-mechanic-simulator-2021-airbox-service-xarm6 --replay --seeds 81
python skills/game2sim/scripts/check_task.py tasks/car-mechanic-simulator-2021-airbox-service-xarm6
```

The supported function interface is `env.trial:run(plan, seed, rules_off)`; other policies can add a callable to policies/plans.py.

## Results

No physical results for this candidate yet. Previous version results/links are not evidence for this candidate.

## Evidence

Fresh exact-source recordings, simulator media, check and audit receipts required.

## Work record

AI-assisted implementation and reproducible physical QA. See [development notes](NOTES.md). No hardware trial, source-game complete order equivalence or maintainer acceptance is claimed.
