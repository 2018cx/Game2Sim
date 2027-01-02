# Asset provenance

| File or folder | Origin and changes | License | Retrieval |
|---|---|---|---|
| downloads/stretch3 | Manufacturer-provided Hello Robot Stretch 3 published model and meshes, camera transforms, native joint/collision geometry, transmissions and contact exclusions; planar base and force-limited controller integration in env/stretch.py. | Apache-2.0 | [Pinned Menagerie directory](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/hello_robot_stretch_3); `python -m env.fetch_stretch` from task directory. |
| env/scene.py, env/graphics.py | Original procedural grocery scene: racks, 95 g carton labels, generated tile/paint/laminate/powder-coat/rubber textures, signs, checkout and bracketed lights. These are not scanned or sourced commercial materials. | Apache-2.0 | Included |
| env/requirements.txt | Pinned free simulator and dependencies. | Apache-2.0, BSD-3-Clause, HPND, respectively | Install using pip |
| evidence | Original native simulator screenshots: whole scene, held carton, working Stretch 3 and actual model-facing RGB. | Apache-2.0 | Included |
| env/render.py, render_review.py, capture_stills.py | Original HUD and native scene rendering, no commercial game assets. | Apache-2.0 | Included |

The source asset list contains SHA-256 hashes for all 116 files in [STRETCH3-SHA256SUMS.txt](STRETCH3-SHA256SUMS.txt); verify from the asset directory using the absolute manifest path. The six screenshots in `evidence/` are original direct simulator renders (Apache-2.0). Previous-revision videos, full-state recordings and the source bundle remain archived in the [fixed revision release](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-market-stretch3-20270101), Apache-2.0. Verify their bytes via the [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-20270101/market-media-SHA256SUMS.txt). Old gantry media is not evidence for Stretch 3.


The previous (85-second V2) robot-revision media remain available in the [fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-market-stretch3-realism-v2-20270101) tagged at `02c7fc2f322342b0e96f4eef5d5fde832d55972a`, with [verified SHA-256 checksums](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-realism-v2-20270101/game2sim-market-stretch3-realism-v2-20270101-SHA256SUMS.txt). Original task evidence is Apache-2.0; separately sourced robot assets retain the licenses and provenance described above. Files exceeding 10 MB are external to the task folder.

The current calibrated evidence is packaged separately as `market-recordings.zip`, `market-win.mp4`, `market-loss.mp4`, their frame manifests, `market-source.bundle`, and `market-media-SHA256SUMS.txt`. The native model source and licenses are unchanged.


The new robot-revision media are available in the [fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-market-stretch3-conformance-v3-20270101) tagged at `3ee8ed9c5e4a6a2861d876df42bf27f6c1783b3b`, with [verified SHA-256 checksums](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-stretch3-conformance-v3-20270101/game2sim-market-stretch3-conformance-v3-20270101-SHA256SUMS.txt). Original task evidence is Apache-2.0; separately sourced robot assets retain the licenses and provenance described above. Files exceeding 10 MB are external to the task folder.


## Native evidence archive

| Runtime download | Source | License / contents |
|---|---|---|
| `downloads/recordings/` | [Immutable native recording ZIP](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-recordings.zip) (SHA-256 `6b31f4c00c4cfed0250df6c94f5ab16ca8637d7e5a59566cb9bca2244b149189`) | Original task-generated state, contacts, controls and events; Apache-2.0. No game art or private data. |
| Reviewer media | [Native exact-source video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-stretch-win.mp4) and same-tag frame manifests and stills | Original task simulation output; Apache-2.0. Native robot meshes are obtained separately from the pinned upstream sources above under their original licenses. |

Download the ZIP and extract it directly into `downloads/` to restore its `recordings/` paths. The member SHA-256 manifest is in [evidence/current-exact-summary.json](evidence/current-exact-summary.json).
