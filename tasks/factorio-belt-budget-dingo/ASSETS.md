# Asset provenance

| File or folder | Origin | License | Change and setup |
|---|---|---|---|
| env/dingo/ | Clearpath Robotics Inc., [pinned Dingo-D Chassis](https://github.com/dingo-cpr/dingo/tree/68806fdffabfd612a3414b7e8d6cb19c496f8a0e/dingo_description) | [BSD-3-Clause](env/dingo/LICENSE) | Actual metric chassis, converted from Collada to OBJ/MTL with tools/convert_dingo_mesh.py; retains source diffuse colors, transforms and dimensions. |
| env/dingo/diff_chassis_collision.stl, wheel.stl | Clearpath Robotics Inc., [same pinned mesh source](https://github.com/dingo-cpr/dingo/tree/68806fdffabfd612a3414b7e8d6cb19c496f8a0e/dingo_description/meshes) | [BSD-3-Clause](env/dingo/LICENSE) | Byte-identical; the [Dingo-D xacro](https://github.com/dingo-cpr/dingo/blob/68806fdffabfd612a3414b7e8d6cb19c496f8a0e/dingo_description/urdf/dingo-d.urdf.xacro) gives the measured metric model dimensions, positions and inertias. |
| Franka Panda native geometry/fingers | [PyBullet Panda assets](https://github.com/bulletphysics/bullet3/tree/master/examples/pybullet/gym/pybullet_data/franka_panda) from PyBullet 3.2.7 | [Apache-2.0 provenance license](model-provenance/FRANKA-PANDA-LICENSE.txt) | No mesh copied into PR; locally formed mounting URDF points to native meshes. [Package asset hashes](model-provenance/franka-panda-pybullet3.2.7.sha256). |
| env/materials/, env/models/ | Same original concrete, brushed metal and mineral assets as fixed task | Apache-2.0 | Reproducers tools/build_material.py and tools/build_minerals.py. |
| Other env/ | Original scene, fixtures, rules and textures | Apache-2.0 | Unchanged scene, rules and numerical dimensions; no game artwork, code, maps or sounds used. |
| evidence/, downloads/, results/ | Official runner and the actual second-robot simulation | Apache-2.0 for original content; sourced robot materials retain their licenses | No private data; no real factory footage or game rendering. |

## Recordings and videos

The pinned [public release](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-factorio-dual-robot-20270102) contains the 720p winning replay, full camera evidence and all sixteen per-seed full-state recordings under recordings/. Verify artifacts against the [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-dual-robot-20270102/factorio-dingo-SHA256SUMS.txt). Each compressed trail stores poses, both base and hand joint states/efforts, object contacts, score, actions, and events. Recreate them from this source:

    mkdir -p downloads/recordings
    GAME2SIM_CAPTURE_DIR="$PWD/downloads/recordings" \
      python ../../skills/game2sim/scripts/run_trials.py . --replay --only win
    python tools/replay_media.py --condition win --seed 41 --mode compact \
      --video downloads/factorio-dingo-win-41.mp4 \
      --trajectory downloads/factorio-dingo-rendered-win-41.jsonl.gz

Replay panels are directly decoded from the camera input, with physical time and playback rate. Fixed embodiment media remain in its [original archives](../factorio-belt-budget/ASSETS.md).
