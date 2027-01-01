# Supermarket Simulator: Rush Shelf Recovery

Move six cartons from receiving to their labeled shelves, then physically scan the red and purple checkout items. Filling every shelf first seems orderly, but the red customer will leave unless the robot interrupts the bulk work. Receipt revenue and episode completion are reported separately.

## Task

- Task ID: `supermarket-simulator-rush-shelf-recovery`
- Proposal: [local proposal brief](PROPOSAL.md); no public claim assumed.
- Ability: time pressure. The compared strategies differ only in the point at which they leave restocking to serve the red ticket.
- Winning trial: six separately scored shelf contacts and two scanned tickets. Three independently necessary manipulation/locomotion categories are base driving, grasping a carton, and supported placing/releasing; active checkout scanning is also present. Lowering, closing the jaws and lifting are grouped as one grasp, not three action categories.
- Sources and adaptation: [RULES.md](RULES.md). Assets: [ASSETS.md](ASSETS.md).

## Environment

- MuJoCo 3.3.7 (CPU), 125 Hz physics. Robot: **Hello Robot Stretch 3**, sourced directly from the manufacturer-provided Apache-2.0 model in MuJoCo Menagerie, pinned to 75baad4273c9baa79bbafd158a96098831a96b3a. The actual meshes, articulated lift, four coupled telescopic arm joints, three wrist joints, compliant rubber tips, native gripper mechanism and camera mounts are used. No Cartesian gantry, welded object or teleporting grasp. Force-limited actuator commands drive the actual joint chain.
- The real robot has differential-drive wheels. The simulated base uses the permitted force-limited planar translation/yaw abstraction; its native wheels, collision geometry and mass remain, but wheel torque, traction and tipping are not simulated. Base command maximum 0.60 m/s, yaw 0.9 rad/s; lift and extension 0.20 m/s. The arm uses the physical 0.52 m travel, and the lift, extension, wrist and gripper targets are effort-limited. Contacts from both actual rubber tip geoms determine a hold.
- All interactive tables, shelf support, cartons and scanner have collision geometry. Upper shelf planks, lips and backboard are physical; separate display stock and signage are noninteractive. No human or moving shopper is animated. The reference scripts use actual carton centroids for approach, the external model interface does not. Test seeds 0–15; no learning or training.
- Actual on-robot RGB cameras: D435i head, navigation and D405 wrist. The tool API emits native camera images, public ticket/manifest panels and proprioception only. The episode clock advances while commands run and pauses while the caller thinks.

## Run it

From the repository root:
```bash
T=tasks/supermarket-simulator-rush-shelf-recovery
python -m pip install -r "$T/env/requirements.txt"
(cd "$T" && python -m env.fetch_stretch)
python skills/game2sim/scripts/run_trials.py "$T" --try nothing --seeds 0
python skills/game2sim/scripts/run_trials.py "$T" --replay --seeds 0-2
python skills/game2sim/scripts/check_task.py "$T" --strict
```

The official table can be reproduced with `run_trials.py "$T" --replay --endings`. To regenerate full states at about 20.8 Hz, from the task directory:
```bash
python -m env.trial --seed 0 --plan urgent_first --record recordings/win-00.jsonl.gz
python -m env.trial --seed 0 --plan bulk_first --record recordings/lose-00.jsonl.gz
MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python -m env.render --seed 0 --plan urgent_first --record recordings/win-00.jsonl.gz --out videos/win.mp4

```
On Ubuntu, `ffmpeg`, Mesa EGL and a software GL driver are needed just for videos and the image tool interface, not for the headless test/replay. To preserve full states while running the official four-condition matrix, set `MARKET_FULL_RECORDINGS=/absolute/path/to/recordings` before running `run_trials.py`. This records all win seeds and the seed-0 losing trial. From the task directory, run `python capture_stills.py --record /path/to/recordings/win-00.jsonl.gz --out /path/to/media` and `python render_review.py --recordings /path/to/recordings --out /path/to/media` with the same EGL settings.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `urgent_first` | 16/16 | 0 | 262.82 | 9.48 |  |
| Losing plan | `bulk_first` | 0/16 | 16 | 85 | 0 |  |
| Losing plan, tested rule off | `bulk_first` | 16/16 | 0 | 275 | 9.48 |  |
| Shortcut | `direct_scan` | 0/16 | 16 | 85 | 0 |  |
<!-- /results -->

The original published media uses the superseded prototype; it is not evidence for this revision. The following are direct simulator captures for the Stretch 3 revision: [whole scene](evidence/market-whole-scene.png), [handled carton](evidence/market-handled-object.png), [robot transporting carton](evidence/market-robot-working.png), [native D405 model-camera RGB](evidence/market-native-model-camera.png). The supplemental [native D435i head camera](evidence/market-native-head-camera.png) preserves the original optical-frame orientation. Fresh review material is rendered from actual official trial states.

- Videos: [successful urgent-first](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-win.mp4), [bulk-first deadline failure](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-loss.mp4). Representative genuine native states at explicit accelerated playback, with wrist-camera inset and the seed/plan/clock/score on screen.
- [Full native 20.8 Hz recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-recordings.zip), [source Git bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-source.bundle), [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-media-SHA256SUMS.txt). Runtime source commit: `796885e4c123347c16a6f6c4c272ca1c2cbf4a4c`, code digest `35ed388926`. The bundle requires the previously published PR commit `11b10b68aedd5115cf752b09dc534e66460e212c`. Reproduce as in [REPRO.md](REPRO.md). No real hardware, learned policy, original-game outcome comparison or human evaluation is claimed.

## Work record

- Contributor: Xiao Cui (@2018cx), task scope selection, project direction and review-driven requirements. Implementation and local evidence validation were AI-assisted; no personal human replay is claimed.

- [Review checklist cross-check](REVIEW_AUDIT.md): actual scene, translating base, semantic action categories, camera tool and full trajectories.
- Development and evidence production used an AI coding assistant. Human verification or work hours are not represented here as already done. No core team assistance was used.
- See [NOTES.md](NOTES.md) for failed iterations and limits; prospective human reviewers should record their actual review separately.



## Fixed new robot-revision evidence

[Winning video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-win.mp4) · [Losing video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-loss.mp4) · [17 native full recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-recordings.zip) · [Runtime source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-source.bundle) · [Original evidence manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-media-SHA256SUMS.txt) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/game2sim-market-stretch3-20270101-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-market-stretch3-20270101). All media are tied to the exact evaluated runtime `796885e4c123347c16a6f6c4c272ca1c2cbf4a4c`. No account is required.
