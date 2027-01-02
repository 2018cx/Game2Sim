# Asset provenance · PAL Robotics TIAGo

Native upstream [Menagerie TIAGo](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/pal_tiago) model and meshes are downloaded at the stated pin, Apache-2.0. Original arm links, inertias, joint ranges and native arm/gripper force limits are retained. Planar chassis command is a force-limited simulation abstraction of the named wheeled platform; no real hardware claim. Retail scene textures and props are authored, same staged scene as both other robot models. No proprietary game asset.

The published `tiago.xml` model uses a single nonconvex visual STL per finger as a convex contact mesh (upstream derivation explains that original URDF collision elements were removed). Our opt-in native collision adapter uses the exact original 1,431 STL triangles, splits at native z=−145mm and−125mm, and creates one MuJoCo convex collision mesh for each distal, transition and proximal slice. Vertices are original triangle vertices or plane/edge intersections (1nm coordinate deduplication). No material or geometry extension, pad enlargement, hidden weld or pose attachment is introduced. The original STL remains the normal visible surface; all three collision slices retain physical contacts with the existing finger link and unchanged native joint/actuator constraints. Friction 1.1 / .006 / .001 represents the same authored clean rubber contact treatment used in other grippers. [Source geometry audit](evidence/tiago-finger-collision-decomposition.json) reports exact source-derived bounds. A separate native view and contact trace demonstrate the resulting actual grasp; source meshes are redistributed only under the upstream Apache-2.0 license.


## Native evidence archive

| Runtime download | Source | License / contents |
|---|---|---|
| `downloads/recordings/` | [Immutable native recording ZIP](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-tiago-recordings.zip) (SHA-256 `2cac3bb65904a9bb14d0ba457c72543b54c69eef969a3f96bc72be772d5da6aa`) | Original task-generated state, contacts, controls and events; Apache-2.0. No game art or private data. |
| Reviewer media | [Native exact-source video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-20270102/market-tiago-win.mp4) and same-tag frame manifests and stills | Original task simulation output; Apache-2.0. Native robot meshes are obtained separately from the pinned upstream sources above under their original licenses. |

Download the ZIP and extract it directly into `downloads/` to restore its `recordings/` paths. The member SHA-256 manifest is in [evidence/current-exact-summary.json](evidence/current-exact-summary.json).
