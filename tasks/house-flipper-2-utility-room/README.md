# House Flipper 2: clean and repaint a utility room

An original utility-room work order: collect three empty discarded packages, remove three wall stains, and apply the requested paint finish (sage or ochre) to four marked wall sections. The same work performed with the other finish is rejected. This evaluates contact-based multi-step handling and task-specific finish selection, not a graphical menu imitation.

## Task

- Task ID: `house-flipper-2-utility-room`.
- Proposal: [#67](https://github.com/primorLee/Game2Sim/issues/67).
- Contributor: Xiao Cui (@2018cx); AI-assisted implementation and testing, no unperformed human checks claimed.
- Ability: careful handling / work order reasoning. **10 scored subgoals, five action kinds:** grasp, lift/transport, place, scrub, paint; physical submit.
- Source and all authored values: [RULES.md](RULES.md). No claims of original-game star score, mission geometry or original gameplay replay.

## Environment

PyBullet 3.2.7 CPU DIRECT, Python 3.11. A fixed-base Franka Emika Panda (official franka_panda model distributed by PyBullet), seven revolute joints with motor-driven position control and integrated parallel-jaw fingers, 240 Hz dynamics/60 Hz contact detector. All units meters, seconds, newtons. A model sees a 512×320 real overview and wrist RGB JPEG plus Panda TCP and seven-arm-joint proprioception, visible work-order finish and progress/timer; no hidden labels or privileged pose list. The scripted reference uses simulator layout/poses as an oracle for repeatable controls, not a claim of pixel-only model performance.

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

[Win replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-20270101/house-panda-win.mp4) · [Loss replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-20270101/house-panda-loss.mp4) · [Native images and complete recordings](evidence/README.md). Winning and losing plans share the same motor actions; only finish choice changes. Shortcut passes near wall without contact or collecting rubbish; current work-order checks reject it. Rule-off relaxes only target color, leaving full contact work.

## Work record

See [NOTES.md](NOTES.md) for two actual failures and remedies, visual upgrades and limitations. AI assisted code, tests, geometry, evidence; human hours not recorded; no source-game replay or trained policy claimed.


## Fixed new robot-revision evidence

[Winning replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-20270101/house-panda-win.mp4) · [Losing replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-20270101/house-panda-loss.mp4) · [17 complete recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-20270101/house-panda-recordings.zip) · [Exact source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-20270101/house-panda-source.bundle) · [Original media manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-20270101/house-panda-media-SHA256SUMS.txt) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-20270101/game2sim-house-panda-20270101-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-house-panda-20270101). All media are tied to the exact evaluated runtime `6169a587db38da3ed50cb875137277cd1c67ea3f`. No account is required.
