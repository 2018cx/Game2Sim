# Three-model review evidence — Car Mechanic Simulator 2021 scoped air-filter service

This is the original narrow air-filter component, not an arbitrary new game task or an exact complete named Luxor Baronne story order. The game references are inventoried in [the scoped source list](SCOPED-SOURCE-INVENTORY.md): 7 kept, 6 changed, 2 missing, 66.7%. [Player-recorded air-filter walkthrough at 5:42](https://www.youtube.com/watch?v=_H2mf1opD7g&t=342s); [housing prerequisite and order evidence](https://www.gamepressure.com/car-mechanic-simulator-2021/replacing-parts/z2ebf5).

The declared class is basic manipulation: 9 scored sub-goals (retainer release x2, lid parked, old filter removed, spare installed, lid installed, retainer engaged x2, order completion) and one unambiguous action kind excluding grasp/place (physical pressing). The 48 actual full winning traces independently establish a minimum of 9 unique scored events and five physical spring presses per trial (one non-grasp action kind), with measured deflection >8 mm and contact ≥66 ms. These events match the separate official trace logs byte-semantically. The two decision-controlled loss and rule-off strata are retained as supplemental evidence. No long-horizon or extra model-kind points are requested.

[Source comparison](SOURCE-COMPARISON.md) records published game-video chapter timestamps and directly viewed source screenshots, matched to native recorded views. Full source media is not redistributed; no exact commercial-game visual equivalence is claimed.

## Rule/scene comparison
All three named model tasks use the identical source rule module, contact detector, seed layout function, visual scene module and material files, as verified by file hashes. The independent arms are fixed-base Franka Panda, KUKA LBR iiwa7 R800 (native model plus mounted named Franka Hand) and UFACTORY xArm6 (native six-axis model plus mounted named Franka Hand). The fixture, physical game scoring and context are unchanged. Only robot-specific mounting, kinematics, motor limits, camera attachment and contact-safe motion paths differ. Raw model and manufacturer evidence is in the native task folders; installed source assets are hash-pinned and not redistributed. No actual robot hardware deployment is claimed.

## Ten questions (current exact material)
| Q | Answer | Evidence |
|---|---|---|
| 1 | No | Prior title-blind native-picture assessment identified a generic robot work bay, not the original game by name or the named level. |
| 2 | No | The task is one source-backed mechanical component of an order; no full standalone source-game named level is claimed. A complete work-order round would be required to answer Yes. |
| 3 | Yes | 7 kept + 6 changed + 2 missing = 10/15 = 66.7%, with the physical order-completion condition retained in the claimed scope. |
| 4 | Yes | Native articulated joints, two physical sliders, observed bilateral friction grasp and support, measured spring compression; object and order events appear only through physically executed actions. |
| 5 | No | Source-game analogy is order accept/reject; benchmark's nine-goal progress score is separately identified rather than a claimed reproduction of game economic points. |
| 6 | No | Procedural concrete, metal, wall, cabinet door and toolboard texture maps are native; the large generic hood remains comparatively uniform. |
| 7 | No | Native overhead-like directional light is visible; TinyRenderer produces harder shadow edges than the source screenshots. |
| 8 | Yes | Authored housing, filter pleats, supported enclosing cover, clips, wheel/duct context and native robot models are represented with physically measured simulator sizes. |
| 9 | Yes | Furnished workshop enclosure, floor, work bay, overhead light, cabinet/shutter surfaces and pegboard. |
| 10 | Yes | All four native 1280×720 videos (fixed Panda win/shortcut, KUKA win and xArm win) match actual recording/API hashes at the eight independently decoded anchors; wrist PSNR 36.77–39.84 dB and main-view PSNR 38.87–40.75 dB. The two camera streams use the same native renderer and show actual pre-grasp object views. |

Final AI-assisted rubric counts level 2/5, pictures 3/5, based on the source-backed scoped component and all three current native model recordings. The release claim is limited to independently verified actual source/calibration, task outcomes, and native evidence. Final official acceptance remains a human reviewer decision.
