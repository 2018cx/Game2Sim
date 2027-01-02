# Asset provenance

- Shop geometry, synthetic textures, visual signage, props and materials are identical to the [Stretch 3 scene](../supermarket-simulator-rush-shelf-recovery/ASSETS.md). The task does not ship proprietary game meshes, logos, audio or screenshots. The [store page](https://store.steampowered.com/app/2670630/Supermarket_Simulator/) and [official Restockers Update](https://store.steampowered.com/news/app/2670630/view/4149576298034368620) document the adapted game mechanisms; neither is a code or asset dependency.
- [Stanford TidyBot 3D model](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot) is fetched at the stated revision and carries an [MIT license](https://github.com/google-deepmind/mujoco_menagerie/blob/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot/LICENSE). The native chassis, Kinova links, their inertias, joints and collision meshes are used. The original Robotiq hand is not instantiated in this folder.
- [LEAP Hand 3D model](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/leap_hand) is fetched separately at the same revision and carries an [MIT license](https://github.com/google-deepmind/mujoco_menagerie/blob/75baad4273c9baa79bbafd158a96098831a96b3a/leap_hand/LICENSE). The model includes the distal shapes, 16 independent serial joints and its upstream collision filtering for internal fingers.
- Published [Mink mobile Kinova/LEAP example](https://github.com/kevinzakka/mink/blob/3c915fb04c0fcaca32887fedf2709b41171714d9/examples/mobile_kinova_leap.py) documents this integration and the attachment transform. No Mink code or mesh is redistributed. The combined simulation is not represented as an off-the-shelf bundle.


## Native evidence archive

| Runtime download | Source | License / contents |
|---|---|---|
| `downloads/recordings/` | [Immutable native recording ZIP](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-leap-recordings.zip) (SHA-256 `23ce0713ab84e850f88fa8fe13f1f79e9fb41c6cfc35af5a7ac1ab8ee21598b6`) | Original task-generated state, contacts, controls and events; Apache-2.0. No game art or private data. |
| Reviewer media | [Native exact-source video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-leap-win.mp4) and same-tag frame manifests and stills | Original task simulation output; Apache-2.0. Native robot meshes are obtained separately from the pinned upstream sources above under their original licenses. |

Download the ZIP and extract it directly into `downloads/` to restore its `recordings/` paths. The member SHA-256 manifest is in [evidence/current-exact-summary.json](evidence/current-exact-summary.json).
