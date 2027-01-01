# Supermarket Simulator: Rush Shelf Recovery

Move six cartons from receiving to their labeled shelves, then physically scan the red and purple checkout items. Filling every shelf first seems orderly, but the red customer will leave unless the robot interrupts the bulk work. Receipt revenue and episode completion are reported separately.

## Task

- Task ID: `supermarket-simulator-rush-shelf-recovery`
- Proposal: [local proposal brief](PROPOSAL.md); no public claim assumed.
- Ability: time pressure. The compared strategies differ only in the point at which they leave restocking to serve the red ticket.
- Winning trial: six separately scored shelf contacts and two scanned tickets. Three independently necessary manipulation/locomotion categories are base driving, grasping a carton, and supported placing/releasing; active checkout scanning is also present. Lowering, closing the jaws and lifting are grouped as one grasp, not three action categories.
- Sources and adaptation: [RULES.md](RULES.md). Assets: [ASSETS.md](ASSETS.md).

## Environment

- Headless MuJoCo 3.3.7 CPU; tested with Python 3.12. The 250 Hz physics loop models dynamic cartons, opposing actuated fingers and contact/friction. Device commands are target positions with rate limits: base up to 0.96 m/s along one axis, mast up to 0.64 m/s along one axis; timing includes settling. The MJCF uses hard per-axis actuator force limits (base 280 N, mast X/Y 60 N, lift 65 N, jaws 22 N each), and the regression test independently exercises the clipping at a stalled position command.
- One mobile base and a three-axis mast. The base is an ideal fixed-height holonomic stage: wheel shapes are visible, but wheel torque, steering, terrain, tilt and drivetrain are not modeled. The mast stages are prismatic rather than articulated; gripping is by two friction-held rigid pads, not a weld/teleport. Cartons do not deform or spill. Decorative shelves above the task shelf are visual, non-interactive display stock. No animating shoppers; the clock is an explicit rule rather than a simulated human.
- Evaluation train/test separation: no learning or training; deadline calibration seeds 9001–9003 and official table seeds 0–15. Each seed sets receiving order, offsets and start base. Colors and printed stripe counts form an intentionally readable visual code.
- Agent surface: head-facing N/S/E/W/DOWN and wrist views. Each step returns camera RGB, public checkout status, ordered receiving manifest and local actuator estimates. It never returns exact object poses, contacts, detector state, reset seed, or the solution trajectory. See [TOOLS.md](TOOLS.md) for schema and units.

## Run it

From the repository root:
```bash
T=tasks/supermarket-simulator-rush-shelf-recovery
python -m pip install -r "$T/env/requirements.txt"
python skills/game2sim/scripts/run_trials.py "$T" --try nothing --seeds 0
python skills/game2sim/scripts/run_trials.py "$T" --replay --seeds 0-2
python skills/game2sim/scripts/check_task.py "$T" --strict
```

The official table can be reproduced with `run_trials.py "$T" --replay --endings`. To regenerate full states at about 20.8 Hz, from the task directory:
```bash
python -m env.trial --seed 0 --plan urgent_first --record recordings/win-00.jsonl.gz
python -m env.trial --seed 0 --plan bulk_first --record recordings/lose-00.jsonl.gz
MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python -m env.render --seed 0 --plan urgent_first --record recordings/win-00.jsonl.gz --out videos/win.mp4
MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python add_overview.py --seed 0 --input videos/win.mp4 --record recordings/win-00.jsonl.gz --output videos/win-full.mp4
```
On Ubuntu, `ffmpeg`, Mesa EGL and a software GL driver are needed just for videos and the image tool interface, not for the headless test/replay.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `urgent_first` | 16/16 | 0 | 97.89 | 9.48 |  |
| Losing plan | `bulk_first` | 0/16 | 16 | 34 | 0 |  |
| Losing plan, tested rule off | `bulk_first` | 16/16 | 0 | 102.51 | 9.48 |  |
| Shortcut | `direct_scan` | 0/16 | 16 | 34 | 0 |  |
<!-- /results -->

- Videos: [full successful trial](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-win.mp4), [bulk-first deadline failure](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-loss.mp4), rendered from seed 0 full simulation states. The overlay labels playback rate, receipt revenue, completion indicators and action; the bottom inset is the live robot wrist view and the upper synchronized inset shows the full traveling base from a review-only camera.
- Evidence archive: [full simulator states for all 16 declared seeds, plus the seed-0 losing clip source](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-recordings.zip) and [SHA-256 manifest](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-media-SHA256SUMS.txt). Camera examples: [shelf placement](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-shelf.png) and [checkout](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-checkout.png).
- No outcome comparison was performed using the proprietary original game, no real robot was used, and no learned/model policy was evaluated. Our comparison is an internal simulation experiment.
- Companion checks and deadline calibration: [results/controls.json](results/controls.json). The clock and shelf-origin toggles are distinct.

## Work record

- Contributor: Xiao Cui (@2018cx), task scope selection, project direction and review-driven requirements. Implementation and local evidence validation were AI-assisted; no personal human replay is claimed.

- [Review checklist cross-check](REVIEW_AUDIT.md): actual scene, translating base, semantic action categories, camera tool and full trajectories.
- Development and evidence production used an AI coding assistant. Human verification or work hours are not represented here as already done. No core team assistance was used.
- See [NOTES.md](NOTES.md) for failed iterations and limits; prospective human reviewers should record their actual review separately.

The exact tested local source commit a3fdb5af20c708e6a3ca6a229e2c396ca309a74f is archived in the [source Git bundle](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-source.bundle); the replay code digest is 6a9d6f167d. The bundle uses the named upstream prerequisite.
