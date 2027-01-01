# Asset provenance

| File or folder | Origin and changes | License | Retrieval |
|---|---|---|---|
| env/scene.py | Original analytic MuJoCo geometry, cart chassis, gripper, packaging, storage/racks, shelf labels, scanner, tiles, cameras and lighting. No external game asset. | Apache-2.0 | Included |
| videos | Original task camera render of full trials from the matching simulator recordings. No audio, commercial game artwork, or game UI. | Apache-2.0 | Included |
| recordings | Full-state recordings from the same unmodified replayed trial conditions and seeds. | Apache-2.0 | Can be generated with the documented command; local media is staged for a public archive separately. |
| env/requirements.txt | MuJoCo, NumPy, Pillow packages pinned by version; no built-in game asset is copied or committed. | Apache-2.0, BSD-3-Clause, HPND, respectively | Install with pip |
| env/render.py | Render and HUD tooling; uses Pillow's default font, and no foreign fonts or icons are copied into this task. | Apache-2.0 source | Included |

References in RULES.md are rule documentation only. The names of the game and developer identify the basis of the adaptation. This task is unaffiliated with Nokta Games.
