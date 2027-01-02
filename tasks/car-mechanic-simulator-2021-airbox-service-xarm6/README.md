# Car Mechanic Simulator 2021: Airbox service with two spare-condition choices

The robot must physically open the service bonnet, pull both retainers, remove the enclosing cover and worn filter, choose a suitable spare, restore the cover and retainers, physically press the support-release pin to let the bonnet close, and physically submit the job. Two otherwise identical service plans differ only in the choice of a 92% or 48% spare for an 80% work-order threshold. This tests the dependency sequence and procurement-condition decision, not a real vehicle maintenance procedure.

## Task

- Task ID: `car-mechanic-simulator-2021-airbox-service-xarm6`.
- Ability: **Understanding mechanisms**. The long-horizon plan visits 11 distinct scored subgoals. Three independently witnessed non-grasp/place kinds are opening the native hinged bonnet, pulling native prismatic snap retainers, and pressing the detached sprung TEST control.
- Authors: Xiao Cui (@2018cx), contribution direction. AI-assisted implementation and QA disclosed in the work record; no human review or official acceptance claimed.
- [Numerical source rules and adaptations](RULES.md) and [provenance](ASSETS.md).
- Native grasp and placement are not counted. Intended distinct qualifying actions are opening a physical revolute bonnet, pulling retained native sliders through a finite guide against passive detent, and pressing a separate sprung TEST control. Reclosing and reseating are not counted as additional kinds.

## Environment

PyBullet 3.2.7 DIRECT (CPU-only); Python 3.11, numpy and Pillow pinned. The same authored rigid engine-bay workshop and four-part fixture used by the Franka Panda variant is operated by the fixed-base **UFACTORY xArm6** with six native articulated axes, using the real named arm URDF and meshes supplied with the pinned PyBullet package. A physical 30 mm inertial metal flange attaches the real Franka Hand; two native force-limited prismatic fingers grip by friction. The installed model's original geometry, joints, and collision meshes remain active. Native joint motor commands and solver measurements are audited per axis. Arm solver velocity ceiling 2.40 rad/s, finger contact interlock 49 mm/s, commanded finger speed 47 mm/s, capped effort 16 N per finger. The spring and latch detection, numerical thresholds, objects, seeded positions, scoring, and failure conditions are identical to the fixed Panda task. Only model-specific placement, kinematic controller and safe approach parameters differ. The pinned xArm model has nonphysical inertia triangles for link2 and link3; a minimal deterministic physical principal-moment projection corrects these two tensors, with native mass, COM, collision geometry and kinematics unchanged. No actual hardware or factory-dynamics calibration is implied; a numerical receipt is in the source evidence.

Random seeds 81–96 shift fixture, spare, parking, scrap and TEST coordinates and swap the two labeled spare conditions. The reference policy sees position to test feasibility. The simulator clock pauses while the external caller thinks between tools; actions consume simulated time. The policy-facing interface exposes only two camera pictures, measured end-effector XYZ and all 8 real movable-joint positions, the in-game-like spare condition inspection panel, locked states, clock, progress and order outcome. It does not return exact part positions, object IDs or hidden seed.

From the task folder launch `python -m env.trial --serve --seed 81`; JSONL request tools:
- `{"tool":"observe"}`: returns current public display, including two Base64 JPEGs.
- `{"tool":"move","x_m":0.1,"y_m":-0.2,"z_m":0.29}`: motor-controlled target, limits ±0.65, ±0.58, z 0.035–0.48 m (command bounds, not a guarantee of IK reachability). The reference controller interpolates Cartesian waypoints with orientation held downward, solves xArm6 IK, and drives bounded joint position motors; all motion and contact occurs during simulation stepping.
- `{"tool":"grasp"}` or `{"tool":"release"}`: force-limited jaws.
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

The source-identical runtime is `3a2a1318cf`. The benchmark uses the same seed and initial state for the correct service, its lower-condition spare control, the identical lower-condition plan with only the 80% acceptance rule disabled, and the immediate TEST shortcut.

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `qualifying_spare` | 16/16 | 0 | 217.37 | 1 | 100 |
| Losing plan | `under_condition_spare` | 0/16 | 0 | 226.54 | 0 | 90.91 |
| Losing plan, tested rule off | `under_condition_spare` | 16/16 | 0 | 218.78 | 1 | 100 |
| Shortcut | `submit_untouched` | 0/16 | 0 | 13.88 | 0 | 0 |
<!-- /results -->

## Evidence

The controller closes each detent with bilateral fingertip contact. After stationary jaw opening, it retreats at the original commanded height. If a straight withdrawal unseats a clip and native fingertip load and a measured tracking shortfall persist on the next approach, the arm uses an outside clearance path derived from the clip position and live end-effector state. Validation measures joint velocities, motor efforts and mechanism limits during actual solver steps. The passive detent, collision geometry, rule, score and contact thresholds are unchanged between model variants.


- [Native xArm6 win, seed 84](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/xarm6-win.mp4) (1280×720, rendered by PyBullet TinyRenderer from the actual closed-loop native trajectory; HUD shows live game-derived score).
- [All 16 winning raw native trajectories and two losing controls](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/xarm6-recordings.tar.gz), and [independent action/limit receipts](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/xarm6-native-receipts.tar.gz). The 64 exact trials cover all four plans across seeds 81–96; the public source event traces include every trial.
- [Native shop view](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/xarm6-shop.jpg), [bonnet opened](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/xarm6-hood-open.jpg), [retainer pulled](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/xarm6-retainer-pull.jpg), [workpiece grasp](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/xarm6-held-lid.jpg), and [native wrist API view](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/xarm6-native-wrist.jpg).
- [Media/recording checksums](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/xarm6-SHA256SUMS), [still checksums](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-three-robot-long-horizon-r820-20270102/xarm6-STILLS-SHA256SUMS), [exact GitHub native CI](https://github.com/2018cx/Game2Sim/actions/runs/53258240010). The video source's decompressed raw bytes match the independently received official CI raw trace. The measured native matrix covers 2,600,317 solver ticks.

## Work record

AI-assisted implementation and reproducible physical QA. See [development notes](NOTES.md). No hardware trial, source-game complete order equivalence or maintainer acceptance is claimed.
