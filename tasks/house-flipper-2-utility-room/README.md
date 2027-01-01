# House Flipper 2: clean and repaint a utility room

An original utility-room work order: collect three empty discarded packages, remove three wall stains, and apply the requested paint finish (sage or ochre) to four marked wall sections. The same work performed with the other finish is rejected. This evaluates contact-based multi-step handling and task-specific finish selection, not a graphical menu imitation.

## Task

- Task ID: `house-flipper-2-utility-room`.
- Proposal: [#67](https://github.com/primorLee/Game2Sim/issues/67).
- Contributor: Xiao Cui (@2018cx); AI-assisted implementation and testing, no unperformed human checks claimed.
- Ability: careful handling / work order reasoning. **10 scored subgoals, five action kinds:** grasp, lift/transport, place, scrub, paint; physical submit.
- Source and all authored values: [RULES.md](RULES.md). No claims of original-game star score, mission geometry or original gameplay replay.

## Environment

PyBullet 3.2.7 CPU DIRECT, Python 3.11. A fixed-base Franka Emika Panda (official franka_panda model distributed by PyBullet), seven revolute joints with motor-driven position control and integrated parallel-jaw fingers, 240 Hz dynamics/60 Hz contact detector. All units meters, seconds, newtons. A model sees a 512×320 native simulated overview and wrist-relative RGB JPEG plus Panda TCP and seven-arm-joint proprioception, visible work-order finish and progress/timer; no hidden labels or privileged pose list. The scripted reference uses simulator layout/poses as an oracle for repeatable controls, not a claim of pixel-only model performance.

Tools: send JSON lines to `python -m env.trial --serve --seed 101` in the task folder. `{"tool":"move","x_m":0.1,"y_m":0.2,"z_m":0.3}`, `{"tool":"grasp"}`, `{"tool":"release"}`, `{"tool":"wait","seconds":0.5}`, `{"tool":"observe"}` and `{"tool":"quit"}`. Moves interpolate bounded Cartesian targets and solve inverse kinematics repeatedly; the seven actual Panda joints and two finger joints are motor-controlled without state resets after construction; the simulator determines actual joints, grasp, contact, and progress. A new policy function may be added in `policies/plans.py`; `run_trials.py ... --try <function>` leaves the evidence table unchanged.

Seeds 101–116 are the fixed reported set; position jitter and requested finish vary; 0–99 are separate layout/held-out controls. Original work order has 3 trash + 3 stains + 4 paint surfaces; added 220-second authored watchdog. Source completion binary and benchmark progress both reported separately. No game economy, paint fluid, cloth chemistry, continuous wall coverage or customer NPC simulated. All visual assets are original.

## Run it

From the repository root:
```bash
python -m pip install -r tasks/house-flipper-2-utility-room/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/house-flipper-2-utility-room --try nothing --seeds 101
python skills/game2sim/scripts/run_trials.py tasks/house-flipper-2-utility-room --replay --seeds 101
python skills/game2sim/scripts/check_task.py tasks/house-flipper-2-utility-room
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 119.96 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 119.92 | 0 | 60 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 119.92 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 48.34 | 0 | 0 |
<!-- /results -->

The table uses simulated time. Physics advances during actions and pauses while the JSONL policy is thinking or waiting to send a command, not while a submitted `wait` action is executing.

[Native images and replay reproduction](evidence/README.md). Winning and losing plans use the same motor skills and work order; the only task decision that changes is which finishing pad to pick. Shortcut passes near wall without contact or collecting rubbish; current work-order checks reject it. Rule-off relaxes only target color, leaving full contact work.

## Work record

See [NOTES.md](NOTES.md) for two actual failures and remedies, visual upgrades and limitations. AI assisted code, tests, geometry, evidence; human hours not recorded; no source-game replay or trained policy claimed.


## Rendering and contact fidelity

The robot works in an original, bounded maintenance bay within a larger utility room. The externally placed inspection lamp, room shell and trim are visual context, while the in-bay cabinets and shelves have collision geometry. The shared directional light approximates the visible fixture without claiming optical validation. The same original box meshes and colliders define all six dynamically manipulated items; the raised wipe and paint work coupons and the actual prismatic submit control have their own physical shapes. Grime disappears visually only after physical cloth contact clears its work-order item.

The articulated Panda uses arm/scene and tool/world contacts; Panda self-contact is not enabled in this visual revision, and the hand motor command still has a 160 mm/s cap per finger, above the [Franka Hand](https://download.franka.de/documents/220010_Product%20Manual%20Franka%20Hand_1.0_EN.pdf#page=12) specification. A dedicated physics revision is evaluated separately. The native replay excerpts and camera review commands are documented in [evidence/README.md](evidence/README.md). The [prior revision archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-house-panda-20270101) is preserved separately; its media are historical, not evidence of this revision's rendering.


## Fixed new robot-revision evidence

[Winning video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-realism-v2-20270101/house-panda-win.mp4) · [Losing video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-realism-v2-20270101/house-panda-loss.mp4) · [17 verified full recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-realism-v2-20270101/house-panda-recordings.zip) · [Exact source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-realism-v2-20270101/house-panda-source.bundle) · [Native camera audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-realism-v2-20270101/house-panda-camera-audit.json) · [Recording terminal audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-realism-v2-20270101/house-panda-recording-audit.json) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-realism-v2-20270101/game2sim-house-panda-realism-v2-20270101-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-house-panda-realism-v2-20270101). All media are tied to the exact evaluated runtime `5372ccb620ab75dfd6cc8b719037e8ba3f7f0108`. No account is required.
