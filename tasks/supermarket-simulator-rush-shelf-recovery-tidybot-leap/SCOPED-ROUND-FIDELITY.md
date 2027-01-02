# Source-linked inventory: ordinary in-store replenishment and checkout cycle

The scope is the ordinary in-store work cycle beginning when goods already exist in retail reserve, continuing through replenishing displayed goods, serving a waiting checkout and completing the selected transactions. The developer describes these responsibilities as part of the ongoing store simulation, not a separately named level or a finite six-item challenge. Neither this selected scope nor the source establishes a literal 155-second deadline or an exact two-ticket round. The benchmark makes that loop finite and designed for a controllable scheduling contrast; it does not claim an equivalent day or original-game win or loss.

Sources (developer Nokta Games): [Supermarket Simulator store page, About This Game](https://store.steampowered.com/app/2670630/Supermarket_Simulator/); [Restockers Update, developer release note](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/7309977427432771646), also available from Steam's public GetNewsForApp endpoint for app 2670630. Store screenshots show the retail setting, and the update specifies rack pickup and shelf product labels. Screenshots are comparison references only and are not redistributed or used as simulator assets.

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

Nine kept, eight changed, none wholly missing: (9 + 0.5 × 8) / 17 = 76.47%. The card approval is an explicit simplified correspondence, not all original cash/card entry modes. This is a source-based correspondence inventory for the stated subepisode, not a measured graphics similarity or an independent reviewer score. Store expansion, supplier ordering, setting prices, deliveries, cleaning, staff hiring, and security are not part of this selected replenishment-to-checkout cycle, hence are not included merely to inflate or depress the ratio.

A successful restock/payment service is represented by shelf availability and receipt credit; an unmet service is represented by the adapted urgent deadline. Actual finite benchmark loss, exact quantities, interlock and deadlines are introduced for the benchmark and explicitly separated from the original game. No original-game replay proving an exact 155-second loss or two-ticket mechanism is claimed. The card-only method and omission of cash/number entry are documented distinctions.

Two unlabeled native exact-source primary images are available for picture-only recognition: [wide aisle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-blind-review-A.png) and [actual wrist pregrasp](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-blind-review-B.png). Independent recognition, if performed, is recorded separately from author assessment in the review report.

Developer store gallery cross-check (viewed in the official Steam app-details screenshot listing for app 2670630): screenshot 0 shows multiple quantities of groceries on light-colored product shelves with yellow price tags; screenshot 2 shows an interior with loaded sales racks, categories and checkout queue; screenshot 4 shows inventory cartons on storage racks. These visual examples additionally support the stock quantity, storage versus sales roles, visible category context, aisle navigation and checkout rows above. Original developer thumbnails: [sales shelf](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2670630/b40f7ee28a8429e9ad7c6f016cf4e29cfcf6ba8d/ss_b40f7ee28a8429e9ad7c6f016cf4e29cfcf6ba8d.600x338.jpg), [shop checkout](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2670630/b0a62c37675c711c85c050bc8e5f96c7ff29b1a4/ss_b0a62c37675c711c85c050bc8e5f96c7ff29b1a4.600x338.jpg), [reserve rack](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2670630/2d87683322acd4433c97a18a3196326e1862e1fb/ss_2d87683322acd4433c97a18a3196326e1862e1fb.600x338.jpg). Comparison only, not included in the task.
