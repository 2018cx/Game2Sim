# Work log

- Original utility-room layout and dynamic rubbish, tools, bin, contact surfaces and green submit button. Real PyBullet motors, friction-only grasp, contact-derived cleaning/painting. No pose reset of a dynamic task object or robot during trial.
- First wall approach at y=0.305 m used excessive normal force and caused pad slip; measured contacts ~85 N. Reduced approach to 0.294 m and used low-friction plaster contact model. Then paint at the right rack failed because an open jaw overlapped the nearby bin; moved ochre pad to x=0.30 m. Both correct and incorrect colors tested.
- Added cabinet, sink, shelf, window trim, original material textures and visible irregular stain marks; contact surfaces unchanged. Added physical current-bin check and per-cell homogeneous repaint accounting.
- Original game mission was not downloaded/run; mechanics grounded in linked developer documentation. Human contributor selected task program; implementation and evidence generation are AI-assisted. Human verification time not measured or claimed.

## Reviewer revision: articulated robot
- Replaced the Cartesian prototype with a real PyBullet Panda URDF (seven revolute arm joints and two physical prismatic fingers), interpolated Cartesian goals solved by IK, and force-limited motor control; no robot or dynamic object teleport after initialization. Enlarged wall-contact pads and moved the workspace into actual reachable range (all dimensions in env/layout.py and env/room.py).
- Initial full control acquired all ten goals but the submit button did not depress consistently after a long motion. Added staged approach to the same physical button, with no direct work-order invocation. Genuine gripper contact, button-joint depression and dwell still gate submission.
- Aligned trim and shelves to the altered rear wall and use a rigid-mounted camera transform from the measured grasp link. All fixtures originally procedural; none cloned from game files.

- Provisional seeds exposed floor-level pickup collision and grip instability during rapid moves. Raised six workpieces onto physically supported low utility trays, aligned robot base with actual work surface, constrained IK to Panda joint limits, slowed waypoint motion and widened the bin. The visual revision initially used an authored 220 s safety ceiling, not a game rule. The rate-conforming revision uses 360 s for the slower native contact governor.

## Visual review follow-up
- Replaced overly flat surface fills with original matte tile, plaster, wood, cabinet paint, concrete and metallic surface details, under one shared light configuration. A distant service door and lamp make the maintenance bay less like isolated tabletop pieces.
- Kept the actual task contact geometry and scoring. The first shelf placement cleared the reachable tool-center bound but intersected recorded arm configurations, so it was relocated against the distant room wall. The revised fixture screening uses recorded link states and held-body poses, not tool-center bounds alone.
- Video no longer introduces an alternate wrist render or aspect-ratio distortion: both panes are derived from actual public observation JPEGs. The physically verified grasp and wall-stroke inspection frames are distinguished from native model-facing views.
- The hand, room proportions, rigid work coupons and broad materials are an approximation of a utility-room task. There is no validated model of lighting, articulated tools beyond the Panda fingers, fluid/cloth deformation, human footage, or original game geometry.

## Native rate-conformance follow-up
- An actual 240 Hz audit found transient joint-rate excesses even when commanded speeds met the data sheet. The final native controller uses a physical gear for the two fingers, synchronized joint waypoints, and geometry-defined low-speed envelopes at the wall, bin, submit surface and the visible rack during closed-jaw descent only.
- The final 64 official trials measured the actual solver state at every integration tick; no rate was corrected on readback or clipped in a log. The per-tick auditor, separate raw representative traces, and exact replay fixtures are reproducible through their documented commands.
