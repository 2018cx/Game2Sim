# House Panda native rate-limited evidence

Exact runtime code `9e8c029ca6`: all 64 official controls and all 3,193,812 post-solver native 240Hz ticks audited. The nine physical Panda rates recorded no vendor-limit crossing. The regular four conditions and separately instrumented one-guard diagnostic have distinct evidence.

- Original native room [overview](overview.png), [grasp](handled-object.png), [physical sweep](stroke.png), [alternate inspection](shop.png).
- Same integration-tick exact decoded model [wrist](wrist.png) and [overview](model-overview.png).
- The public replay packages are generated with `python tools/native_review.py`, `python tools/camera_audit.py`, and `python tools/media.py --mode win --seed 102` (also `--mode lose`). The report retimer preserves complete recorded simulation time, presents contact windows at 1× and idle motion at 2×, and exports 24 decoded frames for inspection. The physical detector and model receive the same underlying simulator states, not post-processed policy inputs.
- The native [Franka Hand limits](https://download.franka.de/documents/220010_Product%20Manual%20Franka%20Hand_1.0_EN.pdf#page=12) are observed in this tested task. The accompanying trajectories are actual Bullet trajectories, not hardware recordings. No external learned-policy run or original game outcome comparison is claimed.

## Immutable v4b reviewer replay and data

- [Full win reviewer replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-conformance-v4b-20270101/house-panda-win-review.mp4)
- [Full wrong-finish reviewer replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-conformance-v4b-20270101/house-panda-loss-review.mp4)
- [17 complete native recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-conformance-v4b-20270101/house-panda-recordings.zip)
- [Native 240 Hz rate audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-conformance-v4b-20270101/house-panda-all-native-rates-proof.json)
- [Win decoded contact sheet](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-conformance-v4b-20270101/house-panda-win-review-contact-sheet.png)
- [Loss decoded contact sheet](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-conformance-v4b-20270101/house-panda-loss-review-contact-sheet.png)
- [Exact simulator runtime bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-house-panda-conformance-v4b-20270101/house-panda-v4b-exact-runtime.bundle)

[Release and checksum manifest](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-house-panda-conformance-v4b-20270101).
