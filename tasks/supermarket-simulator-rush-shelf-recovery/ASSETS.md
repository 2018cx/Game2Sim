# Asset provenance

| File or folder | Origin and changes | License | Retrieval |
|---|---|---|---|
| env/scene.py, env/graphics.py | Original analytic MuJoCo geometry, cart chassis, gripper, original procedural pantry packaging, textured price cards, storage/racks, scanner, floor tiles, cameras and lighting. No external game asset. | Apache-2.0 | Included |
| videos | Original task camera renders of two complete trials, plus two direct robot-camera stills. No audio, commercial game artwork or game UI. | Apache-2.0 | [Successful](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-win.mp4), [deadline failure](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-loss.mp4), [shelf still](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-shelf.png), [checkout still](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-checkout.png) |
| recordings | Full 20.8 Hz states for the same unmodified trial conditions and seeds. | Apache-2.0 | [Pinned recordings](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-recordings.zip), [SHA-256 manifest](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/32e4a3f82728ea10860aed7a4ce951a81873dd4f/market-media-SHA256SUMS.txt) |
| env/requirements.txt | MuJoCo, NumPy, Pillow packages pinned by version; no built-in game asset is copied or committed. | Apache-2.0, BSD-3-Clause, HPND, respectively | Install with pip |
| env/render.py, add_overview.py | Render and HUD tooling; uses Pillow's default font, and no foreign fonts or icons are copied into this task. | Apache-2.0 source | Included |

References in RULES.md are rule documentation only. The names of the game and developer identify the basis of the adaptation. This task is unaffiliated with Nokta Games.
