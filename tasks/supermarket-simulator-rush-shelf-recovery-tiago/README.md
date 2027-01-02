# Supermarket Simulator: Rush Shelf Recovery · PAL Robotics TIAGo

[Proposal #40](https://github.com/primorLee/Game2Sim/issues/40) · [PR #42](https://github.com/primorLee/Game2Sim/pull/42) · [Hello Robot Stretch 3](../supermarket-simulator-rush-shelf-recovery/README.md) · [Stanford TidyBot chassis + Kinova Gen3 + LEAP Hand](../supermarket-simulator-rush-shelf-recovery-tidybot-leap/README.md)

## Scoped game task

This is one adapted, finite replenishment and card checkout subepisode of the published [Supermarket Simulator](https://store.steampowered.com/app/2670630). The same six 95g, 110×60×110mm authored grocery cartons, identical seeded layout distribution, fixed 155-second urgent deadline, receipts and scoring rules apply to each independent named robot. Task stages: correctly replenish labeled shelves; bring the actual held product through the reader; leave goods in the pack tray; then physically press the green card terminal key to confirm the pending transaction. The card press uses actual passive spring travel and sustained native fingertip contact, not an action-name condition alone. Full success: at least five physical stock placements, two held scans and two card receipt approvals (at least nine scored progress events), $9.48. Counted action kinds: drive, held optical item scan, physical card terminal pressing. Grasping and putting down objects are **not** counted as separate action types.

The three different arms/robot models are tested independently (not combined) using the same four conditions and 16 seeds. Plan order alone controls urgency: urgent-first, bulk-first, bulk-first with urgency alone disabled, direct unstocked scan shortcut. The shared 155s deadline is a documented adaptation required for the physical card transaction path, not an original-game timer claim.

## Embodiment

Published named model: PAL Robotics TIAGo (seven-axis PAL arm, torso lift, native two-finger gripper). Physically simulated joints and torque/force-limited position control, opposite native fingertip contact, no weld/attachment, no pose writes for carton transfer; a force-limited planar chassis abstraction is explicitly documented, not a real hardware drive replay. [Rules](RULES.md), [source assets](ASSETS.md), [physical limits](NOTES.md), and [task tools](TOOLS.md). Original game meshes, graphics and audio are not redistributed. Native RGB cameras and all review media are generated from the same MuJoCo scene. Camera crop/renderer parity is documented in [REPRO](REPRO.md). The reference controller can plan physically feasible grasp/carry motions in an isolated exact-state native simulator using only mechanical endpoints and actuator limits, then replay the chosen motion in the true live task. It does not inspect hidden score/rule outcomes or write scratch object states into the live episode, and the model-facing tools expose only camera/proprioception and public game status.

## Run

From repo root with Python 3.12:
```bash
T=tasks/supermarket-simulator-rush-shelf-recovery-tiago
python -m pip install -r "$T/env/requirements.txt"
(cd "$T" && python -m env.fetch_tiago)
MARKET_FULL_RECORDINGS="$PWD/recordings" python skills/game2sim/scripts/run_trials.py "$T" --again
python skills/game2sim/scripts/check_task.py "$T" --strict
python skills/game2sim/scripts/run_trials.py "$T" --replay --endings
```

## Results

<!-- results -->
Fresh current-source physical matrix pending; earlier pilots are not presented as official results.
<!-- /results -->

Contributor: Xiao Cui (@2018cx). AI assisted implementation and tests; final reviewer acceptance is independent.
