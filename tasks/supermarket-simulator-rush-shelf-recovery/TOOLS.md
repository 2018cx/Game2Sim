# Robot tools

From this folder, run `MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python -m env.agent --seed 0`. Send one JSON object per line and read one JSON object per line. A successful call returns a base64 PNG (640×480), limited actuator estimates, and the public register/receiving panels. Nothing in the endpoint can call a reference policy, alter a rule, mutate an object directly or read recordings.

- `{"tool":"observe","args":{"camera":"DOWN"}}` (no simulation time). Cameras N/S/E/W look from a mast at a slight downward angle; DOWN looks vertically; wrist shows the moving gripper workspace.
- `{"tool":"drive","args":{"x_m":0.2,"y_m":1.1,"camera":"N"}}` commands the base's absolute floor position in meters. Reachable rectangle: x ∈ [−1.01,1.01], y ∈ [−2.30,1.98]. Stow the arm high while driving for clearance.
- `{"tool":"mast","args":{"x_m":0.6,"y_m":0.0,"z_m":0.801,"mode":"reach","camera":"E"}}` moves the fingers' center relative to the base in XY, above the floor in Z. Range x ∈ [−0.80,0.80], y ∈ [−0.63,0.63], z ∈ [0.765,1.30]. Allowed intent labels: reach, lift, place, scan. Scan intent enables the optical reader but still needs a physically held carton in its beam.
- `{"tool":"gripper","args":{"closed":true,"camera":"wrist"}}` actuates the two jaws. It does not report a grip or choose an object. Use camera evidence.
- `{"tool":"wait","args":{"seconds":0.25}}` advances the physics for 0.02–6 s.

Public station references in meters: receiving x≈−1.40, shelf x≈+1.40; each has y marks −1.66, −1.08, −0.50, +0.08, +0.66, +1.24, sorted south-to-north. Receiving manifest lists product names in that order. The shelf colors in that order are red, orange, yellow, green, blue and purple. Cartons also bear 1–6 bars. Shelf surface height 0.730; a grasp usually centers at z≈0.801. Put the correct box on its matching shelf first, then re-grip for checkout. The reader center is near (0.18, 2.11, 0.90); there are two packing surfaces north of the aisle. Fixed geometry references are installation calibration, not exact carton poses. Carton positions have small unseen jitter, visible through cameras. Measurements and clock are orders of magnitude, not real-world specifications.

To compare a script through the official runner, add an independent function to `policies/plans.py` taking a `Market` object and use `run_trials.py ... --try name`. External model experiments should use this JSONL protocol; report them independently from the deterministic evaluator.
