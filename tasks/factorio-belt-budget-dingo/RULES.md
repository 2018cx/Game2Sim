# Factorio recipe and benchmark rules

## Rules

| Event and change | Factorio base-game numeric source | Simulation |
|---|---|---|
| A burner receives coal and a stone furnace smelts iron ore into plates | [Coal](https://wiki.factorio.com/Coal) 4 MJ; [Stone furnace](https://wiki.factorio.com/Stone_furnace) 90 kW at speed 1; [Iron plate](https://wiki.factorio.com/Iron_plate) 1 ore → 1 plate in 3.2 s | Same discrete quantities, recipe time and fuel budget. A dock physically accepts each token. Fuel is accounted per active recipe, with no warm-up/heat simulation. |
| Craft an iron gear wheel | [Iron gear wheel](https://wiki.factorio.com/Iron_gear_wheel) 2 plates → 1 gear; 0.5 s base crafting time | Same quantities and base recipe time in a fixed crafting cell. |
| Select the transport-belt recipe in the assembler | [Assembling machine](https://wiki.factorio.com/Assembling_machine_1); manually select the recipe in its UI | The local cell starts unconfigured. The robot depresses a dedicated spring-mounted selector. A sustained actual finger contact and more than 9 mm of measured travel selects the recipe. Hovering, merely closing jaws or placing material near the selector cannot configure it. |
| Craft yellow transport belts | [Transport belt](https://wiki.factorio.com/Transport_belt) 1 plate and 1 gear → 2 belts; 0.5 s base crafting time | Same quantities and base recipe time. Only `belt_needs_plate` ablation changes the direct plate cost to zero; it retains the gear, output count, and time. |
| Geared iron cannot be used as a direct plate in the belt recipe | Direct ingredient and separate intermediate in the two cited recipes | No refilling the rack or reversing the allocated gears in this finite base-game slice. Space Age recycling and alternative recipes are out of scope. |
| Account for belts built | [Production statistics](https://wiki.factorio.com/Production_statistics), item production count | Source-derived output: belts crafted. Derived benchmark score: physically docked valid belts ÷ 4 × 100. Distinguish crafting and delivery. |
| Delivering raw ore cannot fulfill a belt-only quota | Author-defined benchmark shipment, not a game victory rule | Each settled ore placement at a shipment pad is logged; it scores nothing. `typed_delivery` may be switched off only in the positive shortcut control. |
| End the trial at completed quota or if time expires | Author-defined target and 210 simulated s safety ceiling; no corresponding global timer in Factorio | Deliver four belts to win. The scripted failed allocation stops when there is no feasible product remaining in this finite batch; an externally driven episode can keep acting until the ceiling. |

## Kept, changed, left out

- **Kept:** Factorio base-game recipe stoichiometry, irreversible allocation to the wrong intermediate for this finite scenario, base crafting times and output item accounting.
- **Changed:** Replaced inventory/UI actions with embodied Franka Panda arm transfers and contact-detected sockets. Round 46 mm diameter standardized shuttles with visible original distinct coal, rough ore, plate stacks, gears and belt pieces are physical surrogates, not Wube's models. Two always-ready crafting cells run at the nominal recipe times; they are not replicas of Factorio's powered assembling machines. The graph and finite resource allocation are authentic; the 3D layout, load/unload work, quota and ceiling are our experimental design.
- **Left out:** World traversal/mining, crafting new machines, native inserter/conveyor network, power grid, combat, recipes outside this subgraph, quality and recycling. Each unique actual output appears as a material carrier on a physical output tray only when its recipe completes. The fixture uses regular round carriers to avoid gripping geometry artifacts, and is not how the original game models inventory. The robot delivers transport-belt items; the benchmark is not conveyor commissioning.

## Scoring, start, and end

One coal and six ore tokens, zero initial plates/gears/belts, no recovery ore. Controlled physical transport, friction grasp and placement replace inventory clicks; a separate measured selector press replaces clicking the assembler recipe. The anticipated 14 scored sub-goals are 6 plates, 2 gears, 2 belt recipes and 4 shipments. Each shipment consumes a real, uniquely generated belt body. A failed plan may make an extra gear instead of preserving direct plates; neither extra gears nor idle time count as progress. All geometric values are authored metric choices; physics timestep 1/240 s, load debounce four sampled loaded contacts at 60 Hz (about 0.067 s), and acceptance speed below 0.065 m/s.

## Second embodiment: same rules and same clock

This folder changes only the robot, actuation, and robot-specific evidence/API. The operator drives a published Clearpath Dingo-D with a mounted Franka Emika Panda into reach at the start. At the undocked start, some required material trays are beyond Panda's reachable workspace. In all four reference conditions, the same initial dock action moves the live robot before its ordinary skills. For the second robot the global time factor is **1.0**: recipe and task clocks are unchanged and docking counts against the original 210 s cap.

| Compared item | Fixed Panda and Dingo-mounted Panda |
|---|---|
| Layout and randomization | Same generated workcell geography, obstacles, ports and seeds 41–56. Only robot start/mount differ. |
| Resource allocation | The plans differ only in allocating the last two plates directly or to gears. |
| Pressure switch | Same physical spring and contact threshold (9 mm, four sampled contacts). |
| Hold and release | Same two-pad friction grasp target and contact debounce. |
| Outcome, time, score | Same completion predicate, formula, timeout and unprocessed_delivery event. |
