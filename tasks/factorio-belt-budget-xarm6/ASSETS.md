# Assets

| File or folder | Source, authorship | License / changes |
|---|---|---|
| `env/visuals.py`, `env/models/`, `env/materials/`, fixture URDFs | Original authored geometry, stencil labels, seeded concrete/brushed metal, procedural ore/coal meshes and the mechanical hatch/drawer/selector | Apache-2.0 task assets; no commercial game artwork, code, models, maps or audio |
| Actual xArm6 arm | PyBullet 3.2.7 `pybullet_data/xarm/xarm6_robot.urdf` and referenced native meshes, [manufacturer source](https://github.com/xarm-developer/xarm_ros) | Original dependency / upstream BSD-3-Clause; not copied into task directory |
| Actual Franka Hand | PyBullet 3.2.7 `pybullet_data/franka_panda` native hand and finger meshes/URDF, [source](https://github.com/bulletphysics/bullet3/tree/master/examples/pybullet/gym/pybullet_data/franka_panda) | Apache-2.0; [dependency hashes](model-provenance/franka-panda-pybullet3.2.7.sha256) and [license](model-provenance/FRANKA-PANDA-LICENSE.txt) |
| `env/arm_mount.py` | Actual source arm and native hand joined with original 30 mm physical cylinder adapter | Apache-2.0 new task code, source meshes unchanged |
| `env/xarm_inertia.py` | Deterministic closest-tensor correction to invalid source inertias, retaining masses, center of mass, joints and all meshes | Apache-2.0; simulation-parameter repair not experimentally calibrated |
| `results/`, current release assets | Native official runner CSV, event traces, full genuine winning records and native-rendered images/video | Apache-2.0 original produced evidence; exact runtime/digest in manifest |

Robot specification reference: [UFACTORY xArm series](https://www.ufactory.cc/products/ufactory-xarm-series). Source-game mechanical facts and scope: [Factorio official game content](https://factorio.com/game/content), [crafting](https://wiki.factorio.com/Crafting), [stone furnace](https://wiki.factorio.com/Stone_furnace), [iron gear wheel](https://wiki.factorio.com/Iron_gear_wheel), [transport belt](https://wiki.factorio.com/Transport_belt). Factorio is a trademark of Wube Software. The physical hatch/drawer/press represent its opening inventory, collecting output and choosing recipes; these original physical objects are not claimed to appear in the source game.

The final exact downloads are linked in README.md, including the SHA-256 manifest. This task requires no external game files, account or network after dependency installation.
