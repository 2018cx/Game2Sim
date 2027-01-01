# Car Mechanic Simulator 2021: Airbox service with two spare-condition choices

The robot must open both retainers, remove the enclosing cover and worn filter, choose a suitable spare, restore the cover and retainers, and physically submit the job. Two otherwise identical service plans differ only in the choice of a 92% or 48% spare for an 80% work-order threshold. This tests the dependency sequence and procurement-condition decision, not a real vehicle maintenance procedure.

## Task

- Task ID: `car-mechanic-simulator-2021-airbox-service`.
- Ability: understanding mechanisms and job-order condition.
- Authors: Xiao Cui (@2018cx), contribution direction. AI-assisted implementation and QA disclosed in the work record; no human review or official acceptance claimed.
- [Numerical source rules and adaptations](RULES.md) and [provenance](ASSETS.md).
- Three independent physical action categories: friction grasp, physical controlled placement, and spring-retainer/test control press. Movement between fixtures is additional, not three artificial stages counted within grasp.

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

Fresh v4 native robot evidence: [whole workshop](evidence/shop.png), [handled-object close-up](evidence/handled-object.png), [robot manipulating the housing](evidence/handling.png), [model-facing actual observation](evidence/model-facing.png) and [model overview](evidence/model-overview.png). The wrist inset in both videos uses the same native API JPEG rendering at the actual recorded simulated timestamp, with the optical aspect ratio maintained. The complete recorded timeline is shown with explicit 1×/3× presentation speeds and sparse native camera samples, including dense recorded-state samples at key physical contacts (full raw data remains 20 Hz). The [native camera manifest](evidence/model-camera-manifest.json) binds the original JPEGs and decoded still pixels; [pre-encode compositor audit](evidence/preencode-compositor-audit.json) matches actual recorded pregrasp/grasp pixels with two negative controls. [Native every-tick rate audit](evidence/native-rate-full64.json), [self-contact proof](evidence/self-contact-positive.json), [robot measurements](evidence/robot-measurements-seed81.json), [causal controls](evidence/causal-controls.json), [fresh heldout and replay audit](evidence/clean-replay-audit.json), [recorded path sweep](evidence/recorded-sweep-audit.json), [targeted grip faces](evidence/handle-contact-rays.json) and [independent 64-trial audit](evidence/physical-trial-audit.json) document the current runtime. Earlier gantry and Panda-v1/v2/v3 media remain historical, not evidence of this v4 revision.
 
Source-game gameplay comparison is not independently performed; part order and condition semantics are source-referenced. No actual car maintenance, deployed policy or pressure/airflow certification claimed.

## Work record

[Development notes](NOTES.md). GPT-6.2 Sol assisted original task implementation and reproducible evidence. No claimed hours of personal game play or physical repair work.

Exact evaluated Panda-v4 runtime commit: `bfd4236a38fa3d33b372be15c5d71c0b29eb6577`. The unmodified upstream Panda asset inventory is pinned in [PANDA_ASSETS.json](PANDA_ASSETS.json). The previous published gantry revision is preserved in its own Git and media history.

## Historical Panda-v1/v2 replay archive

These earlier downloads are preserved for reproducibility only. They are not the v4 evidence. The v4 archive is prepared separately; fixed public links will be added at publication.

- [Winning replay (720p)](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-20270101/airbox-panda-win-81.mp4) and [losing replay (720p)](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-20270101/airbox-panda-lose-81.mp4).
- [Full native recordings, all 16 seeds plus the losing exemplar](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-20270101/airbox-panda-recordings.tar.gz), [source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-20270101/airbox-panda-source.bundle), [independent evidence audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-20270101/airbox-panda-audit.json), and [SHA-256 checksums](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-20270101/car-panda-SHA256SUMS.txt).
- [Versioned public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-car-panda-20270101) is tagged at the earlier v1 runtime. No account is needed.


## Historical Panda-v2 archive (not v3 evidence)

[Winning video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-realism-v2-20270101/car-panda-realism-v2-win-81.mp4) · [Losing video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-realism-v2-20270101/car-panda-realism-v2-lose-81.mp4) · [17 complete native recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-realism-v2-20270101/car-panda-realism-v2-recordings.tar.gz) · [Full verified source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-realism-v2-20270101/car-panda-realism-v2-source.bundle) · [Exact pre-encode camera parity audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-realism-v2-20270101/car-panda-realism-v2-preencode-compositor-audit.json) · [H264 inset audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-realism-v2-20270101/car-panda-realism-v2-video-inset-audit.json) · [Sampled trajectory clearance](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-realism-v2-20270101/car-panda-realism-v2-recorded-sweep-audit.json) · [Visual/contact alignment](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-realism-v2-20270101/car-panda-realism-v2-contact-visual-audit-seed81.json) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-realism-v2-20270101/game2sim-car-panda-realism-v2-20270101-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-car-panda-realism-v2-20270101). All media are tied to the exact evaluated runtime `8a0c421e48c48e2c8bad729f22fc73377378e33e`. No account is required.


## Fixed new robot-revision evidence

[Winning replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-win-81.mp4) · [Losing replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-lose-81.mp4) · [17 actual raw recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-recordings.tar.gz) · [Frozen source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-source.bundle) · [All 64 native per-tick rate results](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-native-rate-full64.json) · [Official strict and unit tests](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-official-check.txt) · [12 clean replay/heldout outcomes](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-clean-replay-audit.json) · [Native actual self-contact](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-self-contact-positive.json) · [Camera anchor parity](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-live-camera-anchor-audit.json) · [Causal controls](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-causal-controls.json) · [160 layouts](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-layouts.txt) · [Win 24-frame QC](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-win-contact-sheet.png) · [Loss 24-frame QC](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-lose-contact-sheet.png) · [Native actual per-trial velocity receipts](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-per-trial-rates.zip) · [Native camera pane equality](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-preencode-compositor-audit.json) · [Geometry clearance](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-recorded-sweep-audit.json) · [Win timing map](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-win-timeline.json) · [Loss timing map](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/car-panda-rate-v4-lose-timeline.json) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-panda-rate-v4-20270101/game2sim-car-panda-rate-v4-20270101-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-car-panda-rate-v4-20270101). All media are tied to the exact evaluated runtime `bfd4236a38fa3d33b372be15c5d71c0b29eb6577`. No account is required.
