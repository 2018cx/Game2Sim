# Phasmophobia: Two-room evidence audit

Move a thermometer between two rooms, choose which to instrument, carry and place three real investigation devices, retreat to the hall and identify a ghost by the acquired journal readings. The candidate ghost and active room vary by seed. Playing the wrong room using the same control skills produces no complete evidence.

## Task

- Task ID: `phasmophobia-two-room-evidence-audit`
- Proposal: [finished brief](PROPOSAL.md).
- Ability: awareness of others, including placement and non-presence for the observed fictional evidence event.
- Decision: select measured colder vs warmer room. Winning trials include eight separate progress events: two survey readings, three supported placements, three acquired evidence readings. Semantic action kinds include drive, grasp, supported place/release; holding the probe to scan and submitting a journal selection are additional actions. Grasp micro-motions are not counted separately.
- See [RULES.md](RULES.md), [ASSETS.md](ASSETS.md), and [TOOLS.md](TOOLS.md).

## Environment

MuJoCo 3.3.7 CPU. One ideal fixed-height wheeled/holonomic base and prismatic mast, physically applied position actuators, friction pads gripping rigid encased instruments. Bounds: per-axis drive targets 0.96 m/s and 280 N maximum effort; mast 0.64 m/s and 60 N XY/65 N lift; 22 N jaw force each. The base does not model wheel traction or tilting. Furniture decoration, windows, lamps and walls are simplified, not all props collide; only the instrument tables and relevant boundaries are modeled as fixtures. The three physical tools use simplified rigid protective casing geometry, including a printed journal-face representation. No object attachment/welding during gameplay.

Public model surface returns actual on-robot RGB images, proprioception, public kit list and journal of acquired evidence; no true room/type, exact object positions or solver output. The deterministic reference uses nominal locations and the measured journal (not ghost ground truth). Physics runs require no renderer. The scene can render on CPU using Mesa software EGL. Model-facing camera output requires EGL. Seeds 0–15 form the reported test set; seed 9001 was an isolated development pilot. The hidden room/type and physical arrangement are randomized. The game rule adaptation intentionally narrows the candidate set; no trained or frontier-model scores.

## Run it

```bash
T=tasks/phasmophobia-two-room-evidence-audit
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python "$S/run_trials.py" "$T" --replay --seeds 0
python "$S/run_trials.py" "$T" --replay --endings
python "$S/check_task.py" "$T" --strict
```

Optional video capture/rerender from the task directory: `python -m env.trial --seed 0 --plan colder_room --record recordings/win-00.jsonl.gz`, then `MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python -m env.render --seed 0 --plan colder_room --record recordings/win-00.jsonl.gz --out videos/win.mp4`. Substitute `warmer_room` for the actual losing baseline.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `colder_room` | 16/16 | 0 | 52.76 | 100 |  |
| Losing plan | `warmer_room` | 0/16 | 0 | 52.97 | 0 |  |
| Losing plan, tested rule off | `warmer_room` | 16/16 | 0 | 52.97 | 100 |  |
| Shortcut | `guess` | 0/16 | 0 | 0 | 0 |  |
<!-- /results -->

- Videos: [complete evidence-driven success](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/a56c597012cd10bfcc00f388334932c84fd702b9/ghost-win.mp4) and [wrong-room reference](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/a56c597012cd10bfcc00f388334932c84fd702b9/ghost-loss.mp4).
- [Complete recorded state archive](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/a56c597012cd10bfcc00f388334932c84fd702b9/ghost-recordings.zip) for all 16 seeds and the seed-0 loss. [Room still](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/a56c597012cd10bfcc00f388334932c84fd702b9/ghost-room.png), [instrument deployment still](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/a56c597012cd10bfcc00f388334932c84fd702b9/ghost-instruments.png), [SHA-256 manifest](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/a56c597012cd10bfcc00f388334932c84fd702b9/ghost-media-SHA256SUMS.txt) and [exact runtime Git bundle](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/a56c597012cd10bfcc00f388334932c84fd702b9/ghost-source.bundle), prerequisite upstream 3c397d0.
- Original game played: no. Real robot: no. Learned model: no. The scope is supported by documented game mechanics but stochastic timing and original-game outcomes were not compared.

## Work record

Contributor: **Xiao Cui (@2018cx)**, task direction and coordination. AI-assisted implementation/testing; human final review is not asserted. AI assistance designed, coded and ran the simulator and evidence pipeline at the contributor's request. No unperformed personal verification or hours claimed. The counterpart motion controller was adapted from our independent Rush Shelf Recovery task; this room layout, evidence semantics, dynamic displays, observation and policies are new. Community review and acceptance remain open. See [NOTES.md](NOTES.md).
