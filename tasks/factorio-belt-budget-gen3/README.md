# Native Kinova Gen3 embodiment of the first-belt Factorio workcell
This task tests the exact same shared 76mm production workcell, recipe, rule controls, seeded layouts, physical hatch/drawer/selector and scoring as the Panda and xArm6 tasks. The 7-axis Kinova Gen3 model is translated from the pinned MIT MuJoCo Menagerie Stanford TidyBot arm source at 75baad4273c9baa79bbafd158a96098831a96b3a; every native link transform, mass, inertia orientation and collision/visual mesh is preserved. The source body-chain FK is independently checked against actual Bullet poses in 12 configurations. A real Franka Hand and fixed 30mm metal adapter attach at its original flange, preserving physical jaw contacts. The native arm motor and generated URDF both use OEM Vision V12 ROS effort caps (39 Nm on J1–4, 9 Nm on J5–7), with 1.10 rad/s commanded velocity, a 1.20 rad/s native speed cap and a 16 N mounted-hand jaw command. A native 0.049 mixed-unit articulation ceiling applies around actual hatch/drawer contact, beneath the Franka Hand per-finger 0.050 m/s travel specification. Synchronized low-jerk joint interpolation keeps the physical trajectory near its intended path. These are simulation envelopes, not hard fault thresholds or hardware certification.
The declared uniform 1.85 physical/source clock factor scales all source game durations/fuel/deadline; source seconds equal physical seconds /1.85, quantities, rules, scoring, shared scene and actual motor/solver physics are unchanged. This revision additionally stabilizes actual physical drawer travel after jaw release and selector motion with native measured re-pull; earlier 236.7s winning pilot refers only to the preceding runtime. This branch executes independent official 64 fresh rows and all16 native raw wins; no acceptance claimed prior to completed verification.

Current exact stable source independent physical seed41: 238.1333s live, 158.7555 normalized source seconds, four belts delivered, score100, no timeout; final actual drawer travel119.99mm. Historical native inspection of worst clearance seed123 post-selector confirms115.71mm with actual bilateral pull, physical hatch and selector; no threshold changes. Exact results are imported only from the new source and fresh official runner.

## Task
One complete catalog-scoped finite ore-to-first-belt production work order; supply fuel and ore, retrieve actual iron plates, craft gears, reserve direct plates for the belt recipes and deliver four belts. A losing strategy spends all plates on gears. Raw ore shipment is the shortcut control and scores zero.

## Environment
Exact PyBullet3.2.7 CPU DIRECT physical native Kinova Gen3 seven-axis model with physical 30mm adapter and native Franka Hand. The inherited source XML and native collision/visual meshes are hash-pinned MIT assets, and native FK is independently checked. Grounded workcell layout, friction-only physical jaws, no item welds/pose reset during trial. Actual limits, native overview/wrist observation and move/grasp/release/wait controls in env/. The physical gameplay clock is 1.85× source time (all durations, coal energy accounting and deadline scaled uniformly; source quantities and score unchanged). Original finite workcell abstraction and scope source evidence in RULES.md and ASSETS.md.

## Run it
From repo root with Python3.11: install tasks/factorio-belt-budget-gen3/env/requirements.txt, then python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-budget-gen3 --again --only win,lose,lose_rule_off,shortcut --seeds 41-56 --repeats 1. For actual replay of one trial use --replay --only win --seeds 41; no GPU/network once dependencies installed. The native raw recordings and source commit are the exact reported revision.

## Results
<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reserve_plates` | 16/16 | 0 | 237.57 | 4 | 100 |
| Losing plan | `all_gears` | 0/16 | 0 | 198.97 | 0 | 0 |
| Losing plan, tested rule off | `all_gears` | 16/16 | 0 | 235.78 | 4 | 100 |
| Shortcut | `raw_delivery` | 0/16 | 0 | 57.92 | 0 | 0 |
<!-- /results -->

## Work record
Xiao Cui directed the scoped task and evidence verification; OpenAI assistants assisted native Gen3 model adaptation, control improvements and physical comparison. The exact isolated reference task official 64 rows and16 native wins were produced by real simulator execution and independently validated. Earlier failed variants and CI runs are historical only; no original game executable or real hardware test is claimed.
