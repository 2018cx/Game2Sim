# House Flipper 2: Utility-room work order — Fixed-base Panda

## Task

Collect three rubbish pieces, clean three stains and paint four wall sections to the requested client color. Press the physical submit switch after completion. The intentional losing plan paints the other client color, and the shortcut moves near the wall without acquiring the appropriate tool.

The simulation uses an authored utility-room work order, not copied game geometry. Source rules and scope are explained in [RULES.md](RULES.md). Task progress depends on measured physical manipulation and deformable surface contact, not action names or simulated labels. See [catalog comparison](CATALOG-COMPARISON.md) and [source-match visual comparison](SOURCE-VISUAL-COMPARISON.md) for the actual source-game part, directly observed player stills and explicit adaptations.

## Environment

Published Franka Panda URDF with a force-limited seven-joint arm and two physical fingers. This embodiment is installed on the original fixed plate.

A true mass-spring and bending soft-body mesh models the exposed wiping or paint face on each grippable backing. Soft material actually changes shape under contact. Credit for wiping or painting uses physical held-tool state, genuine node-on-coupon physical collision and normal load on the spring-controlled coupon; a rigid backing contacting that panel cannot score. The seven coupon front planes, three-strip criterion, starting seeds, client color check and scoring decision are shared by the independently replayed embodiments.

Native PyBullet 3.2.7 DIRECT TinyRenderer supplies both actual public model camera images and every visual frame in the review videos. The utility-room context includes an architectural enclosure, textured materials, cabinet and sink details, exterior utility context, and visible workpieces. Distant décor remains outside the actuated footprint.

The agent sees overview and wrist images, arm joint and TCP proprioception, the work-order/UI and the clock. Exact scene geometry and physical contact information are reserved for the reference plans; those plans may observe actual physical body and surface-node state. They only act via the same physical control helpers. The simulation clock runs during commands, not model deliberation.

## Run it

Run the pinned simulator with the repository's native official trial and check scripts.

```bash
python -m pip install -r env/requirements.txt
python -m env.trial --serve --seed 101
python ../../skills/game2sim/scripts/run_trials.py .
python ../../skills/game2sim/scripts/check_task.py . --strict
python -m tools.isolated_lattice
``` The agent API is available with python -m env.trial --serve --seed 101. Arm move takes x_m,y_m,z_m; grasp, release, wait, observe, quit are supported. The native live video capture hook can save model camera samples during a reproducible seed-101 win (and primary loss).

## Action and sub-goal inventory

10 scored sub-goals (three rubbish items, three stains, four wall paint patches). Physical wiping and paint application use genuine compliant surface contact; final submission physically presses a switch. Grasping, placing, lowering, pinching and lifting are not counted as distinct action kinds in the latest official rule. This catalog part is classified as Basic Manipulation.

## Results

The 64 authoritative same-runtime trials are in [results/trials.csv](results/trials.csv). All 16 exact-runtime winning states and native videos are packed in the immutable release. Prior rigid-face task measurements are **superseded** by this revision and are not evidence for deformable physics.

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 288.85 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 289.18 | 0 | 60 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 289.18 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 50.99 | 0 | 0 |
<!-- /results -->

- Videos: [native winning trial](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-first-win-101.mp4) · [native wrong-finish trial](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-first-lose-101.mp4).

- Media provenance: independent actual native seed-101 winning and wrong-finish executions of this exact runtime supply the videos. Each rendered sample was matched to its own complete native recording ([win](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-first-win-101-media-state.jsonl.gz), [lose](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-first-lose-101-media-state.jsonl.gz)) and [winning](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-first-win-media-local-audit.json)/[wrong-finish](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-first-lose-media-local-audit.json) independent physical and camera audits. The official 16 winning state recordings remain a separate exact-runtime grid.
- [Native shortcut trial](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-first-shortcut-101.mp4): additional exact-runtime basic-manipulation negative control, with [complete native state](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-first-shortcut-101-media-state.jsonl.gz) and [independent audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-first-shortcut-local-audit.json).
- Full state archive: [16 native recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-first-recordings.tar).
- [Per-file SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-SHA256SUMS.txt).

## Work record

The independent cloth-contact fixture and integrated smoke tests informed the native soft implementation. Complete final-run proof and reviewer evidence are provided for this exact release only. See [NOTES.md](NOTES.md) and [ASSETS.md](ASSETS.md).

## Authors

- Xiao Cui (@2018cx): scoped task design, source-game comparison, simulation and rule design, AI-assisted implementation and validation; the contribution is published under Apache-2.0, with upstream assets retaining their stated licenses.
