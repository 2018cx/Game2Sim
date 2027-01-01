# Rules and trace vocabulary

## Rules

| Source rule / evidence | Simulation implementation | Origin / adaptation |
|---|---|---|
| House Flipper 2 Story Mode renovation jobs and tools including paint roller; [official site](https://houseflipper2.com/) | One original utility-room work order: remove trash, clear stains, repaint four designated sections | Source mechanic. Room dimensions, 3 trash, 3 stains, 4 paint patches are authored level choices. No full-house game economy. |
| Cleaning and painting performed as interactive actions; [developer December 20, 2023 feature update](https://store.steampowered.com/news/posts/?enddate=1703089883&feed=steam_community_announcements) | Dynamic trash must be unheld, stable and supported inside bin; held cloth must physically contact three lateral bins of a stain. Held paint pad physically touches three lateral bins on each selected section. | Original game tool interaction mapped to real rigid-body contact. Thresholds .035/.10 N normal force, 8 detector ticks (at 60 Hz) stable rubbish support, <0.05 m/s; 3 spatial bins each ~3 cm and 0.039 m vertical tolerance are authored. No fluid or stain chemistry. |
| Selected-area painting and tool size; [developer June 2024 patch notes](https://store.steampowered.com/news/posts/?enddate=1717693611&feed=steam_community_announcements) | Four target areas each require a specified client color; other color leaves physical work done but job rejected. No overspray outside the marked project areas represented. | Client finish, sage/ochre, target coverage and single rule switch are authored instance constraints, not measured game mission constants. |
| Renovations and customer jobs [official store](https://store.steampowered.com/app/1190970/House_Flipper_2/) | Physical green work-order button checks current physical bin contents, all stains, all patches and requested color, then ends trial. Rule-off only disables required color. | Full completion indicator 0/1 is our faithful coarse work-order status, not the original game's stars or currency. Added benchmark score 10 per satisfied subgoal; no original stars or money claimed. |
| No original time constraint asserted | Added simulation watchdog 360 s; timeout event identifies clock. | Own safety horizon. Increased because the prior 220 s watchdog cut off normal work with realistic Panda low-speed contact limits. Color acceptance, force-based wiping/painting and the physical submit check are unchanged. |

**Events:** `trash_collected`, `stain_removed`, `patch_painted`, `submit_button`, `work_order_completed`, `incomplete_submission`, `wrong_finish_submission`, `timeout` and command/terminal telemetry. Objects cannot be attached or teleported by the policy; settled rubbish is checked again at submission. A partial repaint invalidates a previously homogeneous patch. Source mechanics supported by developer documentation, not a side-by-side original-game replay.

## Kept, changed, left out

Kept room work-order semantics and interactive cleaning/painting. Authored original room, robot, three-strip abstraction, color work order, and bin. Left out economy, original assets, actual original-game stars, full houses, painting fluid and furniture changes.

## Scoring, start, and end

Seeded geometry and finish are frozen at reset. Source completion proxy is 1 for a fully accepted work order, 0 otherwise; progress is ten points per satisfied subgoal. A physically operated submit button ends the trial; 360 s added timeout also ends it.
