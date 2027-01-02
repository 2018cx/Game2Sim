# Native UFACTORY xArm6 variant

Original first Panda narrative/evidence below is historical reference only. This task uses the actual UFACTORY xArm6 model with named Franka Hand mounted on a documented physical flange adapter; model-specific IK and joint controls, identical game scene, rules and seeds. The three real opening, pulling and pressing mechanisms are described in MECHANISM-PLAN.md. No official acceptance claimed.

# Factorio: Reserve the iron that the belt line still needs

A single robot feeds a stone furnace and turns six ore into four transport belts. It first selects the belt recipe by depressing a physical button, then must allocate four plates to gears and route the other two directly to the belt cell: crafting all six into gears irreversibly exhausts a required input in this finite build. Completion requires placing four actual belt tokens into a shipping socket.

## Task

- **Task ID:** `factorio-belt-budget`; source-game catalog ID `factorio`.
- **Ability:** Long-horizon planning under finite, irreversible shared-resource allocation.
- **Decision:** Before moving the plates, select a whole-batch gear budget of four or six.
- **Contribution record:** Xiao Cui (@2018cx), task direction and project contribution; assistant-generated implementation and evaluation disclosed below. Do not treat this candidate as human-approved or maintainer-accepted.
- **Game-rule adaptation:** [Recipes, numbers, departures, and source links](RULES.md); [asset provenance](ASSETS.md).

## Environment

Headless PyBullet 3.2.7 CPU, Python 3.11, Linux x86-64. No GPU, game files, network access or account is required once dependencies are installed. A compact two-row semicircular workcell uses the actual Franka Emika Panda robot in the pinned PyBullet model: seven native revolute arm joints and two native prismatic fingers, with native slide synchronization but no object coupling. The live robot is velocity- and force-controlled (native arm and 16 N finger motors), with a separate meshless IK scratch instance solely used to solve target angles, never to reset the live mechanism during actions. The native fingers share a parallel slide synchronization constraint, and the simulator uses no workpiece constraint. Two finger contacts and ordinary Coulomb friction are needed to lift each piece. Round 46 mm workpiece carriers are standardized physical fixtures, with matching visible materials. The arm collision engine enables nonadjacent self-contact, except one proven fixed-shell overlap in the pinned wrist. The actual part release and settled-pad detection remain the only input mechanism. Grip does not attach or snap anything to the gripper. Released bodies can slide, fall or miss. A port requires settled, unheld physical contact before accepting a typed token. A dedicated spring-mounted recipe selector requires >9 mm physical deflection while a jaw contact is sustained for four samples; no action API can set the assembler state directly. Only recipe/input/delivery state transitions create or consume bodies.

Random seeds 41–56 shift all station and rack positions within bounded envelopes, changing each pickup/placement route without changing the recipe budget. The reference scripts may see true body and pad coordinates to test feasibility, not perception. The public policy does not get them.

### Public policy tools

From the task folder, launch `python -m env.trial --serve --seed 41`. It reads one JSON object per line; the initial response and each accepted action return two Base64 JPEGs (`overview` rig camera and `wrist`), TCP XYZ and seven joint-angle plus two finger-position proprioception, visible production counts, delivery gauge, selector lamp state, and simulated clock. Use these tools:

| Tool | Input and behavior |
|---|---|
| `observe` | Read both cameras and production panel without advancing the simulation. |
| `move` | `x_m,y_m,z_m` in workspace meters: ±0.72, ±0.72, and 0.035–0.40 (not every Cartesian point is IK-reachable). Motion is joint-motor limited; carry high at about z=0.235 m. |
| `grasp` | Close both jaws with limited force. Use after aligning the open gripper around a piece. |
| `release` | Open the jaws; gravity, contact and station rules determine the outcome. |
| `wait` | Advance up to 60 simulated seconds. No wall-clock thinking time advances physics. |
| `quit` | End the API session. |

