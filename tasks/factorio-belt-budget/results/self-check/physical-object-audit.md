# Factorio Supply Challenge Level 8 — measured physical implementation audit
This records actual candidate observations, not maintainer acceptance. Final trial/replay, footage and human review are attached only after exact current checks finish.

## Source and geometry
The finite Supply Challenge Level 8 is documented at https://wiki.factorio.com/Supply_challenge and https://factorio.com/game/content. Its five goods, 300 s source timer and early completion point bonus remain. Quantity scale is 1:10; one source second is five physical seconds, for every robot. Source still https://factorio.com/static/img/content/supply.png; broader actual gameplay https://www.youtube.com/watch?v=yoF_bEXATXE&t=1312s (Supply Challenge chapter, not verified as exact Level 8 footage). The 17-line inventory records preserved, changed and missing source features. Original map, mining/electricity network and art are not represented as exact. The finite adapted round must deliver all five quotas.
Three fixed genuine named arm models work the reachable cell: Franka Panda, UFACTORY xArm6 with mechanically mounted Franka Hand, Kinova Gen3 with mechanically mounted Franka Hand. Actual 48 native starts showed every pair among 16 seeds moves at least two named stock/dispatch fixtures >0.10 m; maximum movement 0.921613 m; minimum pairwise maximum movement 0.198023 m. Native motors, friction-only grasp, actual collisions; no object weld, post-step pose override or contactless scoring.

## Item 4: actual physical object list
a–f correspond to touchable contact, appropriate shape, weight, rigidity, force motion, joint travel. N/A means physically inapplicable (fixed objects need no simulated mass; rigid objects without joints need no joint travel).
Handled objects are scaled standardized rigid parcels, with material identity embossed on the carrier. Cable, science chemical and belt identities are not exposed soft wire, elastic belt or loose liquid. No soft objects or liquid transfer are claimed. Native 20,000 independent shape rays across ten material types: worst absolute discrepancy 2.032 mm at grip and 8.367 mm elsewhere; zero mismatches/tolerance failures. 90 fixed bodies per robot, 245 visible and 245 collision shapes, 89 matching native shape descriptors; terrain actual UV mesh plane equals native collision top. 170 supported paint/stencil bodies are surface finishes, not floating props; zero unclassified visible noncontact solid.

| Actual visible kind | a | b | c | d | e | f | source/evidence |
|---|---|---|---|---|---|---|---|
| Metal bay platform | fixed collision | same box | anchored N/A | rigid | static | N/A | factory.py _world |
| Outdoor terrain | 18×16m collision | actual UV plane vs coincident collider | N/A | rigid compacted surface | static | N/A | visuals.py decorate_panda; measured terrain |
| Perimeter curbs | yes | same compound boxes | N/A fixed | rigid | static | N/A | visuals.py decorate_panda |
| Fixed furnace housing/brick/stack | yes | same native primitive solids | N/A fixed | rigid | static | N/A | visuals.py decorate_panda/decorate_distinct_machine_faces |
| Gear cabinet, teeth display and shaft | yes | same native geometry | N/A fixed | rigid | static | N/A fixed display | visuals.py decorate_distinct_machine_faces |
| Assembly cabinet and fixed face panels | yes | same native geometry | N/A fixed | rigid | static | N/A | visuals.py decorate_panda |
| Fuel/ore/gear/assembly pads | yes | 110mm native pad | anchored N/A | rigid | static | N/A | factory.py _world |
| Stock/dispatch chests | actual open walls and bottom | native open rigid wall boxes | anchored N/A | rigid | static | N/A | factory.py _world; actual start poses |
| Utility masts/insulators | yes | fixed native solids | anchored N/A | rigid | static | N/A no real grid claim | visuals.py decorate_industrial_context |
| Peripheral rocks | yes | same contact/visual compound spheres | anchored N/A | rigid stone | static | N/A | visuals.py decorate_industrial_context |
| Painted labels/stencils/caution bands | underlying physical surface | supported paint, no floating solids | N/A finish | dry paint | static | N/A | visuals.py visual(surface_mark=True)/stencil |
| Physical furnace hatch/handle | yes | matching native URDF | .12kg small moving hatch | rigid | actual finger forces, native friction | 0–.13m rail | env/mechanisms/hatch.urdf; native travel trace |
| Actual output drawer/handle | yes | matching native URDF | .18kg tray | rigid | opposed fingers and passive friction | 0–.12m rail | env/mechanisms/drawer.urdf; native trace |
| Recipe selector | yes | matching cylinder | .05kg moving button | rigid | actual finger press/spring | .014m prismatic | env/selector.urdf; press trace |
| Conveyor frame and receiving support | yes | matching actual boxes | fixed N/A | rigid | static | N/A | env/conveyor.urdf; actual pickup support |
| Seven conveyor rollers | yes | true rotating cylinder | .12kg each | rigid | bounded native motors/friction | revolute, cap12rad/s and .10Nm | env/conveyor.urdf; native arrival/rate receipt |
| Iron/copper ore/coal parcels | real friction | grip/body ray verified | .06kg physical rigid carrier surrogate | rigid packaged mineral identity | native force/gravity between recipe boundaries | N/A | factory.py _spawn; visuals.py part_shape |
| Plate/gear parcels | yes | native grip/body audited | .06kg parcel | rigid identity | real forces/settled admissions | N/A | factory.py _spawn; visuals.py part_primitives |
| Cable/circuit parcels | yes | native grip/body audited | .06kg rigid embossed parcel | rigid carrier, not loose wire | real forces/settled admissions | N/A | factory.py _spawn; visuals.py part_primitives |
| Science/belt parcels | yes | native grip/body audited | .06kg rigid sealed identity parcel | no exposed liquid/elastic product | real forces/settled admissions | N/A | factory.py _spawn; visuals.py part_primitives |
| Three actual arms and hands | native collision | source OEM/model geometry with physical hand | source link inertias; adapter documented | rigid links | native motor/physical contacts | real joint limits/actual every-tick receipts | env/panda.py, arm_mount.py, model assets |

Actual product creation/destruction happens only at the real stable admission and completed recipe/stock boundaries. Between these, only forces act on live parts. IK scratch-scene joint resets operate only on an isolated non-game client; initial live reset is before the run. No hand–workpiece constraint. Gear constraints synchronize mechanical finger slides only. Corrected xArm has compliant opposed-jaw gear, a 6mm empty closure clearance, and a conservative 0.55 rad/s native arm motor command only in measured high extended empty-hand transits; low contact and payload motions remain unchanged. Agent and reviewer cameras use the same actual PyBullet native scene/camera/light function; external HUD faithfully displays native source time, source points and normalized progress. The exact receipt and reviewer clips identify source SHA, not merely a README assertion.
