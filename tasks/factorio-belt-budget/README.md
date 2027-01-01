# Factorio: Reserve the iron that the belt line still needs

A single robot feeds a stone furnace and turns six ore into four transport belts. It must allocate four plates to gears and route the other two directly to the belt cell: crafting all six into gears irreversibly exhausts a required input in this finite build. Completion requires placing four actual belt tokens into a shipping socket.

## Task

- **Task ID:** `factorio-belt-budget`; source-game catalog ID `factorio`.
- **Ability:** Long-horizon planning under finite, irreversible shared-resource allocation.
- **Decision:** Before moving the plates, select a whole-batch gear budget of four or six.
- **Contribution record:** Xiao Cui (@2018cx), task direction and project contribution; assistant-generated implementation and evaluation disclosed below. Do not treat this candidate as human-approved or maintainer-accepted.
- **Game-rule adaptation:** [Recipes, numbers, departures, and source links](RULES.md); [asset provenance](ASSETS.md).

## Environment

Headless PyBullet 3.2.7 CPU, Python 3.11, Linux x86-64. No GPU, game files, network access or account is required once dependencies are installed. The 2.6 × 1.6 m work surface has one three-axis Cartesian gantry and a parallel gripper. The five prismatic joints are force/velocity controlled; two normal contacts and friction are needed to lift a piece. Grip does not attach or snap anything to the gripper. Released bodies can slide, fall or miss. A port requires settled, unheld physical contact before accepting a typed token. Only recipe/input/delivery state transitions create or consume bodies.

Random seeds 41–56 shift all station and rack positions within bounded envelopes, changing each pickup/placement route without changing the recipe budget. The reference scripts may see true body and pad coordinates to test feasibility, not perception. The public policy does not get them.

### Public policy tools

From the task folder, launch `python -m env.trial --serve --seed 41`. It reads one JSON object per line; the initial response and each accepted action return two Base64 JPEGs (`overview` rig camera and `wrist`), XYZ proprioception, visible production counts, delivery gauge, and simulated clock. Use these tools:

| Tool | Input and behavior |
|---|---|
| `observe` | Read both cameras and production panel without advancing the simulation. |
| `move` | `x_m,y_m,z_m` in workspace meters: ±1.13, ±0.68, and 0.035–0.38. Motion is joint-motor limited; carry high at about z=0.235 m. |
| `grasp` | Close both jaws with limited force. Use after aligning the open gripper around a piece. |
| `release` | Open the jaws; gravity, contact and station rules determine the outcome. |
| `wait` | Advance up to 60 simulated seconds. No wall-clock thinking time advances physics. |
| `quit` | End the API session. |

The public camera is top-down, with the station row at negative Y. Along that row, left to right: fuel, ore, plate out, gear in, gear out, belt plate, belt gear, belt out 0, belt out 1. The rack is the left cluster across the table (dark coal at far left, six brown ore tokens); four green pads at right are shipping. Grasp/placement centers are about z=0.061 m at the pad. Nominal visual coordinates are in [layout.py](env/layout.py), but pads shift up to 19 mm in X and 28 mm in Y per seed. The model receives no exact coordinates of pieces, their hidden IDs or fixtures.

## Run it

```bash
python3.11 -m venv .venv
. .venv/bin/activate
pip install -r tasks/factorio-belt-budget/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-budget --try nothing --seeds 41
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-budget --replay --seeds 41
python skills/game2sim/scripts/check_task.py tasks/factorio-belt-budget
```

For a new simulated policy add a named callable to `policies/plans.py` and run `run_trials.py … --try NAME --seeds 41`, or use the public process API from another language. The reproducible trial and annotation generator are local; no third-party input files are needed.

## Results

<!-- results -->
<!-- /results -->

- **Sub-goals:** every winning complete run performs six plate conversions, two gear conversions, two belt batches, and four shipments. Three physical skill categories: gantry transport, friction grasp, and controlled placement by lowering/releasing.
- **Controls:** comparison changes only one initial batch-budget choice. Disabling the direct iron-plate ingredient leaves all movement skills, gear costs and score unchanged. In the third control, attempt actual ore deliveries; separately disable the typed delivery guard to show the same shortcut can score if not rejected.
- **Recordings:** [win](evidence/win-41.mp4), [loss](evidence/lose-41.mp4), and [20 Hz state/contact trajectories and SHA-256 manifest](evidence/README.md).
- **Not verified:** relative win/loss or time equivalence in the original game, performance on trained or API models, or physical hardware. Release contacts and friction are simulated, not measured hardware dynamics. Machinery internals, color choices, and industrial geometry are schematic original visuals, not the game's artwork.

## Work record

- GPT-6.2 Sol assisted with the draft rule decomposition, mechanics, physics implementation, tests, and packet preparation. Original scope and benchmark qualification are reviewed separately; no unverified human testing hours or operator study are claimed.
- [Development notes and unresolved limits](NOTES.md).