The overview camera is top-down. The wrist camera eye/target is rigidly defined in the Panda TCP frame using forward kinematics; image roll is aligned against world Y. Two arc rows of ports radiate from the base. Inner row, angle increasing from -99° to +99°: coal feed, ore feed, plate output, gear input, gear output, belt plate input, belt gear input, belt output. Outer row: coal stock, six ore carriers, second belt output and four shipping docks. Colored fixture labels identify each function. Material centers are about z=0.061 m; carry above z=0.235 m. Amber spring selector near (0.40, 0.0) turns green upon actual contact/depression. Pad positions vary by ±6 mm per seed; no exact coordinate disclosure. [Nominal layout](env/layout.py). The 4-item, two-batch allocation differs from #44’s one-pair proposal: both distinct belt output docks and four separate shipping placements are required, fuel must be physically supplied, and six ore carriers are individually transported.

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
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reserve_plates` | 16/16 | 0 | 147.96 | 4 | 100 |
| Losing plan | `all_gears` | 0/16 | 0 | 128.31 | 0 | 0 |
| Losing plan, tested rule off | `all_gears` | 16/16 | 0 | 146.89 | 4 | 100 |
| Shortcut | `raw_delivery` | 0/16 | 0 | 32.21 | 0 | 0 |
<!-- /results -->

- **Sub-goals:** every winning complete run performs six plate conversions, two gear conversions, two belt batches, and four shipments. Four physical skills: transport, grasp, place, and press. Even if transport is treated as part of pick-and-place, pressing the selector is a separate required third action category. Lowering/pinching/lifting are one grasp, not three.
- **Controls:** comparison changes only one initial batch-budget choice; both plans first engage the same physical selector. Disabling the direct iron-plate ingredient leaves all movement skills, gear costs and score unchanged. In the third control, attempt actual ore deliveries; separately disable the typed delivery guard to show the same shortcut can score if not rejected.
- Previous immutable revision's videos: [win, seed 41](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-win-41.mp4) and [loss, seed 41](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-lose-41.mp4).
- **Earlier public replay data:** [20 Hz state and contact recordings for all 16 seeds](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-recordings.tar.gz); [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-manifest.json); [whole scene](evidence/whole-scene.png), [handled objects](evidence/objects-closeup.png), [robot working](evidence/robot-working.png), and [exact policy-facing wrist](evidence/robot-camera.png).
- **Not verified:** relative win/loss or time equivalence in the original game, performance on trained or API models, or physical hardware. Release contacts and friction are simulated, not measured hardware dynamics. The pinned Bullet Panda uses the default load flags (no explicit arm self-collision mode); these are simulation feasibility trajectories, not hardware-safe commands. Machinery internals are not simulated: settled input contact begins a timed recipe, and its completion adds a new physical part to a free output pad. The industrial scene is original, not the game's artwork.

## Work record

- Contributor: Xiao Cui (@2018cx), task scope selection, project direction and review-driven requirements; AI-assisted implementation and local validation. No personal human replay is claimed.

- GPT-6.2 Sol assisted with the draft rule decomposition, mechanics, physics implementation, tests, and packet preparation. Original scope and benchmark qualification are reviewed separately; no unverified human testing hours or operator study are claimed.
- [Development notes and unresolved limits](NOTES.md).

The previous public evidence's source commit d803d6076e7cdbe5e6849e16f70cb37421b717a3 is included in the [source archive](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-source.tar.gz); [bundle checksum](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-source-SHA256SUMS.txt). Replay code digest c3b2a194b4.


## Historical fixed public archive

[Winning replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-win-41.mp4) · [Losing replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-lose-41.mp4) · [17 complete recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-recordings.tar.gz) · [Runtime source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-source.bundle) · [Evidence manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-manifest.json) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/game2sim-factorio-panda-20270101-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-factorio-panda-20270101). The older public media above are tied to runtime `d803d6076e7cdbe5e6849e16f70cb37421b717a3`. No account is required.


## Visual and camera audit

- [Actual whole scene](evidence/whole-scene.png), [fixture and workshop context](evidence/scene-lighting.png), [working robot](evidence/robot-working.png), [handled object](evidence/objects-closeup.png), [actual model fixed overview](evidence/model-overview.png), [actual model wrist](evidence/robot-camera.png), and native [plate](evidence/product-plate.png), [gear](evidence/product-gear.png), and [belt](evidence/product-belt.png) on the physical output ports.
- The replay panes embed the same 512×320 JPEGs and lighting as the model. Both panes resize uniformly; timing and source hashes are recorded in a JSONL sidecar. A native grasp with ore has exact post/pre-contact parity at consecutive physics ticks (timings in the parity evidence); the audit rejects swapped cameras, preceding frames and nonuniform resizing.
- Across five material variants, 5,000 seeded grasp-band rays match within 3 mm (worst 2.027 mm); 5,000 body-angle rays match within 10 mm (worst 8.367 mm). All 10,000 agree on hits. In the recorded trajectories, a separate reconstruction checks the robot’s collision AABBs and bounded workpieces against the major decorative boxes at sampled poses; it does not certify arbitrarily commanded trajectories or the intervals between samples.

Restore the local evidence independently with `python tools/native_images.py evidence`, `python tools/audit_contact_appearance.py`, and `python tools/audit_camera_parity.py` from this task's directory. To regenerate the complete win clip and time sidecar, use `python tools/replay_media.py --condition win --seed 41 --video candidate-win.mp4 --trajectory candidate-win.jsonl.gz`; for a shorter full-timeline preview add `--mode compact`, which densifies important events but does not skip intervals. Add `--video candidate-win.mp4` to the camera audit to check the encoded clip. Use `--condition lose` for the stopping case. The evidence-folder README distinguishes current native files from the older fixed public media.

[Published visual-v2 predecessor](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-factorio-panda-20270101-realism-v2) used the earlier physical runtime `915fe93` and should not be used as evidence of the hardware-conformance revision.


## Fixed new robot-revision evidence

[Winning clip](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-win-41.mp4) · [Losing clip](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-lose-41.mp4) · [17 complete recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-recordings.tar.gz) · [Frozen source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-source.bundle) · [Camera parity audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-camera-parity.json) · [Visual/contact ray audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-contact-appearance.json) · [Sampled swept clearance](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-swept-clearance.json) · [Exact trajectory audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-trajectory-audit.json) · [Every-tick native speed audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-runtime-speed-240hz.json) · [Actual native self-contact](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-self-contact.json) · [Five actual isolated materials](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-empty-cell.json) · [Clean checkout replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-clean-checkout-replay.log) · [Winning 24-frame audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-win-41-contact-sheet.png) · [Losing 24-frame audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-lose-41-contact-sheet.png) · [Loss camera parity](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-loss-camera-parity.json) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/game2sim-factorio-panda-conformance-v3-20270101-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-factorio-panda-conformance-v3-20270101). All media are tied to the exact evaluated runtime `d01944d799ccd1318cb46ec01b3d591cbce1a75b`. No account is required.
