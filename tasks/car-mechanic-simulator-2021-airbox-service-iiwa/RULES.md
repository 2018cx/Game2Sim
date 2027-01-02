# Expanded native mechanism rules

This version implements physical hood access corresponding to CMS2021 opening the hood before part disassembly, and physical pull-out/retaining clips corresponding to the documented source airbox clips. This is still the same scoped filter work component, not the entire commercial game or an exact original car geometry. The former static decorative hood is replaced by one actual revolute bonnet over the service fixture. Its movement is made by a robot's native contacts and a passive counterbalance acting under gravity; two housing snap retainers are limited native prismatic slides, originally pressure-operated buttons, now require measured physical pull travel and clip re-engagement. The actual TEST spring remains a press. All four decision controls remain. The separate benchmark score is 100×unique events/11; opening and post-service closing are the two new scored events. The benchmark-only time cutoff becomes 300 simulated seconds for the expanded mechanical sequence; the source game does not claim a 300-second deadline. The 80% condition gate remains unchanged.
# Rules

| Game mechanism | Source and original specification | Embodied adaptation |
|---|---|---|
| Repair and exchange worn parts for customer orders | [Official game page](https://store.steampowered.com/app/1190000/Car_Mechanic_Simulator_2021/), vehicle maintenance, condition and detailed service operations | One sealed air-filter work item on a stationary training fixture, not a whole car. |
| Cover before enclosed filter | [CMS2021 first-job walkthrough](https://www.youtube.com/watch?v=_H2mf1opD7g), filter-removal segment 5:42; [first-job text guide](https://prodigygamers.com/2021/08/15/car-mechanic-simulator-2021-first-car-luxor-baronne-1977-guide/) describes taking off the cover before the filter. | Supported lid physically encloses the installed filter. Two side rims hold lid; a robot must grasp and park it before exchanging the enclosed part. The original game has different housing types; this is an original generic test fixture. |
| Restore clips as assembly components | [CMS2021 discussion of two additional air-filter-box clips](https://steamcommunity.com/app/1190000/discussions/0/3828667551834621262/) | Two spring-actuated retainers with actual prismatic motion. One or both locked clips hold the lid through a fixed mechanical fixture constraint; both release before the lid can move. Reengage only with a seated lid. Angle and travel dimensions are simulator choices, not vehicle specifications. |
| Minimum acceptable work-order condition | [CMS2021 player explanation of order-specific minimum and allowable qualifying reused parts](https://steamcommunity.com/app/1190000/discussions/0/3875968032475935405/) | Choose a 92% or 48% spare against an 80% minimum (authored scenario values, original filter 12%). Correct terminal order submission checks installed part, seated lid, both locked retainers, and threshold. Off-condition ablates only threshold. |
| Completion | Work order accepted or rejected in CMS2021, game-derived boolean outcome | Physically depress a separate TEST control, adapting the game finishing UI. Source score=1 if order passes, zero otherwise. Derived benchmark partial progress=100×unique completed subgoals/11. Untouched worn assembly cannot pass. |

## Kept, changed, left out

The source-feature audit has 15 player-facing lines; the rationale and source references are in [SCOPED-SOURCE-INVENTORY.md](SCOPED-SOURCE-INVENTORY.md). It compares only the air-filter service component, not the entire first-order car.

| Source feature | Treatment |
|---|---|
| Service-bay context | Changed |
| Open hood to reach parts | Changed (physical opening from closed) |
| Enclosed air-filter housing | Kept |
| Retaining-clip operation | Changed (physical retained pull slides) |
| Remove cover before filter | Kept |
| Worn filter percentage | Kept |
| Removed part inventory | Changed (physical tray) |
| Select suitable spare | Kept |
| Store purchase | Missing |
| Customer condition threshold | Kept |
| Replacement installed before cover | Kept |
| Reengage cover retainers | Changed (physical retained pull slides) |
| Submit completed work order | Changed (physical TEST control) |
| Acceptance condition | Kept |
| Economic payout | Missing |

**7 kept; 6 changed; 2 missing; weighted retention 66.7%.**

Kept part-condition suitability and dependencies of enclosed filter/cover/retainers, not source game art. Changed inventory and UI operations into friction gripper, contact-detected parking and return, actual slider-pull/reseat travel, and final order test. Physically holding the lid is modeled as a rigid retaining constraint, created only with a physically seated lid and an engaged latch; it is not an artificial gripper weld. The installed filter has actual collision geometry; it remains under the lid. No object pose is set during a service trial. The global 300 simulated-second cutoff, metric dimensions, stiffness, masses, body shape, materials, 8 mm button threshold and 4 consecutive contact samples (60 Hz) are authored test dimensions. This is not a real motorized vehicle, maintenance manual, airflow assessment, or safety certification. No screws, driving, fuel, brakes, electrical or combustion simulations.

## Scoring, start, and end

Eleven unique goals: physically open bonnet, free each retainer, park lid, remove worn filter to scrap, seat spare, seat lid, lock each retainer, physically close bonnet, accept order. Repeated actions cannot inflate score. Two policies select opposite-condition stock, whose positions swap across seeds; all other skills and steps are identical. The untouched-order shortcut demonstrates nontrivial physical assembly enforcement, including actual exchange and bonnet access. The fully rebuilt wrong-spare plan succeeds when only the isolated condition threshold is ablated. A structurally incomplete assembly must fail even when threshold is removed.

## Supplemental causal probe (not another official score)

The untouched submit shortcut uses the initially closed housing and worn 12% filter; it fails the physical service-completion gate. A separate `premature_assembly` diagnostic physically fits a qualifying spare but omits restoring the cover and locks before submitting. Default rules reject incomplete assembly independently of the condition threshold; switching off `job_assembly` only in this diagnostic isolates that guard, without changing the official winning/losing condition ablation (`job_minimum`). The source order outcome and unique-subgoal partial score remain separate.

Physics safety refinement after the first genuine pilot: passive compliant stop springs settle within the unchanged native hard limits; carried items travel with clearance above the opened body panel. Complete order also requires actual worn-part removal and verified rebuilt/closed bonnet, not an accidental final placement alone. No previous data are reused.

A physical counterbalanced over-centre hood hinge and hold-open support sustain the open state. After reassembly, the robot physically depresses the separate support-release pin; the passive spring settles the hood, and the closing goal requires measured q within 0.085 rad and low measured angular velocity for four consecutive samples. Closing is not a fourth claimed action type.

Native physical joint rate and position tolerances remain fixed. Interior elastomer bumper springs add passive restoring torque/force before the existing native hard stops, with independently measured peak response; the counterbalance and detent motor model is separately capped. Robot effort/rate are measured at each solver tick.

The native mechanical hold-open prop engages only after true measured bilateral opening contact. The later separate spring-loaded support-release pin must be physically depressed by native fingertip contact, measured ≥8mm over four consecutive samples. This disengages the support and detent in the authored stationary fixture; real counterbalanced hinge dynamics settle the bonnet. Never writes joint state. Actual closure still requires measured position and low rate over four samples.

The support release pin is an original stationary-fixture adaptation of manually releasing a bonnet support; no claim the exact pin exists in CMS2021. The release pin and final TEST are both physical pressing, counted as one action kind, not two. The existing opening and pull actions remain distinct.
