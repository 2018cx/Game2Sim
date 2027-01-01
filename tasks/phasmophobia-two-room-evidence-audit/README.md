# Phasmophobia: Two-room evidence audit

Move a thermometer between two rooms, choose which to instrument, carry and place three real investigation devices, retreat to the hall and identify a ghost by the acquired journal readings. The candidate ghost and active room vary by seed. Playing the wrong room using the same control skills produces no complete evidence.

## Task

- Task ID: `phasmophobia-two-room-evidence-audit`
- Proposal: [finished brief](PROPOSAL.md).
- Ability: awareness of others, including placement and non-presence for the observed fictional evidence event.
- Decision: select measured colder vs warmer room. Winning trials include eight separate progress events: two survey readings, three supported placements, three acquired evidence readings. Semantic action kinds include drive, grasp, supported place/release; holding the probe to scan and submitting a journal selection are additional actions. Grasp micro-motions are not counted separately.
- See [RULES.md](RULES.md), [ASSETS.md](ASSETS.md), and [TOOLS.md](TOOLS.md).

## Environment

MuJoCo 3.3.7 CPU, **Stanford TidyBot with its native Kinova Gen3 seven-joint arm and Robotiq 2F-85 gripper**, MIT model from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot). The actual articulated dynamics, native mesh collisions and inertia, native gripper coupling and cameras are loaded. No decorative robot or custom gantry is active. The source model uses a planar omni-base abstraction; force caps are 700 N per translation axis and 170 N·m yaw, with target slew limits of 0.64 m/s per axis and 1.70 rad/s yaw. Original arm actuator effort bounds remain (105 N·m large joints, 52 N·m small joints) and the native gripper tendon force limit is retained. Arm target joint slew ≤1.2 rad/s; numerical site IK computes joint position targets, never object poses. The base does not model wheel traction or tilting. A raised narrow instrument holder on each actual collision table allows the native horizontal gripper to grasp and release without striking the tabletop. Furniture decoration, windows, lamps and interior doorway trims are simplified, not all props collide; the doorway trim is moved outward to clear the native model and held tools; only the instrument tables and relevant boundaries are modeled as fixtures. The three physical tools use simplified rigid protective casing geometry, including a printed journal-face representation. No object attachment/welding during gameplay.

Public model surface returns actual original TidyBot base or wrist camera RGB images, proprioception, public kit list and journal of acquired evidence; no true room/type, exact object positions or solver output. The deterministic reference uses nominal locations, physical horizontal approach/withdrawal and the measured journal (not ghost ground truth). Physics runs require no renderer. The scene can render on CPU using Mesa software EGL. Model-facing camera output requires EGL. Seeds 0–15 form the reported test set; seed 9001 was an isolated development pilot. The hidden room/type and physical arrangement are randomized. The game rule adaptation intentionally narrows the candidate set; no trained or frontier-model scores.

## Run it

```bash
T=tasks/phasmophobia-two-room-evidence-audit
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python -m zipfile -e "$T/tidybot-assets.zip" "$T/downloads/tidybot"  # offline native asset extraction
python "$T/env/fetch_robot.py"
python "$S/run_trials.py" "$T" --replay --seeds 0
python "$S/run_trials.py" "$T" --replay --endings
python "$S/check_task.py" "$T" --strict
```

Optional video capture/rerender from the task directory: `python -m env.trial --seed 0 --plan colder_room --record recordings/win-00.jsonl.gz`, then `MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python -m env.render --seed 0 --plan colder_room --record recordings/win-00.jsonl.gz --out videos/win.mp4`. Substitute `warmer_room` for the actual losing baseline. The linked 1280×720 clips use `render_fast_evidence.py` (10 fps; 11.52× normal, 2.88× near recorded event instants); raw records preserve every frame. `render_native_stills.py` renders additional native camera and review-angle screenshots from the same recorded state.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `colder_room` | 16/16 | 0 | 92.39 | 100 |  |
| Losing plan | `warmer_room` | 0/16 | 0 | 92.01 | 0 |  |
| Losing plan, tested rule off | `warmer_room` | 16/16 | 0 | 92.01 | 100 |  |
| Shortcut | `guess` | 0/16 | 0 | 0 | 0 |  |
<!-- /results -->

- Videos: [complete evidence-driven success](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-win.mp4) and [wrong-room reference](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-loss.mp4).
- [Complete recorded state archive](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-recordings.zip) for all 16 seeds and the seed-0 loss. [Room still](media/ghost-tidybot-whole-scene.png), [instrument deployment still](media/ghost-tidybot-handled-object.png), [Robot working](media/ghost-tidybot-robot-working.png), [Actual native model camera](media/ghost-tidybot-model-camera.png), [Actual native base camera](media/ghost-tidybot-model-base-camera.png), [native mesh package](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-assets.zip), [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-media-SHA256SUMS.txt) and [exact runtime Git bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-source.bundle), exact runtime commit `42a13a561fd3a07aa91f582a8e0c1d39ec4eae29` (runner code `050411d9ac`); bundle prerequisite is upstream `3c397d0`; see ASSETS.md.
- Independent verification: exact 17 full recordings match official events; held-out seeds 1001 and 1002 succeed. A clean archived checkout replays all four seed-zero conditions identically with the bundled native meshes; all 11 physics-enabled checks pass. The widened visual doorway trim clears the native robot and instruments in 13,485 sampled states across all 17 recorded trajectories, with a conservative 0.10 m clearance lower bound under the documented audit (`results/doorway-clearance.json`).
- Original game played: no. Real robot: no. Learned model: no. The scope is supported by documented game mechanics but stochastic timing and original-game outcomes were not compared.

## Work record

Contributor: **Xiao Cui (@2018cx)**, task direction and coordination. AI-assisted implementation/testing; human final review is not asserted. AI assistance designed, coded and ran the simulator and evidence pipeline at the contributor's request. No unperformed personal verification or hours claimed. The previous generic arm is superseded by native TidyBot model-based IK and control. The room-generation helper retains an unused legacy body specification, but the active model compilation combines room fixtures with the complete named robot source and excludes that older body. The actual simulator has only the native TidyBot joints, cameras and gripper. See REVIEW_AUDIT.md. Community review and acceptance remain open. See [NOTES.md](NOTES.md).


## Fixed new robot-revision evidence

[Winning video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-win.mp4) · [Losing video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-loss.mp4) · [17 full state recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-recordings.zip) · [Runtime source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-source.bundle) · [Licensed offline robot assets](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-assets.zip) · [Original media manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/ghost-tidybot-media-SHA256SUMS.txt) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-tidybot-20270101-v2/game2sim-ghost-tidybot-20270101-v2-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-ghost-tidybot-20270101-v2). All media are tied to the exact evaluated runtime `42a13a561fd3a07aa91f582a8e0c1d39ec4eae29`. No account is required.
