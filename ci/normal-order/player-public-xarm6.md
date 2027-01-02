# Player-visible Normal Order interface (template; final scene init per robot)

This is the entire authored small engine-service Normal Order, starting at an
unaccepted live offer. The task UI says the repair category and minimum
acceptable replacement condition. Use only the robot's public methods
observe(), move(x,y,z,roll_offset_rad=0), grip(closed,effort_N=None), and wait(seconds), with SI metres /
seconds and native bounded physical actions. There is no pause/reset/teleport,
direct game command, architecture-specific privileged state, or oracle plan.

- Observe contains native overview and wrist JPEG frames; actual measured TCP
  position; native arm/hand joint states; current parts' center coordinates
  and bilateral finger contact; actual mechanism handle positions, contact
  status, angular/linear travel, lock indicators and hold-open prop state;
  current visible inventory part-condition tags; measured native JOB/PROP cap centers (`visible_control_cap_xyz_m`, keys `submit`/`prop_release`) and the actual visible labelled support surface extents and top-face centers (`visible_support_surfaces`, box/park/scrap/spare0/spare1); actual captive switch travel (physical hard stops) and actual order/TCP elapsed
  time and credits; reported score and completion.
- The 30s authored offer countdown ends when the physical JOB terminal is
  accepted. A separate 420s benchmark physical-service budget then applies.
  The engine repair order requires discovery by physical wrist-camera view.
- The terminal requires bilateral physical fingertip contact and real
  depressed spring travel. The cover has two physical guided retainers and a
  front-hinged, passively supported bonnet. The vehicle hood hold-open release
  pin is a visible physical control. The used filter and the two inventory
  filters have rigid outer frames and real compliant paper panels.
- The controller holds a nominal downward native gripper pose by default. A player may request a finite wrist roll offset between −0.35 and +0.35 rad as part of any Cartesian move; the same live native IK and force-limited articulated motors move the physical wrist. `observe()` includes the actual wrist quaternion. Optional finite jaw normal effort is bounded to 0.5–16 N; omission uses the native default. Cartesian
  motion follows interpolated native motor targets while the world continues
  solving physics. A grip action closes the native fingers; actual held flag
  comes only from live bilateral contact, and loss of contact may drop a part.
  Center positions are measured object-frame origins, not guaranteed gripper
  targets. Use the actual visible surface and native contact states to decide
  approach and clearance. There is no hidden success action.
- Physical object placement only counts when supported, in the specified
  station and assembled. The source order's actual completion requires
  correctly restored assembly and the condition threshold, then physically
  finishing the job. Completion grants 120 authored credits once. No bonus
  for merely contacting or attempting the terminal.

The per-robot final packet will append initial native measured public camera
and observe output, exact public hardware caps, robot identity, actual
source-independent scene rule text, and allowed action interface metadata.
No historical winning reference trajectory, plan source, verifier logic,
future randomized values or scoring internals are given to the blind model.

Public interface version v17-visible-native-geometry-v2. The player runner instantiates the supplied `tools/public_player.py` adapter over the exact native simulator. It exposes only the four methods above; scripts must not inspect or write private attributes, invoke simulator calls, or change target state directly.
