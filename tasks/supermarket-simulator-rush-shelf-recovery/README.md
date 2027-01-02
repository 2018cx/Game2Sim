# Supermarket Simulator: Rush Shelf Recovery · Hello Robot Stretch 3

[Proposal #40](https://github.com/primorLee/Game2Sim/issues/40) · [PR #42](https://github.com/primorLee/Game2Sim/pull/42) · [Stanford TidyBot chassis + Kinova Gen3 + LEAP Hand](../supermarket-simulator-rush-shelf-recovery-tidybot-leap/README.md) · [PAL Robotics TIAGo](../supermarket-simulator-rush-shelf-recovery-tiago/README.md)

## Task

This is one adapted, finite replenishment and card checkout subepisode of the published [Supermarket Simulator](https://store.steampowered.com/app/2670630). The same six 95g, 110×60×110mm authored grocery cartons, identical seeded layout distribution, fixed 155-second urgent deadline, receipts and scoring rules apply to each independent named robot. Task stages: correctly replenish labeled shelves; bring the actual held product through the reader; leave goods in the pack tray; then physically press the green card terminal key to confirm the pending transaction. The card press uses actual passive spring travel and sustained native fingertip contact, not an action-name condition alone. Full success: at least five physical stock placements, two held scans and two card receipt approvals (at least nine scored progress events), $9.48. Counted action kinds: drive, held optical item scan, physical card terminal pressing. Grasping and putting down objects are **not** counted as separate action types.

The three different arms/robot models are tested independently (not combined) using the same four conditions and 16 seeds. Plan order alone controls urgency: urgent-first, bulk-first, bulk-first with urgency alone disabled, direct unstocked scan shortcut. The shared 155s deadline is a documented adaptation required for the physical card transaction path, not an original-game timer claim.

## Environment

Published named model: Hello Robot Stretch 3 (parallel-jaw gripper; telescoping arm). Physically simulated joints and torque/force-limited position control, opposite native fingertip contact, no weld/attachment, no pose writes for carton transfer; a force-limited planar chassis abstraction is explicitly documented, not a real hardware drive replay. [Rules](RULES.md), [source assets](ASSETS.md), [physical limits](NOTES.md), and [task tools](TOOLS.md). Original game meshes, graphics and audio are not redistributed. Native RGB cameras and all review media are generated from the same MuJoCo scene. Camera crop/renderer parity is documented in [REPRO](REPRO.md). Reference controller reads actual geometry only to plan approach; agent-facing tools expose native camera and proprioception, not hidden object target truth.

## Run it

From repo root with Python 3.12:
```bash
T=tasks/supermarket-simulator-rush-shelf-recovery
python -m pip install -r "$T/env/requirements.txt"
(cd "$T" && python -m env.fetch_stretch)
MARKET_FULL_RECORDINGS="$PWD/recordings" python skills/game2sim/scripts/run_trials.py "$T" --again
python skills/game2sim/scripts/check_task.py "$T" --strict
python skills/game2sim/scripts/run_trials.py "$T" --replay --endings
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `urgent_first` | 16/16 | 0 | 497.44 | 9.48 |  |
| Losing plan | `bulk_first` | 0/16 | 16 | 155 | 0 |  |
| Losing plan, tested rule off | `bulk_first` | 16/16 | 0 | 529.65 | 9.48 |  |
| Shortcut | `direct_scan` | 0/16 | 16 | 155 | 0 |  |
<!-- /results -->

<!-- final-native-evidence -->
- [Full native recordings for every seed](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-recordings.zip); archive SHA-256 `6b31f4c00c4cfed0250df6c94f5ab16ca8637d7e5a59566cb9bca2244b149189`.
- [Native win video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-win.mp4) — 25.440s, exact raw/native renderer and frame-hash proof: [verification](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-win-native-verification.json).
- [Native loss video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-loss.mp4) — actual 155s urgency expiry and zero receipts; [verification](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-loss-native-verification.json).
- [All 16 physical winning-trace audits](evidence/review-b-all-16-wins.json), [all 64 native motor-limit audits](evidence/native-motor-audit-all-64.json), [shared scene/rules across all 16 seeds](evidence/same-scene-rules-all-three-models.json), [current exact summary](evidence/current-exact-summary.json).
- [Native aisle view](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-blind-wide-native.png), [native head pregrasp](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-blind-pregrasp-native-head.png), [native wrist pregrasp](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-blind-pregrasp-native-wrist.png), [native payment view](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-card-confirm-native-wrist.png). Every win contains six supported stock placements, two held scans and two paid receipts, for ten total scored subgoals (6 stock + 2 held scans + 2 paid receipts).
<!-- /final-native-evidence -->

## Work record

Scoped the original replenishment and card-checkout round from published game descriptions and recorded play; authored shop geometry, labels and materials; adapted the pinned named robot model with physical contact and documented motor limits; built the three independent embodiment variants with identical scene and rules. The reference plans and audit tools retain full native state, contact, action, score and event evidence. The task tools expose native cameras and documented control actions. The exact source, official seed/plan outcomes, trajectory records and independent checks are the reproducible work record.

Contributor: Xiao Cui (@2018cx). AI assisted implementation and tests; final reviewer acceptance is independent.
