> **Isolated expanded-action candidate: not simulated, not submitted.** This experimental version materially changes the physical bonnet and retainers. The old published Basic task results below are historical only and do not validate this version. Fresh physical model tests and three-model exact evidence are required.

# Car Mechanic Simulator 2021: Airbox service with two spare-condition choices

The robot must physically open the service bonnet, pull both retainers, remove the enclosing cover and worn filter, choose a suitable spare, restore the cover and retainers, physically press the support-release pin to let the bonnet close, and physically submit the job. Two otherwise identical service plans differ only in the choice of a 92% or 48% spare for an 80% work-order threshold. This tests the dependency sequence and procurement-condition decision, not a real vehicle maintenance procedure.

## Task

- Task ID: `car-mechanic-simulator-2021-airbox-service`.
- Ability: **Understanding mechanisms** (candidate only); 11 intended scored sub-goals and three physically distinct non-grasp actions (opening the native hinged bonnet, pulling native prismatic snap retainers, pressing the TEST control). Whether those actions are successful in every winning trace remains to be tested.
- Authors: Xiao Cui (@2018cx), contribution direction. AI-assisted implementation and QA disclosed in the work record; no human review or official acceptance claimed.
- [Numerical source rules and adaptations](RULES.md) and [provenance](ASSETS.md).
- Native grasp and placement are not counted. Intended distinct qualifying actions are opening a physical revolute bonnet, pulling retained native sliders through a finite guide against passive detent, and pressing a separate sprung TEST control. Reclosing and reseating are not counted as additional kinds.

## Environment

PyBullet 3.2.7 DIRECT (CPU-only); Python 3.11, numpy and Pillow pinned. An original stationary industrial fixture on an original partial-vehicle engine-bay fixture in a textured enclosed workshop (raised hood, wheel/fender assembly, intake duct and cabinets) is manipulated by the fixed-base **Franka Emika Panda**, using the unmodified named URDF/mesh assets bundled with PyBullet 3.2.7, seven revolute arm joints and two independently force-limited Panda Hand fingers. Native arm self-contact is active; only the fixed flange/hand overlap is filtered. The grip command is restricted to 47 mm/s and 16 N per finger with a 1 s travel period and native finger-slider synchronization. A conservative native speed interlock near fixed physical buttons and during stationary jaw actions bounds simulated contact transients to 49 mm/s; arm motions outside the interlock use a 2.10 rad/s native ceiling. Every actual solver tick is audited. The housing encloses the filter, the lid rests on real rigid supports, and its mechanical latch constraint prevents forced lifting until both retainers release. Grasp is friction-only and unsupported components fall under gravity. Contact detection uses 60 Hz for four samples. The TEST spring cannot fire again until the finger clears the control and the control returns, preventing multiple presses from contact bounce during one sustained press. Reassembly activates the retainer constraint only if the lid is physically in position.

Random seeds 81–96 shift fixture, spare, parking, scrap and TEST coordinates and swap the two labeled spare conditions. The reference policy sees position to test feasibility. The simulator clock pauses while the external caller thinks between tools; actions consume simulated time. The policy-facing interface exposes only two camera pictures, measured end-effector XYZ and all nine real movable-joint positions, the in-game-like spare condition inspection panel, locked states, clock, progress and order outcome. It does not return exact part positions, object IDs or hidden seed.

From the task folder launch `python -m env.trial --serve --seed 81`; JSONL request tools:
- `{"tool":"observe"}`: returns current public display, including two Base64 JPEGs.
- `{"tool":"move","x_m":0.1,"y_m":-0.2,"z_m":0.29}`: motor-controlled target, limits ±0.65, ±0.58, z 0.035–0.48 m (command bounds, not a guarantee of IK reachability). The reference controller interpolates Cartesian waypoints with orientation held downward, solves Panda IK, and drives bounded joint position motors; all motion and contact occurs during simulation stepping.
- `{"tool":"grasp"}` or `{"tool":"release"}`: force-limited jaws.
- `{"tool":"wait","seconds":0.4}` or `{"tool":"quit"}`.
- The bonnet rotates on a physical hinge. Grasp its actual handle and follow the hinge arc. With the bonnet open, the two retainers at nominal x offsets ±0.157 m from the airbox must be physically pulled along their guides, not pushed as buttons. Re-seat them after cover replacement. Physically press the separate TEST control only after closing the bonnet. The fixed robot and seeded placement coordinates differ only by the stated model mounting pose; see env/layout.py. The lid handle sits about 34 mm above the cover body center.

## Run it

```bash
python -m pip install -r tasks/car-mechanic-simulator-2021-airbox-service/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/car-mechanic-simulator-2021-airbox-service --replay --seeds 81
python skills/game2sim/scripts/check_task.py tasks/car-mechanic-simulator-2021-airbox-service
```

The supported function interface is `env.trial:run(plan, seed, rules_off)`; other policies can add a callable to policies/plans.py.

## Results

No physical results for this candidate yet. Previous version results/links are not evidence for this candidate.

## Evidence

Fresh exact-source recordings, simulator media, check and audit receipts required.

## Work record

AI-assisted implementation and reproducible physical QA. See [development notes](NOTES.md). No hardware trial, source-game complete order equivalence or maintainer acceptance is claimed.
