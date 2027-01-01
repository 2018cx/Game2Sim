# Rules

Source keys: [Nokta Games store (Stock Goods, Cashier)](https://store.steampowered.com/app/2670630/Supermarket_Simulator/); [Nokta Games Restockers Update](https://store.steampowered.com/news/app/2670630/view/4149576298034368620).

| Rule | What happens in the source | What happens here and why |
|---|---|---|
| Supply | Goods arrive, are unpacked, and go into storage or on shelves (store). The official Restockers Update describes boxes taken from storage racks. | Start with six individual products on an opened receiving rack instead of modeling purchasing, truck arrival, unboxing and many identical units. Hold a carton via bilateral jaw contact; no attach constraint plays the part of grasping. Six SKUs and rack slot dimensions are benchmark choices. |
| Shelf labels | In-game product information labels exist on shelves (Restockers Update). | Each SKU is matched to a labeled destination. An accepted placement requires the matching slot, its actual support contact, no bilateral grip, sufficiently low translational speed, and 80 ms of stable occupancy. IDs 0–5 represent an abstract product assortment, not the game's products; color is redundant with bar count. |
| Checkout | Store describes scanning individual items and settling cash/card transactions. | An accepted scan is 48 ms of a held carton in the physical scanner window, during a scan-labeled arm motion. Red and purple are the two synthetic tickets. Receipt credits are 399 and 549 cents, fixed benchmark values. Exact turnaround/payment method, tax, and economic model are omitted. |
| Availability | Customers buy goods presented on stocked shelves; the source describes both shelf stock and checkout. | An item's receiving-to-shelf-to-register order must be respected. Direct-from-receiving scans cannot earn credit under the benchmark's explicit shelf-origin interlock. This is an adaptation to isolate the job's causal chain, not a claim that the original game contains a software interlock. |
| Urgency | Catalog suggests restocking while customers wait. The game has customer shopping/checkout; no exact patience time is sourced. | The red ticket must scan strictly before the adapted 85.000 s deadline. When it is missed the round ends, so the late decision can't be rescued by physically correct slower work. Purple has no separate deadline. The same tick order applies to every controller. |
| Round | The original has an ongoing store-management loop. | Five distinct placements and two paid tickets complete one episode. Six placements are expected for the presented winning plan. A 420 s simulation-only cutoff prevents unbounded waits. |

## Kept, changed, left out

Kept: physical shelving, stock labels, scanning items at a register and counting paid receipts. Changed: direct manipulation using a robot, two scripted tickets, scaled simple storage/rack geometry and deadline adapted to Stretch 3 travel, explicit adapted impatience and shelf-origin rules. Left out: custom shop construction, inventory purchases, stock room opening/payment, production schedules, animated shoppers, checkout change-making, hiring, store reputation and the proprietary game interface.

## Scoring, start, and end

The score is receipt revenue, in dollars, computed as integer cents internally. It is the analogue of the commercial game loop, not a claim to reuse its price schedule, and is distinct from the episode-completion boolean. The round ends by satisfying both ticket conditions and at least five matching stock events, by the urgent rule expiring, or by the 420 s harness deadline/budget. The controller can also return without finishing, which is not a timeout. Start states are seeded permutations of six ordering labels, independent small XY jitter of the cartons on receiving, and base pose jitter, with a 0.500 s physics-only settling phase preceding the clock.

A solve must use the same shelf detection and controller semantics. The rule-off treatment disables only the urgent deadline. The separate shortcut diagnostic disables only the shelf-origin interlock and leaves the urgent deadline on.
