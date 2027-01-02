# Stretch 3 robot tools

Run from this task directory with installed requirements and downloaded assets:
```bash
MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python -m env.agent --seed 0
```
Send one JSON object per line; every successful call returns a native RGB camera PNG (base64), local joint estimates, receiving manifest and public ticket status. Wrist and nav are 640×480; the D435i head’s 640×480 optical output is rotated 90° counterclockwise into 480×640 upright display coordinates. The rotation preserves all rays and the native FOV. The review videos display the same D405 stream at their recorded poses, fitted without cropping in a 320×180 panel (240×180 image, 40 px bars on each side). No exact object positions, contacts or reference policy.

- `{"tool":"observe","args":{"camera":"wrist"}}`: no simulation time. Cameras: head (D435i), nav, wrist (D405).
- `{"tool":"drive","args":{"x_m":0.2,"y_m":1.1,"yaw_rad":1.57,"camera":"head"}}`: base planar translation and optional yaw in world radians. x ∈ [−1.01,1.01], y ∈ [−2.30,1.98]. Up to 0.255 m/s and 0.65 rad/s smooth-profile targets, plus settling.
- `{"tool":"arm","args":{"extension_m":0.22,"z_m":0.785,"mode":"reach","camera":"wrist"}}`: actuated four-stage telescopic extension, 0–0.52 m, finger center height 0.765–1.30 m; maximum commanded rates 0.195 m/s extension and 0.135 m/s lift. Modes reach/lift/place/scan. Local arm direction −Y; the base must face appropriately. Native wrist remains horizontal.
- `{"tool":"gripper","args":{"closed":true,"camera":"wrist"}}`: commands the native SG3 gripper slider and coupled finger mechanism.
- `{"tool":"wait","args":{"seconds":0.25}}`: advance 0.02–6 s.

Public station references: receiving x≈−1.40, shelf x≈+1.40; y marks −1.66, −1.08, −0.50, +0.08, +0.66, +1.24. Receiving manifest lists product names in that order; shelf colors red/orange/yellow/green/blue/purple. Shelf surface 0.73 m. Reader center (0.18,2.11,0.90); packing surfaces north of the aisle. Cartons have unseen position jitter. The camera can be used to correct it. Local gripper center lies around (−0.021,−0.422−extension,z) relative to the base; these are calibration references, not object truth.

Reference script reads exact carton centroids for its approach, which are not present on the external tool API.

Card-terminal: after held `scan` and depositing merchandise, use bounded `arm` control with mode `press` to move the empty hand against the visible green terminal key. The tool exposes actual native RGB and the pending transaction/button travel (terminal sensor); only sustained measured native fingertip contact and passive travel can confirm the receipt. `press` without a pending scan awards nothing.
