# Supermarket Simulator: Rush Shelf Recovery

Move six cartons from receiving to their labeled shelves, then physically scan the red and purple checkout items. Filling every shelf first seems orderly, but the red customer will leave unless the robot interrupts the bulk work. Receipt revenue and episode completion are reported separately.

## Task

- Task ID: `supermarket-simulator-rush-shelf-recovery`
- Proposal: [issue #40](https://github.com/primorLee/Game2Sim/issues/40), [submission PR #42](https://github.com/primorLee/Game2Sim/pull/42); [local proposal brief](PROPOSAL.md).
- Ability: time pressure. The compared strategies differ only in the point at which they leave restocking to serve the red ticket.
- Winning trial: six separately scored shelf contacts and two scanned tickets. Three independently necessary manipulation/locomotion categories are base driving, grasping a carton, and supported placing/releasing; active checkout scanning is also present. Lowering, closing the jaws and lifting are grouped as one grasp, not three action categories.
- Sources and adaptation: [RULES.md](RULES.md). Assets: [ASSETS.md](ASSETS.md).

## Environment

- MuJoCo 3.3.7 (CPU), 125 Hz physics. Robot: **Hello Robot Stretch 3**, sourced directly from the manufacturer-provided Apache-2.0 model in MuJoCo Menagerie, pinned to 75baad4273c9baa79bbafd158a96098831a96b3a. The actual meshes, articulated lift, four coupled telescopic arm joints, three wrist joints, compliant rubber tips, native gripper mechanism and camera mounts are used. No Cartesian gantry, welded object or teleporting grasp. Force-limited actuator commands drive the actual joint chain.
- The real robot has differential-drive wheels. The simulated base uses the permitted force-limited planar translation/yaw abstraction; its native wheels, collision geometry and mass remain, but wheel torque, traction and tipping are not simulated. Base target maximum 0.255 m/s and yaw 0.65 rad/s with smooth acceleration and braking; lift target 0.135 m/s and extension 0.195 m/s. The arm uses the physical 0.52 m travel, and the lift, extension, wrist and gripper targets are effort-limited. Contacts from both actual rubber tip geoms determine a hold.
- All interactive tables, shelf support, cartons and scanner housings have collision geometry. Checkout is a non-contact optical reading zone: while a carton remains bilaterally gripped, the scan action holds it inside the reader window for a 48 ms monitored dwell. Upper shelf planks, lips and backboard are physical; separate display stock and signage are noninteractive. No human or moving shopper is animated. The reference scripts use actual carton centroids for approach, the external model interface does not. Test seeds 0–15; no learning or training.
- Simulated RGB views use the manufacturer model’s native D435i head, navigation and D405 wrist camera mounts. D435i pixels are rotated 90° counterclockwise for upright display (480×640); nav and wrist remain 640×480. The API returns those RGB images, public ticket/manifest panels and proprioception only. The episode clock advances while commands run and pauses while the caller thinks.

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
An independent policy can use the JSONL interface in [TOOLS.md](TOOLS.md). To use the official runner with a user-written local function, add a function to `policies/plans.py` and call `run_trials.py "$T" --try <name> --seeds 0`. The included reference uses simulator-only carton centroids for its approach, not available through the policy-facing JSONL interface. Urgent-first and bulk-first use the same pickup, drive, place and scan functions; they differ only in when they serve the red ticket.

On Ubuntu, `ffmpeg`, Mesa EGL and a software GL driver are needed just for videos and the image tool interface, not for the headless test/replay. To preserve full states while running the official four-condition matrix, set `MARKET_FULL_RECORDINGS=/absolute/path/to/recordings` before running `run_trials.py`. This records all win seeds and the seed-0 losing trial. From the task directory, run `python capture_stills.py --record /path/to/recordings/win-00.jsonl.gz --out /path/to/media` and `python render_review.py --recordings /path/to/recordings --out /path/to/media` with the same EGL settings.

## Results

The table below is measured on the calibrated 135 s revision; every result and current media sample refers to the exact frozen runtime `3ee8ed9c5e4a6a2861d876df42bf27f6c1783b3b` (code digest `91f5d734b8`).

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `urgent_first` | 16/16 | 0 | 458.04 | 9.48 |  |
| Losing plan | `bulk_first` | 0/16 | 16 | 135 | 0 |  |
| Losing plan, tested rule off | `bulk_first` | 16/16 | 0 | 490.25 | 9.48 |  |
| Shortcut | `direct_scan` | 0/16 | 16 | 135 | 0 |  |
<!-- /results -->

The following are direct simulator captures of the current Stretch 3 scene: [whole scene](evidence/market-whole-scene.png), [handled carton](evidence/market-handled-object.png), [robot transporting carton](evidence/market-robot-working.png), [D405 wrist](evidence/market-native-model-camera.png) and [D435i head](evidence/market-native-head-camera.png). The wrist panel in both review clips fits the exact API frame at 4:3, with unaltered FOV. Clips show real recorded states at documented accelerated playback; they are not human or real-robot recordings.

See [REPRO.md](REPRO.md) for native-state replay, full-state recordings, the paired videos, camera parity, and swept-clearance auditing. An older, superseded robot revision remains separately archived in the [published Stretch 3 release](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-market-stretch3-20270101); its media predates the present material, camera and décor corrections.

## Work record

- Contributor: Xiao Cui (@2018cx), task scope selection, project direction and review-driven requirements. Implementation and local evidence validation were AI-assisted; no personal human replay is claimed.

- [Review checklist cross-check](REVIEW_AUDIT.md): actual scene, translating base, semantic action categories, camera tool and full trajectories.
- Development and evidence production used an AI coding assistant. Human verification or work hours are not represented here as already done. No core team assistance was used.
- See [NOTES.md](NOTES.md) for failed iterations and limits; prospective human reviewers should record their actual review separately.


## Calibrated evidence

See the [measured native speed and control audit](evidence/market-v3-summary.json), [causal trace audit](evidence/market-causal-traces.json), [1× video timing audit](evidence/market-1x-windows.json), [24-frame HUD report](evidence/market-24-frame-hud-audit.json) and [native self-contact probe](evidence/market-native-self-contact.json). The associated two MP4 clips, exact renderer manifests and 17 native recordings are separately packaged with their SHA-256 file manifest.

## Previous Stretch 3 revision archive

[Winning clip](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-realism-v2-20270101/market-win.mp4) · [Losing clip](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-realism-v2-20270101/market-loss.mp4) · [17 complete recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-realism-v2-20270101/market-recordings.zip) · [Source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-realism-v2-20270101/market-source.bundle) · [Exact camera parity audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-realism-v2-20270101/market-camera-parity.json) · [Seed0 swept clearance](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-realism-v2-20270101/market-clearance-seed0.json) · [Guard-off causal witness](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-realism-v2-20270101/market-shortcut-guard-off.json) · [Actual paid scanner close-up](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-realism-v2-20270101/market-checkout-at-paid-scan.png) · [Physical checkout and box measurements](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-realism-v2-20270101/market-checkout-scale.json) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-realism-v2-20270101/game2sim-market-stretch3-realism-v2-20270101-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-market-stretch3-realism-v2-20270101). All media are tied to the exact evaluated runtime `02c7fc2f322342b0e96f4eef5d5fde832d55972a`. No account is required.


