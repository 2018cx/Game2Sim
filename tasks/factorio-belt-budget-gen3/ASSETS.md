# Fallback named Kinova Gen3 (design only, no trials)
Actual arm source: https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot , MIT; preserved source XML/mesh SHA and LICENSE. This already runs natively as part of Stanford TidyBot in exact Ghost work. Here static conservative translator extracts the genuine 7-joint Kinova Gen3 arm (joint origins, native body orientations, source collision and visual STL, center-of-mass/inertia rotations), mounts a documented physical 30mm adapter at original source Robotiq flange and identical real Franka Hand from pinned PyBullet. Continuous axes have a declared ±2π operational window, other source limits preserved; proposed caps 60/25Nm and 1.2rad/s are conservative **control caps**, not manufacturer continuous ratings. Manufacturer Kinova Gen3 R07 user guide and official product provide arm model data; source Ghost README documents genuine source 105/52Nm safety thresholds. This is not a generic arm renaming.

Must validate independent FK parity against source MuJoCo for several legal configurations before any physical claims, check mass, physical collision/mesh and native joint/hand indices (7 revolute 0–6, fixed adapter/hand 7–8, fingers9–10/TCP11), exact same fixture/rules, use native physical contact and real camera, fully rerun all controls. Original model's vendor nominal reach 902mm vs KUKA iiwa7 R800 nominal800mm suggests more margin but not proof. No actual Gen3 URDF instantiation, FK parity, physical test, score or title equivalence has been performed.

## Verified translation checkpoint
An actual Bullet 3.2.7 native DIRECT load and 12 configurations × 7 links were compared against independent source XML homogeneous-chain FK (verify_fk.py / fk-proof.json). All actual link poses matched (worst position 5.8017e-8m; rotation-matrix Frobenius 4.4403e-7). Native arm/fixed/hand/finger/TCP indices verified exactly. This supersedes only the earlier design-only load statement; no native MuJoCo dynamics parity, task reachability or physical task results yet.

## Asset table

| File or folder | Origin and modifications | License |
|---|---|---|
| env/models/ | Original authored mineral and ore/coal carrier meshes, MTL and color palette; not commercial game assets. | Apache-2.0 |
| env/materials/ | Original authored concrete and brushed-metal procedural textures; no source-game textures. | Apache-2.0 |
| env/source/gen3/ | Original pinned Stanford TidyBot Kinova Gen3 STL native arm mesh assets, unchanged source SHA documented in env/source/robot_assets.json. | MIT, preserved env/source/LICENSE |
| env/source/tidybot.xml | Original pinned Menagerie TidyBot source; native Gen3 arm extracted by deterministic build_gen3.py preserving transforms/mesh/inertia. | MIT, preserved env/source/LICENSE |
| env/build_gen3.py, env/panda.py | Original converter, physical flange adapter and native control code; genuine installed pinned PyBullet Franka Hand assets are loaded from dependency, not redistributed. | Apache-2.0 for original code; native dependency asset license from pinned PyBullet package |
| env/mechanisms/, env/selector.urdf, env/visuals.py | Original authored shared physical fixtures, scene and visual context. | Apache-2.0 |
