# Factorio: complete Supply Challenge level 8 — UFACTORY xArm6 six-joint arm with mechanically mounted named Franka Hand

## Task

This is an embodied, single-player version of the original finite [Supply Challenge level 8](https://wiki.factorio.com/Supply_challenge). The 1:10 quantities are four iron plates, three iron gears, three electronic circuits, one science pack and two yellow belts. It retains the source 300-second clock at a shared 5:1 physical simulation clock and the original completion/time-bonus points. This is a rules-faithful production round adaptation, not the original full map or game assets. See [RULES.md](RULES.md), [source-round evidence](SOURCE-ROUND-INVENTORY.md) and [ASSETS.md](ASSETS.md).

The arena uses physical real stock and typed supply chests, native articulated hatch/drawer and spring selector, physically powered seven-roller output conveyor and friction-only native hand. Recipe transformations occur only after actual eligible native contacts, then physically emitted carriers; all score comes from accepted typed shipments. Scored quota groups: five; scored individually accepted shipments: thirteen. Three distinct non-grasp/place kinds are slide-opening machine hatch, pulling output drawer, pressing spring recipe selector (counted independently from movements, grasp and release). The loss strands the final direct plate in the gear station and actually expires; the causal rule-off modifies only the final belt's plate requirement. The shortcut attempts real raw shipments and receives no points.

## Environment

UFACTORY xArm6 six-joint arm with mechanically mounted named Franka Hand. Actual arm limits: 50/50/32/32/32/20 Nm; 2.40 rad/s; 0.05 m/s individual finger limit. The attached Franka Hand is physically mounted, not a gantry/floating gripper. Its opposed native fingers are mechanically synchronized by a compliant 8N gear constraint, with a 6mm empty closure clearance and 70mm nominal maximum opening; the actual conservative conveyor pickup close command is 35mm/s. Native high extended empty-hand wrist transits use a measured aperture/height/extension-based conservative 0.55 rad/s arm motor command, without altering loaded contact movements. The 50mm/s native individual-finger ceiling is independently measured, not widened. Actual native roller model: seven 120g tubular-steel rolling elements, 16cm-scale transfer frame, command 5 rad/s and motor torque .08 Nm under the URDF 12 rad/s/.10 Nm limits. Original outdoor scene, contact shapes for physical surroundings, rigid standardized handled material carriers and native-only cameras. No real robot hardware certification claim.

## Run it

From this folder (Python 3.11):

```bash
python -m pip install -r env/requirements.txt
python -m unittest discover -s tests -v
python -m env.trial --seed 42 --plan reserve_plates
python -m env.trial --seed 42 --plan all_gears
python -m env.trial --seed 42 --plan all_gears --off belt_needs_plate
python -m env.trial --seed 42 --plan raw_delivery
python -m env.trial --seed 42 --serve
```

From repository root use `python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-budget-xarm6 --replay` or `--again`. `python skills/game2sim/scripts/check_task.py tasks/factorio-belt-budget-xarm6 --strict` verifies complete evidence. Renderer and controls are native PyBullet; externally shared records identify the exact runtime. Independent players receive only public game rules, native overview/wrist cameras and gauge, physical fixture positions, and the move/grasp/release/wait/observe/geometry interface. Frozen independent actor scripts and actual per-quota outcomes are provided in the first robot’s results/models folder; the external observer calls the same native action methods, without hidden reference-plan access.

## Results

<!-- results -->
Fresh exact complete-level evidence pending; previous first-belt results are not current.
<!-- /results -->

## Work record

Contributor Xiao Cui (@2018cx), task scope, project direction and reviewer-driven requirements; AI-assisted implementation, source documentation and simulation validation. Actual external model-player sessions, native replays and human review are separate.
