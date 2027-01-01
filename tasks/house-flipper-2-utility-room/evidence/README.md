# Panda utility-room native evidence

The current PNGs are native PyBullet TinyRenderer frames. Neither source-game footage nor a real robot is used. Wide and close inspection views are marked as such and are separate from policy observations.

| View | Evidence |
|---|---|
| Native inspection view of the work bay | [overview](overview.png) |
| Held carton, with asserted force at both opposing Panda fingers | [handled object](handled-object.png) |
| Held cloth, with asserted positive force at the actual wall coupon | [contact stroke](stroke.png) |
| Decoded 512×320 wrist JPEG from the model observation at that contact | [model wrist](wrist.png) |
| Decoded 512×320 overhead JPEG from the same model observation | [model overview](model-overview.png) |
| Wide alternate inspection frame at that same contact state | [shop](shop.png) |

Reproduction in the task folder: `python tools/native_review.py`, `python tools/camera_audit.py`, `python tools/media.py --mode win --seed 102`, and `python tools/media.py --mode lose --seed 102 --record lose-102.jsonl.gz`. Set `GAME2SIM_CAPTURE_DIR` to an existing directory when running the official winning conditions to generate full joint, payload, contact, score and camera-pose recordings. Use `python tools/scene_audit.py path/to/recordings.zip --stride 4` to check the sampled joint and held-payload envelopes against fixtures.

The two video panes draw from the same public observation at the same simulator integration tick. Each 512×320 camera packet is decoded, uniformly resized and letterboxed. The output archive uses H.264 and is therefore not pixel-exact. The checked pre-encode composite layers are lossless.

## Historical articulated revision

The [prior public replay archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-house-panda-20270101) is tied to runtime commit `6169a587db38da3ed50cb875137277cd1c67ea3f` and code hash `d5b29cf0ca`. Its original video renderer used a different camera presentation than the current task. It is not evidence of current camera parity; these archived releases remain unmodified.

## Current runtime reproduction

The visual revision's exact runtime code hash is `f981121153` (runtime commit `5372ccb620ab75dfd6cc8b719037e8ba3f7f0108`). For fixed seeds 101–116, all 64 controls were replayed: win 16/16 (score 100), wrong finish 0/16 (score 60), wrong finish with color rule off 16/16 (score 100), no-work shortcut 0/16 (score 0), no timeouts. Start hashes, durations, endings, scores and prohibited actions exactly match every corresponding historical table row. Every winning trace has all 10 unique goals and four command types.

Full seed102 camera replays preserve start to physical button submission, with simulated duration 120.8333 s for the win and 118.7500 s for the wrong-finish loss. The exact-input parity test checks the wrist and wide panes during a measured opposing-finger grasp and a positive-force cloth-to-coupon stroke, including the prior physical tick. Wrong camera, wrong tick and aspect stretch are explicitly rejected. It does not claim that H.264 output is pixel-exact.

Panda self-contact and the manufacturer's lower finger-speed limit are outside this visual-only revision; see [the task README](../README.md) for these known gaps.
