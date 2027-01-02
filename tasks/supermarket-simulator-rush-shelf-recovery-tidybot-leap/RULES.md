# Scoped retail workflow and three distinct action kinds

## Kept, changed, left out

This task adapts one grocery replenishment/checkout subepisode of [Supermarket Simulator](https://store.steampowered.com/app/2670630). The developer describes scanning items and taking cash/card payments. We implement card approval; a [recorded gameplay walkthrough](https://www.youtube.com/watch?v=or0GvkclUeU) also describes pressing the green checkout approval. Game-derived operations: navigate between replenishment and checkout stations, physically restock the labeled products, physically pass held merchandise through the reader, then physically press the card terminal green key. The finite six-SKU/two-ticket setup, expiry and interlock are explicit benchmark adaptations, not a claim of exact commercial replay. The shared fixed 155-second expiry accommodates the newly required physically actuated card confirmation, conservatively above the measured seed-zero legitimate payment paths (~112–128 s) while the bulk-first sequence must serve six shelves before checkout. The cutoff is identical for every model, seed and normal condition, never selected per trial.

The source-linked inventory below covers only the replenishment-to-checkout cycle. The developer’s store description and public Restockers Update describe these activities. [Detailed sources and scoped comparison](SCOPED-ROUND-FIDELITY.md).

| Player-facing element of the scoped cycle | What our robot environment represents | Classification | Source |
|---|---|---|---|
| Navigable aisles linking replenishment and cashier areas | One contiguous walkable store with an aisle and checkout | Kept | Store |
| Inventory held in an organized storage rack | Distinct receiving locations on a rack | Kept | Store, Update |
| Physical handling and movement of goods | Individual free cartons must be grasped and carried | Kept | Store, Update |
| Unpacking reserved supply | Items start unpacked, ready for pickup | Changed | Store |
| Variety of products identified separately | Six distinct labeled product SKUs | Kept | Update |
| Goods on visible retail display shelves | Actual support geometry holds the placed items | Kept | Store |
| Product labels associated with shelf locations | SKU labels and redundant marks identify each corresponding place | Kept | Update |
| Put the designated product into its display location | Correct matching support contact required for stock credit | Kept | Store, Update |
| A quantity of one product occupying a display shelf | One active carton per task SKU, plus separate non-task display decoration | Changed | Store, Update |
| Shopper obtains available merchandise | Robot fetches the selected stocked item for the order; the availability order is explicit | Changed | Store |
| Checkout service for waiting customers | Two public checkout tickets, one urgent, instead of animated shoppers | Changed | Store |
| Individually scan merchandise | Physically carry a held item through the reader window | Kept | Store |
| Dedicated cashier / register station | Separate scanner and checkout surfaces | Kept | Store, Update |
| Handling cash or entering customer card payment | Physical green card-terminal approval after a held scan; cash and digit entry omitted | Changed | Store, Update |
| Revenue accounting after cashier service | Fixed integer-cent receipt credits, rather than the game's dynamic totals | Changed | Store |
| Completing the selected customer's transaction | Receipt credit and both orders completed are finite benchmark conditions | Changed | Store |
| Keeping customers satisfied while restocking and serving checkout | Urgent ticket expiry is an explicitly adapted delay/quality proxy | Changed | Store |

Kept 9, changed 8, left out as whole scoped elements 0; 13/17 = 76.47% weighted source correspondence. Exact finite 155s/two-ticket mechanics are disclosed adaptations, not a literal original-game run.

## Rules

1. The independently authored common 95g grocery cartons measure 110 × 60 × 110mm, plausible small boxed groceries and physically within all three named robot jaw openings. Correctly supported labeled shelf restocks count once per SKU as progress.
2. A merchandise scan requires native opposing grip contact, actual held pose in the scan zone and the item previously stocked. Scanning creates a pending checkout transaction, not receipts.
3. After removing merchandise from the hand, a passive spring-loaded terminal button must travel at least 8.5 mm while receiving ≥0.35 N contact normal force from an actual fingertip over ≥64 ms. A user/tool action label alone or a no-item press cannot create receipts. Confirmation accepts one previously scanned card receipt.
## Scoring, start, and end

4. Urgent ticket red must be paid before 155 simulated seconds, otherwise the customer departure ends the episode. The reference losing schedule puts the bulk restock first. Rule-off removes only the urgency cutoff, not scanning, card approval, contact nor stock constraints. The direct unstocked scan shortcut cannot create a pending receipt.
5. The winner finishes at least five distinct stocked SKU events and both paid tickets. Game-like score is $3.99 red + $5.49 purple, exactly $9.48. No extra arbitrary score for pressing. At least nine subgoal events include at least five stock, two scans and two paid-card confirmations in a completed reference workflow. Physical action taxonomy: drive, held scanning, native button pressing (grasp/place excluded under new policy).

A seed permutes six receiving-manifest carton locations, with the same physical initial state across its four conditions on each embodiment. The native recording and official trial table supply the exact source and measured outcome evidence; no precomputed outcome changes the live rule.

All three robots use the same MuJoCo timestep `.008 s`, elliptic contact cone, impedance ratio50, and 20 no-slip solver iterations. These are shared numerical convergence settings for the existing physical material/geometry/contact model, not increased friction, dynamic attachments, or altered scoring.
