# Factorio Supply Challenge level 8 rules

## Rules

[The official game overview](https://factorio.com/game/content) identifies the finite Supply Challenge scenario. [The level table and score rules](https://wiki.factorio.com/Supply_challenge) give level 8: 300 source seconds, 40 iron plates, 30 iron gears, 30 electronic circuits, 10 automation science packs, 20 transport belts. This embodied adaptation preserves a complete round, scales all quantities uniformly by 1:10 (4/3/3/1/2), and maps every source second to 5 simulated physical seconds on every robot. The source-game score is 80 plus 3.6 per source second left if all five quotas are satisfied; an expired round receives zero source points. The separate benchmark score is the number of correctly shipped units divided by 13 times 100; the loss can therefore have partial progress but cannot win or receive source points. No fabricated original game execution or native game asset use is claimed.

| Actual recipe / action | Source | Embodied mapping |
|---|---|---|
| 1 iron ore → 1 iron plate, 3.2 s | [Iron plate](https://wiki.factorio.com/Iron_plate) | Physical admitted raw carrier, finite duration, actual produced carrier appears only on exposed output tray. |
| 1 copper ore → 1 copper plate, 3.2 s | [Copper plate](https://wiki.factorio.com/Copper_plate) | Same furnace, distinct native physical material carrier. |
| Coal 4 MJ, furnace 90 kW | [Coal](https://wiki.factorio.com/Coal), [Stone furnace](https://wiki.factorio.com/Stone_furnace) | Real coal admission after native hatch opens; fuel charged only when recipe schedules, no thermodynamic claim. |
| 2 iron plates → 1 gear, 0.5 s | [Iron gear wheel](https://wiki.factorio.com/Iron_gear_wheel) | Independent physical gear assembly station. |
| 1 copper plate → 2 cables, 0.5 s | [Copper cable](https://wiki.factorio.com/Copper_cable) | Selected recipe and actual native admission into current recipe inventory. |
| 1 iron plate + 3 cables → 1 circuit, 0.5 s | [Electronic circuit](https://wiki.factorio.com/Electronic_circuit) | Same exact ingredient ratios, actual circuit carrier. |
| 1 copper plate + 1 gear → 1 science pack, 5 s | [Automation science pack](https://wiki.factorio.com/Automation_science_pack) | Sealed standardized physical science-symbol carrier; no real fluid transfer. |
| 1 iron plate + 1 gear → 2 yellow belts, 0.5 s | [Transport belt](https://wiki.factorio.com/Transport_belt) | Real native belt carriers; authentic ingredient ratios and quantities. |
| Choose recipe and transfer material | [Assembling machine](https://wiki.factorio.com/Assembling_machine_1) | Spring-button contact force >0.12N and measured >9mm deflection for at least four 60Hz samples; physical selector cycles four recipes. A powered actual seven-roller conveyor moves alternate intermediate/final output by native contact/friction to a centered receiving support and physically brakes the motor using actual contact/center sensing. No direct position changes or fake conveyor movement. |
| Five typed supply chest targets, score/time and terminal | [Supply Challenge](https://wiki.factorio.com/Supply_challenge) | Unique physically settled, unheld finished carriers at compatible labelled chests; no duplicate counting, raw inputs rejected and deadline measured. |

## Scoring, start, and end

The complete adapted source round begins with actual visible coal, iron ore and copper ore carriers above open physical stock fixtures. Finite remaining stock is 1 coal,17 iron and5 copper units, dispensed only after the prior actual one is admitted; cumulative totals 2/18/6. This replaces mining with finite supply, not in-game inventory duplication. Actual raw materials and produced bodies share a physically grippable nominal 46mm/60g rigid industrial carrier; materials have distinct authored tops. Physics is 240Hz, detector samples 60Hz, four consecutive qualifying loaded contacts and low speed (<0.065m/s) required for admission. The actual furnace hatch opens, native drawer moves, and selector physically presses; the roller link moves carriers via seven measured rotating native joints. Native robot grasping is friction contact only.

## Causal controls

The winning and losing policies complete the same major manufacturing chain. The losing plan sends the last direct iron plate into the gear input instead of the selected belt assembly input; with finite stock it cannot make the final two yellow belts and actually waits to the original source deadline. The tested-rule-off case removes exactly the requirement for a direct iron plate in the final belt recipe; the losing plan otherwise repeats its same physical operations. The shortcut performs real raw-material deliveries to finished-product typed chests. They cannot score by type checks; the wrong attempted delivery event is visible and independently auditable. Standing still achieves zero. All of these outcomes require actual native replay, recorded separately.

## Kept, changed, left out

The original desert factory appearance, production and conveyor motifs are documented in [the official Supply Challenge screenshot](https://factorio.com/static/img/content/supply.png); this task uses original native rendered physical geometry and procedural terrain, not any source image. The catalog's first-belt manufacturing workflow is preserved as a part of this complete original finite level; the additional source targets are deliberately included. The original world map, manual factory placement, long conveyor/inserter network, drills, power grid, original graphics and player inventory interface are not reproduced. A scale conversion and one shared assembly cell with separate stored recipe ingredients are explicit adaptations. The robot simulation has no weapons, combat or unrelated base-game mechanics. The reader can see the real source quota and score, the model gets the same values through `observe()`, and no claim of exact map or real-world hardware equivalence is made.
