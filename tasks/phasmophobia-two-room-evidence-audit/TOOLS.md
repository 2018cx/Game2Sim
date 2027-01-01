# Model interface
Run from task directory: `MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python -m env.agent --seed 0`. One JSON request and response per line. Responses return base64 PNG, measured actuator state, journal and public list of kit items in receiving order. No hidden ghost, location or simulator state.
- `{"tool":"observe","args":{"camera":"N"}}`: cameras N/S/E/W/DOWN/wrist.
- `{"tool":"drive","args":{"x_m":0.7,"y_m":0.6}}`: absolute base target in meters, x[-1.01,1.01], y[-2.30,1.98].
- `{"tool":"mast","args":{"x_m":0.60,"y_m":0.0,"z_m":0.97,"mode":"scan"}}`: relative XY/world Z, modes reach/lift/place/scan, x±0.8, y±0.63, z[0.765,1.30]. Scan intent plus actual held probe and spatial dwell yields a survey reading; submit does not generate evidence.
- `{"tool":"gripper","args":{"closed":true}}`; `{"tool":"wait","args":{"seconds":3}}`; `{"tool":"submit","args":{"ghost":"Shade"}}`.
- Staging rack x~-1.40, y marks -2.00,-1.43,-.86. Public kit manifest ordered by these marks. Room A x=-1.40; B x=+1.40. They each have nominal tables at y=.12,.70,1.28 for thermometer/EMF/book. Support surface z=.730; jaw center for grasp/place z≈.801. Thermometer survey zone near (room x,.12,.97). Retreat to hall near x=0 after placing all tools. No exact device offsets exposed.
- Shortlist signatures in RULES: Shade freezing/EMF5/writing; Myling cold not freezing/EMF5/writing; Revenant freezing/EMF2/writing. Use acquired readings; before them the case is underdetermined.
