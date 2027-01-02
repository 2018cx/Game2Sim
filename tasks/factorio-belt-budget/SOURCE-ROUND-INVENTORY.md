# Factorio Supply Challenge level 8: source-round inventory and adaptation boundary

**Status:** exploratory implementation; independent source-round and visual recognizability review pending. This is not a maintainer acceptance or a claim of exact game-map recreation.

Sources: [Factorio base game overview](https://factorio.com/game/content), [Supply Challenge scenario and demands](https://wiki.factorio.com/Supply_challenge), [Iron plate](https://wiki.factorio.com/Iron_plate), [Copper plate](https://wiki.factorio.com/Copper_plate), [Gear](https://wiki.factorio.com/Iron_gear_wheel), [Cable](https://wiki.factorio.com/Copper_cable), [Circuit](https://wiki.factorio.com/Electronic_circuit), [Automation science](https://wiki.factorio.com/Automation_science_pack), [Transport belt](https://wiki.factorio.com/Transport_belt), [Coal](https://wiki.factorio.com/Coal). This is a rules-based source inventory, not a frame-by-frame source-video reconstruction. Source map/game design, trademarks, art, assets and code are not copied.

| Source level 8 element | Implementation and boundary |
|---|---|
| One finite Supply Challenge level measured from start to its terminal result | Kept; no midway stop after a successful first belt. |
| Single-player resource/recipe scheduling | Kept; physical robotic manipulation supplies production inputs instead of direct game-character/UI control. |
| 300 s source deadline | Kept; 5 uniform physical simulation seconds per source second, not wall clock. |
| Iron plates quota 40 | Changed only quantity scale 1:10; four actual typed shipments. |
| Iron gear wheels quota 30 | Changed only quantity scale 1:10; three actual typed shipments. |
| Electronic circuits quota 30 | Changed only quantity scale 1:10; three actual typed shipments. |
| Automation science quota 10 | Changed only quantity scale 1:10; one actual typed shipment. |
| Yellow transport belt quota 20 | Changed only quantity scale 1:10; two actual typed shipments. |
| Successful round ends after all five quotas | Kept; actual native settled contact accepts uniquely produced typed carriers. |
| Deadline expiry fails the round | Kept; source score zero; benchmark progress reported separately, not source points. |
| L8 base win score 80 and 3.6 points/source second remaining | Kept; exact source-time scoring visible HUD. |
| Smelting iron/copper, furnace fuel consumption | Kept ingredient proportions and nominal durations; finite stock dispenser instead of physical ore patch extraction. |
| Gear, cable, circuit, science and belt ingredient ratios | Kept exactly; recipes process stable real admissions at physical workcells. |
| Dedicated typed supply crates | Changed physical crate arrangement, because source map/inventory isn't copied; five native contact-capable separate supply chests. |
| Production automation logistics | Changed; one physically configured shared assembly machine, internal recipe inventories, robot carrier transfer, and short actual motorized output conveyor with seven native physical rollers. Full source conveyor/inserter network still not reproduced. |
| Full source map, prebuilt supply challenge starting topology, mining/drill/power-grid expansion | Missing. The physical workcell uses a finite starting supply, source recipe ratios, and preinstalled furnace/gear/assembly modules. |
| Original game assets, source GUI windows | Missing; physically rendered original Bullet outdoor industrial geometry and native real conveyor, HUD independently shows exact source quota/time/score information. |

Classification for the 17 documented elements: kept 7, changed 8, missing 2; rule-inventory self-assessment (7 + 0.5×8)/17 = 64.7%. This is a rules-based comparison against the official level and official still, not a claim that an independent reviewer approved a frame-by-frame source-video match. Catalog originally says `From ore to plates, gears, and the first belt`; this candidate retains those physical elements and expands to an authentic complete finite source level, with extra material requirements. Do not mislabel it as the source tutorial or treat the prior partial first-belt implementation as an original entire level.

Score separation: source points only for full level and computed from time remaining; normalized benchmark progress is actual valid typed shipments out of 13. The causal losing policy strands the last iron plate in the gear machine, waits for the genuine deadline, and the rule-off alternative removes only the direct-plate requirement for the final belt recipe; the same policy otherwise performs the same actual physical operations. The raw-material shortcut attempts real raw-token deliveries to finished-product chests and receives zero accepted shipments.

Visual reference: the official game page directly supplies https://factorio.com/static/img/content/supply.png (desert, source furnace, metal assembler, red chests, inserters and yellow-arrow conveyor): this is a source visual comparison, not a copied asset.

General actual source gameplay reference: https://www.youtube.com/watch?v=yoF_bEXATXE&t=1312s (Supply Challenge chapter; exact Level 8 sequence not verified). This is explicitly a general chapter reference, not an independently verified source-level video.
