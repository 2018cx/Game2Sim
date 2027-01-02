# Rules and trace vocabulary

## Rules

| Source rule / evidence | Simulation implementation | Origin / adaptation |
|---|---|---|
| House Flipper 2 Story Mode renovation jobs and tools including paint roller; [official site](https://houseflipper2.com/) | One original utility-room work order: remove trash, clear stains, repaint four designated sections | Source mechanic. Room dimensions, 3 trash, 3 stains, 4 paint patches are authored level choices. No full-house game economy. |
| Cleaning and painting performed as interactive actions; [developer mechanics introduction](https://www.youtube.com/watch?v=aOQCo2rLpdU) | Dynamic trash must be unheld, stable and supported inside bin; held cloth must physically contact three lateral bins of a stain. Held compliant paint face physically touches three lateral bins on each selected section. | Original game tool interaction mapped to real rigid-body contact. Thresholds .035/.10 N normal force, 8 detector ticks (at 60 Hz) stable rubbish support, <0.05 m/s; 3 spatial bins each ~3 cm and 0.039 m vertical tolerance are authored. No fluid or stain chemistry. |
| Selected-area painting and tool size; [recorded-room guide](https://dotesports.com/house-flipper/news/house-flipper-2-adding-a-cafe-to-my-bookshop-guide) | Four target areas each require a specified client color; other color leaves physical work done but job rejected. No overspray outside the marked project areas represented. | Client finish, sage/ochre, target coverage and single rule switch are authored instance constraints, not measured game mission constants. |
| Renovations and customer jobs [official store](https://store.steampowered.com/app/1190970/House_Flipper_2/) | Physical green work-order button checks current physical bin contents, all stains, all patches and requested color, then ends trial. Rule-off only disables required color. | Full completion indicator 0/1 is our faithful coarse work-order status, not the original game's stars or currency. Added benchmark score 10 per satisfied subgoal; no original stars or money claimed. |
| No original time constraint asserted | Added simulation watchdog 504 s; timeout event identifies clock. | Own safety horizon. Increased because the prior 220 s watchdog cut off normal work with realistic Panda low-speed contact limits. Color acceptance, force-based wiping/painting and the physical submit check are unchanged. |

**Events:** `trash_collected`, `stain_removed`, `patch_painted`, `submit_button`, `work_order_completed`, `incomplete_submission`, `wrong_finish_submission`, `timeout` and command/terminal telemetry. Objects cannot be attached or teleported by the policy; settled rubbish is checked again at submission. A partial repaint invalidates a previously homogeneous patch. Source mechanics supported by developer documentation, not a side-by-side original-game replay.

## Kept, changed, left out

Kept room work-order semantics and interactive cleaning/painting. Authored original room, robot, three-strip abstraction, color work order, and bin. Left out economy, original assets, actual original-game stars, full houses, painting fluid and furniture changes.

## Scoring, start, and end

Seeded geometry and finish are frozen at reset. Source completion proxy is 1 for a fully accepted work order, 0 otherwise; progress is ten points per satisfied subgoal. A physically operated submit button ends the trial; 504 s added timeout also ends it.

## Soft-face revision (each robot model)

The rigid-backed flexible wipe head and two paint applicators use a genuine explicit 25-node spring-mass deformable skin (dynamic Bullet contact particles, equal-and-opposite stretch/shear/bend forces and anchored reaction on the physical backing). Their original work-piece starting racks retain physical low lips to prevent unheld tool creep. Wiping/paint acceptance requires a two-finger-held eligible handle, actual native skin-on-coupon contacts, and independently measured coupon reaction above 0.10 N consistent with the native node-contact force; carrier-on-coupon rigid contact is vetoed rather than credited. The front contact plane, spatial three-bin rule, client color, trash and physical submission guard all remain identical. The coupon backside is relieved by 3 mm to allow its real spring-guided contact-load measurement. The reference controller estimates the actual moving soft face and physically approaches each lateral bin via normal movement actions. It cannot directly invoke the scoring function.

The extra outer room detail is original procedural architectural context beyond the scoring volume; all variants share these details and cameras. No game assets are copied. This revision supersedes all previous rigid-material results; complete repeated native runs are required independently for each robot.

See [CATALOG-COMPARISON.md](CATALOG-COMPARISON.md) for the exact catalog part and fourteen-item independent source-game inventory.

The KUKA LBR iiwa 14 R820 uses the 504 s added watchdog (uniform time factor 1.4 relative to 360 s Panda baseline) and the same contact/rule/scoring definitions. Its physical mount differs as recorded in README; no scoring object or scene geometry is moved.

**Authored time-scale inventory:** the source-game work-order proxy has no original-game or scoring-rate timer; its only authored gameplay time rule is the simulation watchdog. It is multiplied by 1.4, 360 to 504 physical seconds, for this slower robot. The UI exposes equivalent base-clock elapsed seconds (physical / 1.4) and physical deadline; native review HUD shows both. The 240 Hz physical step, 60 Hz detector update, mechanically validated 8-sample contact persistence, force/rate thresholds and controller settling are physical measurement/control constraints, not game clocks, and are unchanged. The reference plan, reward and terminal decision are unchanged. A previous true seed101 watchdog timeout is preserved separately and never counts as a passing trial.
