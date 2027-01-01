# [Proposal] Supermarket Simulator: deadline-aware shelf replenishment and checkout

## Task

- **Game:** Supermarket Simulator (`supermarket-simulator`).
- **Scope:** Replenish six labeled SKU locations from a receiving rack and physically scan the products on two checkout tickets.
- **Ability:** Time pressure, expressed as a choice to interrupt bulk restocking for the waiting urgent customer.
- **Decision:** Serve the urgent ticket as soon as its product has been put on the shelf, or replenish the whole shelf first.
- **Difficulty:** Travel between receiving, shelves and checkout occupies the same robot. One urgent ticket has a deadline. Prices, hiring, theft, and the rest of the management simulation are excluded.
- **Outcome:** At least five distinct scored stock placements and both checkout tickets are required. The urgent-customer rule ends an unsuccessful round at its deadline. The simulation also has a documented safety cutoff.
- **Round:** Seeded permutations of cartons on the receiving rack and modest changes to the object placements and start pose. Declared phases use 16 seeds and the same layout for all strategies. Timing requires a pilot and will be reported from measured runs.
- **Subgoals/actions:** Six shelf placements and two scans in the winning trajectory. Drive, grip, lower/place/release and move the held product through a scanner.

## Rules and robot

- The developer's [store description](https://store.steampowered.com/app/2670630/Supermarket_Simulator/) describes unpacking and storing deliveries, shelving stock, scanning products and receiving payment. The [developer's restocking update](https://store.steampowered.com/news/app/2670630/view/4149576298034368620) documents shelf product labels and fetching boxes from storage racks. The exact two-ticket demand, urgency clock, prices and shelf-to-checkout interlock are adaptation choices, not reported original-game constants.
- One fixed-height planar wheeled-base abstraction with a reach-limited XYZ mast and a physical two-finger friction gripper.
- MuJoCo 3.3.7, headless Linux CPU. The script controller uses geometric scene data only for deterministic reproduction; the separate model tool interface exposes camera pixels, actuator readings and checkout HUD only.

## Test plan

- **Win:** Shelve the urgent product, scan it, finish replenishing the remaining SKUs, then serve the standard ticket.
- **Lose:** Put all six products on shelves before any scan. Switch off the urgent customer deadline while keeping all other rules and controllers fixed; this should rescue the plan.
- **Shortcut:** Scan the urgent product directly from receiving. Its checkout credit is blocked without prior shelf stock. Separately disable the interlock to show it can succeed.
- **Assets:** Original generated geometric props, labels and layout, plus original rendered visual evidence under Apache-2.0. No game artwork, map, code or sound.

## Team

- Xiao Cui (@2018cx): task scope and project direction. AI-assisted simulator implementation, provenance and local verification; no personal human replay claimed.
- First demonstration video: 1 January 2027, from the recorded seed-0 trial.
- No special staff assistance requested besides confirming the task scope and the customer-clock adaptation.

Revision note: the original proposal's ideal Cartesian mast was superseded by the manufacturer-provided Hello Robot Stretch 3 with its actual telescoping arm, lift, dexterous wrist and SG3 articulated gripper. The goal, five-stock minimum, six-carton workflow and two strategy treatments remain. The modeled deadline is now 85 seconds and global cutoff 420 seconds for the more realistic named robot.
