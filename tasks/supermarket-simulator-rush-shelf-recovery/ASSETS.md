# Asset provenance

| File or folder | Origin and changes | License | Retrieval |
|---|---|---|---|
| downloads/stretch3 | Manufacturer-provided Hello Robot Stretch 3 published model and meshes, camera transforms, native joint/collision geometry, transmissions and contact exclusions; planar base and force-limited controller integration in env/stretch.py. | Apache-2.0 | [Pinned Menagerie directory](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/hello_robot_stretch_3); `python -m env.fetch_stretch` from task directory. |
| env/scene.py, env/graphics.py | Original procedural grocery scene: racks, carton labels, tile texture, signs, checkout, lights. | Apache-2.0 | Included |
| env/requirements.txt | Pinned free simulator and dependencies. | Apache-2.0, BSD-3-Clause, HPND, respectively | Install using pip |
| evidence | Original native simulator screenshots: whole scene, held carton, working Stretch 3 and actual model-facing RGB. | Apache-2.0 | Included |
| env/render.py, render_review.py, capture_stills.py | Original HUD and native scene rendering, no commercial game assets. | Apache-2.0 | Included |

The source asset list contains SHA-256 hashes for all 116 files in [STRETCH3-SHA256SUMS.txt](STRETCH3-SHA256SUMS.txt); verify from the asset directory using the absolute manifest path. The four screenshots in `evidence/` are original direct simulator renders (Apache-2.0). Videos, full-state recordings and the source bundle are original contribution files in the [fixed revision release](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-market-stretch3-20270101), Apache-2.0. Verify their bytes via the [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-media-SHA256SUMS.txt). Old gantry media is not evidence for Stretch 3.


The new robot-revision media are available in the [fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-market-stretch3-20270101) tagged at `796885e4c123347c16a6f6c4c272ca1c2cbf4a4c`, with [verified SHA-256 checksums](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/game2sim-market-stretch3-20270101-SHA256SUMS.txt). Original task evidence is Apache-2.0; separately sourced robot assets retain the licenses and provenance described above. Files exceeding 10 MB are external to the task folder.
