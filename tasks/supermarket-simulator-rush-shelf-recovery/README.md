# Supermarket Simulator: Rush Shelf Recovery

Move six cartons from receiving to their labeled shelves, then physically scan the red and purple checkout items. Filling every shelf first seems orderly, but the red customer will leave unless the robot interrupts the bulk work. Receipt revenue and episode completion are reported separately.

## Task

- Task ID: `supermarket-simulator-rush-shelf-recovery`
- Proposal: [local proposal brief](PROPOSAL.md); no public claim assumed.
- Ability: time pressure. The compared strategies differ only in the point at which they leave restocking to serve the red ticket.
- Winning trial: six separately scored shelf contacts and two scanned tickets. Physical primitives include locomotion, reaching/lifting, friction gripping, supported placement/release, and scanner dwell with a held carton.
- Sources and adaptation: [RULES.md](RULES.md). Assets: [ASSETS.md](ASSETS.md).

## Environment

- Headless MuJoCo 3.3.7 CPU; tested with Python 3.12. The 250 Hz physics loop models dynamic cartons, opposing actuated fingers and contact/friction. Device commands are target positions with rate limits: base up to 0.96 m/s along one axis, mast up to 0.64 m/s along one axis; timing includes settling.
- One mobile base and a three-axis mast. The base is an ideal fixed-height holonomic stage: wheel shapes are visible, but wheel torque, steering, terrain, tilt and drivetrain are not modeled. The mast stages are prismatic rather than articulated; gripping is by two friction-held rigid pads, not a weld/teleport. Cartons do not deform or spill. No animating shoppers; the clock is an explicit rule rather than a simulated human.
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
```
On Ubuntu, `ffmpeg`, Mesa EGL and a software GL driver are needed just for videos and the image tool interface, not for the headless test/replay.

## Results

<!-- results -->
<!-- /results -->

- Videos: [full successful trial](videos/win.mp4), [bulk-first deadline failure](videos/loss.mp4), rendered from seed 0 full simulation states. The overlay labels playback rate, receipt revenue, completion indicators and action; the inset is a robot wrist camera.
- No outcome comparison was performed using the proprietary original game, no real robot was used, and no learned/model policy was evaluated. Our comparison is an internal simulation experiment.
- Companion checks and deadline calibration: [results/controls.json](results/controls.json). The clock and shelf-origin toggles are distinct.

## Work record

- Development and evidence production used an AI coding assistant. Human verification or work hours are not represented here as already done. No core team assistance was used.
- See [NOTES.md](NOTES.md) for failed iterations and limits; prospective human reviewers should record their actual review separately.
