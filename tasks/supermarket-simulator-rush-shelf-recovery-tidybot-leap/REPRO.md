# Reproduce the physical and native camera evidence

Complete the pinned setup in README. From this task folder:
```bash
python -m env.trial --seed 0 --plan urgent_first --record recordings/win-00.jsonl.gz
python -m env.trial --seed 0 --plan bulk_first --record recordings/lose-00.jsonl.gz
MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=1 python render_review.py --recordings recordings --out media
```

The raw capture contains every sampled native robot/carton qpos, qvel and control; actual camera position/orientation, body poses, contacts and forces; held SKU; pending card receipt, passive card-button travel, stock/payment state and score; frame-local events and full per-physics-tick cumulative motor speed, actuator force and joint-limit excursion audits. The reviewer renderer restores actual recorded native states with `mj_forward` and draws each view using the **same** MuJoCo live native renderer as agent observations. Main 1280×720 view is actual native head camera; inset actual 640×480 wrist API RGB scaled to 240×180 without cropping and letterboxed to 320×180. Main pre-HUD and raw/fitted inset pixel hashes, sampled time, event and actual playback factor appear in the per-state manifest. Every action transition, physical grasp contact, stock, scan, terminal press and payment is included; navigation is accelerated with intervening representative frames. Full unaccelerated state recording remains separate. No resynthesized trajectories or unrelated screenshots.

Review playback additionally shows the actual named embodiment, receipts earned versus fixed receipt target and unpaid remainder, supported-stock progress against the five-item minimum, passive key travel, and real countdown/terminal order state. The benchmark has no simulated store cash balance, so no fictitious budget or cash loss is displayed. The status panel is added only over native live-rendered pixels; raw camera and trajectory evidence remains unchanged.
