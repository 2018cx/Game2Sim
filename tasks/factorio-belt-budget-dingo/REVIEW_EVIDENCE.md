# Second-embodiment review evidence

The comparison is to Factorio's published ore-to-yellow-belt production recipes, not an authored Wube campaign chapter. The trial set reproduces the same scene and decision with two distinct base kinds; it does not establish equivalence to all of Factorio. Unlike the fixed Panda, the Dingo-mounted Panda has an independent traction-limited drive and a measured off-dock pose. Evidence here is a contributor self-check, not a review verdict.

## Source inventory

| Game feature in the named slice | Workcell correspondence | Category |
|---|---|---|
| Coal energy | 4 MJ per input, furnace consumes power during active smelt | kept |
| Iron ore smelts to a plate | Same one-to-one count and 3.2 s recipe time | kept |
| Gear costs two plates | Same 2:1 cost and 0.5 s nominal time | kept |
| Belt pair costs a gear and plate | Same 1+1→2 equation and 0.5 s nominal time | kept |
| Choice of recipe in assembler | Physical spring replaces clicking the picker | changed |
| Resource distribution | Robot's settled physical lifts and placements replace dispatch | changed |
| Holding material | 46 mm carriers represent player inventory items | changed |
| Equipment location and geometry | Furnace/crafter/shipping sockets in an authored cell | changed |
| Output quantity in production statistics | Four crafted belts is separately shown as game-derived count | kept |
| Generic gameplay completion | Authored four-belt shipment and 210 s ceiling | changed |
| Power distribution and dynamic network | Outside the named recipe slice | missing |
| Native automated transport and inserters | Replaced by hand transport, not simulated as a network | missing |

Scoped inventory: 5 kept, 5 changed, 2 missing (7.5/12 under the official weighting, 62.5%). Treat this as a recipe-slice inventory, not whole-game closeness. No original global win/loss claim.

## The ten questions

| Question | Status | Evidence |
|---|---|---|
| 1. Recognizable without the title | Not shown | Raw unlabelled authoring reference is not independent recognition; native evidence in evidence/dingo-original-shot.png. |
| 2. Complete original round/level | No | This is a complete authored work order with reset, crafting and shipment; the task does not reproduce an original Factorio round. |
| 3. Important contents and original ending | No | The scoped graph preserves all three recipes; original-game ending is not claimed, and shipment/cap are authored. |
| 4. Robot does real physical work | Yes | Actual live forward dock; evidence/dingo-real-grip.png; per-trial contacts and springs in the release; rules and object bodies in env/factory.py. |
| 5. Counts exactly like the game | No | Recipe counts are kept separately; shipment score is the explicitly indicated benchmark metric. |
| 6. Materials | No | Concrete and machine surfaces incorporate authored texture; the short corridor walls stay comparatively plain. |
| 7. Source/plausible light and shadows | No | All important objects are lit with live simulated lighting, but the simple TinyRenderer light does not independently show room-emitter parity or soft edges. |
| 8. Shapes with real scale/detail | No | Native mechanical robot and recognizably distinct tools/ore; production items are standardized physical shuttles rather than photorealistic freeform parts. |
| 9. Finished scene and boundaries | Yes | Native docked and mounted-gripper images show the floor, lined walls, and industrial stations. |
| 10. Same model renderer and grasp visibility | Yes | Direct JPEG observations in evidence/ and camera SHA-256 manifest for actual video panes. Wrist input shows the stored pickup area. |

Level 1/5 on this strict source-level interpretation; images 2/5. Useful strengths are independent mobile contact mechanics, measurable resources/causal rule, and identical controller-visible media. Do not infer official author/maintainer approval from these checks.

**Fault pass.** No copied game assets; native real components; bots run separately; no hand-to-item weld, hidden tool action, fake model pane, unreported score or mock trace. The same pad coordinates and seed differences as the fixed variant are intentionally kept (±6 mm local change and identical station topology), so this is not a major layout-generalization experiment. Full scans, pressures, velocities, contacts and scoring stay visible in the actual raw captures. Notes distinguish active target speed and passive measured recoil rates instead of labeling them as the same bound.
