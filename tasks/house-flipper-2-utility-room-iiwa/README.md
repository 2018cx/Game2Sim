# House Flipper 2: Utility-room work order — KUKA LBR iiwa 14 R820

## Task

Collect three rubbish pieces, clean three stains and paint four wall sections to the requested client color. Press the physical submit switch after completion. The intentional losing plan paints the other client color, and the shortcut moves near the wall without acquiring the appropriate tool.

The simulation uses an authored utility-room work order, not copied game geometry. Source rules and scope are explained in [RULES.md](RULES.md). Task progress depends on measured physical manipulation and deformable surface contact, not action names or simulated labels. See [catalog comparison](CATALOG-COMPARISON.md) and [source-match visual comparison](SOURCE-VISUAL-COMPARISON.md) for the actual source-game part, directly observed player stills and explicit adaptations.

## Environment

Published KUKA LBR iiwa 14 R820 native arm URDF, actual articulated industrial arm with a commercial Franka Hand attached to its end flange using an authored 90 g, 30 mm metal mechanical adapter. It is installed on a fixed model-specific pedestal, base (0,-0.51,0.115)m. This is a simulated integration, not a claim of an off-the-shelf complete package. Hardware limits: 85/85/100/75/130/135/135 deg/s; commanded torque caps 140/140/120/110/70/32/32 N m; each hand slider is capped at 20 N and 0.050 m/s. The controller is a conservative subset of these caps. A separate exact native kinematic planning model selects the redundant elbow solution; only physical motors move the actual robot. A measured, collision-clearing forward dogleg handles the middle rack, and actual compliant normal contact centroids guide the physical sweep. The fixed robot pedestal is anchored on its own concrete plinth outside the scored work area. Physical arm and hand geometry, joint state and forces remain active throughout the trial.

A true mass-spring and bending soft-body mesh models the exposed wiping or paint face on each grippable backing. Soft material actually changes shape under contact. Credit for wiping or painting uses physical held-tool state, genuine node-on-coupon physical collision and normal load on the spring-controlled coupon; a rigid backing contacting that panel cannot score. The seven coupon front planes, three-strip criterion, starting seeds, client color check and scoring decision are shared by the independently replayed embodiments.

Native PyBullet 3.2.7 DIRECT TinyRenderer supplies both actual public model camera images and every visual frame in the review videos. The utility-room context includes an architectural enclosure, textured materials, cabinet and sink details, exterior utility context, and visible workpieces. Distant décor remains outside the actuated footprint.

The agent sees overview and wrist images, arm joint and TCP proprioception, the work-order/UI and the clock. Exact scene geometry and physical contact information are reserved for the reference plans; those plans may observe actual physical body and surface-node state. They only act via the same physical control helpers. The simulation clock runs during commands, not model deliberation. A uniform 1.4x game-clock time scale gives a physical watchdog of 504 s (baseline 360 s); native physical seconds, equivalent base-clock seconds and deadline are visible.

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

10 scored sub-goals (three rubbish items, three stains, four paint patches). Distinct non-grasp/non-placement actions: physical rubbing/wiping, paint application, and pressing the submission switch. The two surface operations share a deformation/contact mechanism, so we do not inflate their count into independent control primitives; this is a catalog Basic Manipulation task.

## Results

The 64 authoritative same-runtime trials are in [results/trials.csv](results/trials.csv). All 16 exact-runtime winning states and native videos are packed in the immutable release. Prior rigid-face task measurements are **superseded** by this revision and are not evidence for deformable physics.

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 335.96 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 336.6 | 0 | 60 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 336.6 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 50.84 | 0 | 0 |
<!-- /results -->

- Videos: [native winning trial](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-iiwa-win-101.mp4).
- Media provenance: an independent actual native seed-101 execution of this exact runtime supplies the video. Every rendered sample was matched to its own [complete native state recording](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-iiwa-win-101-media-state.jsonl.gz), with [independent physical/camera audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-iiwa-win-media-local-audit.json). The 16 official winning recordings below remain a separate exact-runtime grid.
- Full state archive: [16 native recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-iiwa-recordings.tar).
- [Per-file SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-three-robot-20270102/house-soft-SHA256SUMS.txt).

## Work record

The independent cloth-contact fixture and integrated smoke tests informed the native soft implementation. Complete final-run proof and reviewer evidence are provided for this exact release only. See [NOTES.md](NOTES.md) and [ASSETS.md](ASSETS.md).

## Authors

- Xiao Cui (@2018cx): scoped task design, source-game comparison, simulation and rule design, AI-assisted implementation and validation; the contribution is published under Apache-2.0, with upstream assets retaining their stated licenses.
