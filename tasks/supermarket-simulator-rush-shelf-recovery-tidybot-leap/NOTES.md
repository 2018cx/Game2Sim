# Current source and development history

Historical measurements below from earlier embodiments/card/solver versions are preserved transparently but do not represent the current exact matrix. The currently shared scene uses 95 g, 110 × 60 × 110 mm cartons, 155-second urgency, one passive card-terminal key, an identical timestep `.008 s`, elliptic cone, impedance ratio 50, and 20 no-slip iterations. The current matrix, independent raw support/three-action checks, and every-tick motor-limit audits are the only final evidence.

# Development and embodiment measurements

The physical apparatus changes from Stretch 3's jaw gripper to a four-finger, 16-actuator LEAP on the native TidyBot/Kinova body; the scene and evaluation logic do not change. Initial tests using an incorrect wrist transform collided with the hand and did not pick up a carton. Using the published reference mount, the 7-DOF arm moves a physical hand through a pilot pickup, placement and checkout without teleportation or attachment.

| Quantity | Held constant or measured |
|---|---|
| Stock load | 95 g modeled carton (0.932 N weight), 110 × 90 × 110 mm before noncontact labels. |
| Receiving and shelf height | 0.730 m support, 0.785 m nominal carton center. |
| Reach target | 0.525 m in front of the base in reference pose, 0.785 m center at the shelves, 0.900 m at checkout, 0.950 m high posture. |
| Motion profiles | 0.255 m/s nominal translation and 0.650 rad/s yaw with acceleration ramp; arm reference position targets spaced by 0.55 rad/s nominal joint target interpolation. These are simulated command profiles, not acceptance of all measured rates. |
| Actuator caps | 285 N per planar translation axis, 30 N·m yaw, 38/16 N·m upstream/downstream arm, 0.42 N·m per finger. Force limits are explicit simulation settings. They are not measured hardware efforts. |
| Camera and raw state | The 125 Hz physics produces 20.8 Hz native replay snapshots for model joints and velocities, camera extrinsics, poses, contacts, actions and score. The 720p replay uses the same MuJoCo renderer as the policy-camera interface. |
| First pilot | A grasp raised the original carton from 0.7849 m to 0.9025 m in the retained geometry. The initial urgent-first pilot scored its first stock event at 48.512 s and accepted an actual loaded scan at 90.048 s, before the 135 s deadline. |

The head, navigation and wrist cameras are simulation placements; no physical camera calibration or vendor safety guarantee is implied. Shelf-slot support, checkout contacts, unchanged hard conditions, and the one-factor time profile are checked independently of the rule's score. A separate evaluator must judge how recognizable this scene is from visuals alone.

## Exact-code seed 0 measurement

The winning full trial has 8,486 raw frames and ended at 407.232 s with six placements and both tickets ($9.48). Red checkout credit occurred at 90.048 s. The corresponding losing trial used the same layout and base pose, stopped on the tested 135.000 s deadline, had two supported placements and zero credits. See [the raw-state audit](evidence/seed0-native-contact-audit.json) and [scene/rules equality audit](evidence/same-scene-rules-audit.json).

At the raw sample instants, the winning run's maxima were 0.25050 m/s planar speed, 0.59795 rad/s yaw, 0.47478 rad/s at an arm joint, and 2.70567 rad/s at a finger joint. The summed normal contact force on a held carton peaked at 58.62 N, including contact transients. These sampled maxima are not every-tick, physical sensor, deformable carton, or hardware safety measurements.

### Hardware reference and sampled actuator commands

The [Kinova Gen3 7-DoF specifications](https://www.kinovarobotics.com/product/gen3-robots) give a nominal 902 mm arm reach, 2 kg full-range continuous payload and 0.50 m/s maximum Cartesian translation speed; a 0.525 m base-relative center is not a direct measurement of the Gen3 shoulder-to-interface reach. Table 40 of the [Gen3 User Guide R07](https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=103) lists general joint-speed limits of 1.39 rad/s for joints 1–4 and 1.22 rad/s for joints 5–7, both above the largest sampled arm-joint speed in the seed-zero pilot. The [LEAP Full assembly bill of materials](https://leaphand.com/assembly) lists XC330-M288-T actuators; [ROBOTIS](https://emanual.robotis.com/docs/en/dxl/x/xc330-m288/) lists 0.93 N·m momentary stall torque and 81 rpm no-load speed at 5 V. These two values are not a continuous rating or an operating envelope for the assembled hand.

The [sampled PD command audit](evidence/seed0-actuator-affine-audit.json) reconstructs clipped forces from recorded q/qd/ctrl and declared gains, not a torque sensor. The observed maxima for Gen3 joints 1–7 were approximately [1.99, 17.35, 1.25, 10.17, 0.85, 2.84, 0.69] N·m. Native finger commands remained within the declared 0.42 N·m simulation cap. The trial files make it possible to check analogous values for other layouts.

Current source uses the conservative published Kinova Gen3 V12 manufacturer ROS URDF effort caps 39Nm and 9Nm for arm joints 1–4 and 5–7; our actuator caps are 38Nm and 9Nm. OEM velocities 1.3963/1.2218rad/s, Actual every-tick rates have been verified for all 64 exact current native trials in [the motor audit](evidence/native-motor-audit-all-64.json). [Official Kinova source](https://github.com/Kinovarobotics/ros_kortex/blob/noetic-devel/kortex_description/arms/gen3/7dof/urdf/GEN3-7DOF-VISION_ARM_URDF_V12.urdf). All prior historical matrices in older note paragraphs precede new card terminal and common solver; only new exact-source results count for current review.

Current native LEAP end-stop and press refinement: native joint ranges and physical meshes are unchanged; `.080 rad` anticipatory MCP constraint margin and `.035 rad` on other native finger joints, stiff timestep-compatible `solreflimit=.016 1`, 1.35 s bounded interpolation, 0.42 N·m per-motor cap, and the real distal phalange collision surfaces participate in actual opposing thumb/finger contact, excluding palm/proximal surfaces. At checkout the unloaded fingers initially close away from the physical terminal; a 12 mm final commanded travel and immediate withdrawal avoid ramming the housing. Manufacturer ROBOTIS [XC330-M288 specification](https://emanual.robotis.com/docs/en/dxl/x/xc330-m288/) lists 81 rpm (8.4823 rad/s) no-load speed and 0.93 N·m momentary stall torque at recommended 5 V. These are upper envelopes, not continuous ratings. Independent raw audit additionally checks the two supported opposing contact groups lie on opposite sides of actual carton center.

The prior `.035 rad` MCP margin still let the hardware model exceed a nominal end stop during two non-winning/ablation trajectories. The stronger early-braking margin does not widen the actual joint range, modify geometry, or raise torque. Actual candidate shortcut, bulk rule-off, and win all had zero joint position excursion, and finger peak respectively 8.3313, 8.3268, 8.3314 rad/s below the vendor no-load maximum. Final results are from the newly committed exact runtime, not these pre-freeze pilots.
