# Work log

- Original utility-room layout and dynamic rubbish, tools, bin, contact surfaces and green submit button. Real PyBullet motors, friction-only grasp, contact-derived cleaning/painting. No pose reset during trial.
- First wall approach at y=0.305 m used excessive normal force and caused pad slip; measured contacts ~85 N. Reduced approach to 0.294 m and used low-friction plaster contact model. Then paint at the right rack failed because an open jaw overlapped the nearby bin; moved ochre pad to x=0.30 m. Both correct and incorrect colors tested.
- Added cabinet, sink, shelf, window trim, original material textures and visible irregular stain marks; contact surfaces unchanged. Added physical current-bin check and per-cell homogeneous repaint accounting.
- Original game mission was not downloaded/run; mechanics grounded in linked developer documentation. Human contributor selected task program; implementation and evidence generation are AI-assisted. Human verification time not measured or claimed.

## Reviewer revision: articulated robot
- Replaced the Cartesian prototype with a real PyBullet Panda URDF (seven revolute arm joints and two physical prismatic fingers), interpolated Cartesian goals solved by IK, and force-limited motor control; no teleport after initialization. Enlarged wall-contact pads and moved the workspace into actual reachable range (all dimensions in env/layout.py and env/room.py).
- Initial full control acquired all ten goals but the submit button did not depress consistently after a long motion. Added staged approach to the same physical button, with no direct work-order invocation. Genuine gripper contact, button-joint depression and dwell still gate submission.
- Aligned trim and shelves to the altered rear wall and use a rigid-mounted camera transform from the measured grasp link. All fixtures originally procedural; none cloned from game files.

- Provisional seeds exposed floor-level pickup collision and grip instability during rapid moves. Raised six workpieces onto physically supported low utility trays, aligned robot base with actual work surface, constrained IK to Panda joint limits, slowed waypoint motion and widened the bin. The watchdog is an authored 220 s safety ceiling for articulated motion, not a game rule change.