## Fixed new robot-revision evidence

[Win replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-win.mp4) · [Loss replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-loss.mp4) · [17 complete native recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-recordings.zip) · [Source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-source.bundle) · [Native camera parity](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-camera-parity.json) · [Native speeds across all recorded states](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-v3-motor-speeds.json) · [Native dense loaded sentinel](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-per-tick-loaded-sentinel.json) · [Actual decor clearance all states](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-clearance-all.json) · [Native self contact](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-native-self-contact.json) · [Actual checkout closeup](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-checkout-at-paid-scan.png) · [Loss event interval audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-loss-1x-window-audit.json) · [14 verified true 1× windows](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-1x-windows.json) · [Actual 24-frame HUD audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-24-frame-hud-audit.json) · [Every-tick fresh replays](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-every-tick-replay.jsonl) · [Every-tick heldouts](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-every-tick-heldout.jsonl) · [Guard-only causal witness](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-shortcut-guard-off.json) · [Causal trace audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-causal-traces.json) · [Summary](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/market-v3-summary.json) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/game2sim-market-stretch3-conformance-v3-20270101-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-market-stretch3-conformance-v3-20270101). All media are tied to the exact evaluated runtime `3ee8ed9c5e4a6a2861d876df42bf27f6c1783b3b`. No account is required.
