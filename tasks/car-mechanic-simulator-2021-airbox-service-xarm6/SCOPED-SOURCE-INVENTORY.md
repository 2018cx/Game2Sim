# Source-feature inventory for the claimed air-filter service

This inventory counts the player-facing **air-filter replacement component** of a work order in Car Mechanic Simulator 2021 (Red Dot Games / PlayWay), not the entire first story job, a complete simulated car, or a claim that the game has a separate named air-filter-only story level. The game's first Luxor Baronne order includes additional unrelated repairs, which are explicitly excluded by this scope. Retainers are an air-filter-box mechanic documented for other vehicle configurations, so this is a source-backed composite of that work-order subtask, not an exact make/model reproduction.

Sources were rechecked:

- **S1** [Official developer/publisher game page](https://store.steampowered.com/app/1190000/Car_Mechanic_Simulator_2021/): garage service gameplay, condition-dependent work and original game identity.
- **S2** [Player-recorded first story order walkthrough](https://www.youtube.com/watch?v=39lT0Gm3XMg) lists a Round Air Filter (2 Carb) replacement among the other work items; [written first-job guide](https://prodigygamers.com/2021/08/15/car-mechanic-simulator-2021-first-car-luxor-baronne-1977-guide/) independently describes removing the enclosing filter cover.
- **S3** [Gameplay guide with original interface screenshots](https://www.gamepressure.com/car-mechanic-simulator-2021/replacing-parts/z2ebf5) documents hood access, visual condition clues, blocking dependencies, inventory, purchase and assembly ordering (unofficial guide; mechanics, not copied assets).
- **S4** [In-game player discussion of paired additional air-filter-box clips](https://steamcommunity.com/app/1190000/discussions/0/3828667551834621262/).
- **S5** [In-game player discussion of order-specific minimum part condition and qualifying used spare](https://steamcommunity.com/app/1190000/discussions/0/3875968032475935405/).
- **S6** [Work-order gameplay walkthrough](https://showgamer.com/en/prohozhdeniya-igr/20-prohozhdenie-car-mechanic-simulator-2021) documents sourcing a replacement and invoking the vehicle-condition order-completion action.

| # | Player-visible item or operation within this subtask | Source | Simulated treatment | Classification |
|---|---|---|---|---|
| 1 | Service bay with engine-side workspace | S1, S3 | Original furnished work bay with hinged bonnet, engine-bay hardware and air-filter fixture | Changed |
| 2 | Open the hood to reach the engine | S3 | Native bounded revolute bonnet initially closed; requires actual sustained bilateral physical opening | Changed |
| 3 | Air filter is inside a supported cover/base assembly | S2 | Separate lid, body, supports and enclosed replaceable cartridge | Kept |
| 4 | Release air-box retaining clips when that housing has them | S4 | Two actual prismatic retained slides with measured physical opening, rather than clicking removable clip items | Changed |
| 5 | Remove prerequisite cover before gaining access to filter | S2, S3 | Collision-supported lid remains retained until both clips release, then can be grasped | Kept |
| 6 | Old filter has a condition indicating replacement is required | S3, S5 | Worn filter has sub-threshold percentage; authored instance value 12% | Kept |
| 7 | Removed part becomes available in inventory | S3 | Physical parking/scrap support instead of a virtual inventory | Changed |
| 8 | Choose suitable replacement stock | S2, S3, S5 | Two physical matching cartridges with different condition percentages | Kept |
| 9 | Obtain replacement by store transaction | S3 | Stock is already present; no shop browsing or cash purchase | Missing |
| 10 | Customer order specifies a minimum acceptable condition | S5 | Authored 80% minimum, with 92% and 48% alternatives | Kept |
| 11 | Install replacement before closing surrounding components | S2, S3 | Physical seating of selected filter followed by lid | Kept |
| 12 | Restore the cover and required retaining clips | S3, S4 | Lid on physical supports; native guided retainer travel re-engages the lid-constraint only with seated cover | Changed |
| 13 | Invoke work-order completion after the physical repair | S6 | Physical TEST button replaces order-screen interaction | Changed |
| 14 | The required replacement must meet the order condition before completion is accepted | S5, S6 | Explicit physical assembly plus condition gate; incomplete/worn assembly rejected | Kept |
| 15 | The game grants an economic payout for completing an order | S1, S5 | Not modeled: boolean accepted outcome and separate task-progress score | Missing |

**Scoped feature retention: 7 kept, 6 changed, 2 missing = (7+0.5×6)/15 = 10/15 (66.7%).** The two missing administrative/economic operations are deliberately outside the mechanical evaluation. The filter operation's completion conditions (correct condition, dependent assembly restored, completion requested) remain explicit; the monetary payout, whole-car order and actual source UI are not represented. This is **not** a completeness score for the original Luxor Baronne job or a claim of a native independent source level. No original game assets or screenshots are copied into the task.

The source-game terminal analogy and the authored benchmark score are distinct. Task-level win means the physical, qualifying, reassembled work order has been accepted; partial credit is an original eleven-goal diagnostic. A source player choosing insufficient condition is explicitly represented by the losing plan, with the exact condition decision isolated in its rule-off control.
