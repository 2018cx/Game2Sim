# TidyBot / Gen3 / LEAP tools

Set `MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1` and run `python -m env.agent --seed 0`. Each command is a JSON line. The interface exposes rendered 640×480 local camera PNGs, its own joint states, the receiving manifest and public ticket information. It does not expose object positions, contact flags, or the reference plan.

- `{"tool":"observe","args":{"camera":"wrist"}}`: no simulation time. Cameras: head, nav, wrist.
- `{"tool":"drive","args":{"x_m":0.2,"y_m":1.1,"yaw_rad":1.57,"camera":"head"}}`: stage base motion within x ∈ [−1.01,1.01] and y ∈ [−2.30,1.98]. Commanded profiles up to 0.255 m/s and 0.650 rad/s.
- `{"tool":"arm","args":{"extension_m":0.22,"z_m":0.785,"mode":"reach","camera":"wrist"}}`: same high-level depth parameter as the first task; the Kinova arm maps this to a forward nominal center of `0.26+(0.525−0.26)×extension_m/0.22` and a height. XY follows the robot's local +X direction; this is not a telescoping actuator. The goal must be reachable in the 7-joint chain. Modes: reach/lift/place/scan.
- `{"tool":"gripper","args":{"closed":true,"camera":"wrist"}}`: changes the independently actuated positions of the 16 LEAP joints. The command may fail to hold the load; observe to check.
- `{"tool":"wait","args":{"seconds":0.25}}`: 0.02–6 simulated seconds.

The wrist RGB inset in the replay reads the same camera data, with aspect-preserving scaling and bars. The clock is stopped between actions, including while a policy decides.

Card-terminal: after held `scan` and depositing merchandise, use bounded `arm` control with mode `press` to move the empty hand against the visible green terminal key. The tool exposes actual native RGB and the pending transaction/button travel (terminal sensor); only sustained measured native fingertip contact and passive travel can confirm the receipt. `press` without a pending scan awards nothing.
