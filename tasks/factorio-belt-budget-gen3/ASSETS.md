# Native Kinova Gen3 provenance

The source is the seven-axis Kinova Gen3 arm in [Stanford TidyBot, pinned Menagerie commit 75baad4](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot), MIT. The deterministic translator preserves source transforms, collision/visual meshes and inertia and mounts a native Franka Hand via a documented 30 mm fixed adapter. Continuous axes are bounded to ±2π for this benchmark.

Actual Bullet 3.2.7 native link poses were compared against independent source XML homogeneous-chain FK for 12 configurations × 7 links (worst position 5.8017e-8 m; rotation-matrix Frobenius 4.4403e-7). Native arm/fixed/hand/finger/TCP indices verified (7 revolute 0–6, fixed adapter/hand 7–8, fingers 9–10/TCP 11). This is static FK, not cross-simulator dynamics parity.

The active motor force and generated URDF effort are limited to 39 Nm (J1–4) / 9 Nm (J5–7), the [OEM Vision V12 ROS URDF](https://github.com/Kinovarobotics/ros_kortex/blob/noetic-devel/kortex_description/arms/gen3/7dof/urdf/GEN3-7DOF-VISION_ARM_URDF_V12.urdf) envelope. A 1.10 rad/s command and 1.20 rad/s native speed cap are below 1.3963 / 1.2218 rad/s OEM URDF values. The [Gen3 R07 guide, p.20](https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=26) separately lists 54/34 Nm actuator peaks; fault thresholds are not motor ratings. The attached [Franka Hand, page 164](https://download.franka.de/Product-Manual-Franka-Emika-Robot_EN_10_2021.pdf#page=164) specifies 50 mm/s per finger. The simulator uses 0.044 m/s finger commands, and physically supports 0.049 articulation-wide joint-speed limiting close to exposed fixture contacts. Not hardware certification.

## Asset table

| File or folder | Origin and modifications | License |
|---|---|---|
| env/models/ | Original authored mineral and ore/coal carrier meshes, MTL and color palette; not commercial game assets. | Apache-2.0 |
| env/materials/ | Original authored concrete and brushed-metal procedural textures; no source-game textures. | Apache-2.0 |
| env/source/gen3/ | Original pinned Stanford TidyBot Kinova Gen3 STL native arm mesh assets, unchanged source SHA documented in env/source/robot_assets.json. | MIT, preserved env/source/LICENSE |
| env/source/tidybot.xml | Original pinned Menagerie TidyBot source; native Gen3 arm extracted by deterministic build_gen3.py preserving transforms/mesh/inertia. | MIT, preserved env/source/LICENSE |
| env/build_gen3.py, env/panda.py | Original converter, physical flange adapter and native control code; genuine installed pinned PyBullet Franka Hand assets are loaded from dependency, not redistributed. | Apache-2.0 for original code; native dependency asset license from pinned PyBullet package |
| env/mechanisms/, env/selector.urdf, env/visuals.py | Original authored shared physical fixtures, scene and visual context. | Apache-2.0 |

## Complete-level additions

- `env/conveyor.urdf`: original fixed frame and seven actual native 120g revolute rollers; authored task asset, Apache-2.0.
- `env/materials/terrain.png`, `terrain-floor.obj`: original seeded UV-mapped rocky soil and exact coincident flat native support; authored task assets, Apache-2.0. No source-game artwork, textures, logo, video, map, code or audio.
- Current exact native media and trial results must be linked only after immutable verification; earlier first-belt archives are historical, not current full-level evidence.

| File or folder | What it is | License |
|---|---|---|
| evidence/, results/self-check/ | Original native simulation images and independently generated compact physical self-check evidence; previous revisions labelled historical. | Apache-2.0 |
