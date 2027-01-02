# Assets and license
| File | Source | License | Changes |
|---|---|---|---|
| Named native arm | [KUKA LBR iiwa7 R800 manufacturer specifications](https://my.kuka.com/s/product/lbr-iiwa-7-r800/01t58000002hnkvAAA?language=en_US); pinned [PyBullet 3.2.7](https://pypi.org/project/pybullet/3.2.7/) model at `kuka_iiwa/model.urdf`, [Bullet native data](https://github.com/bulletphysics/bullet3/tree/master/examples/pybullet/gym/pybullet_data) | BSD-3-Clause, embedded in original shipped URDF; Robert Krug & Todor Stoyanov/AASS Research Center copyright | None to mass, inertial origin, native kinematics, or collision geometry. |
| Franka Hand | Pinned `franka_panda/panda.urdf`, native meshes, source license | Apache-2.0 | Native hand mounted with authored 30 mm physical inertial metal adapter; arm and hand are named real models. |
| env/ | Original procedural engine-bay scene from the same task/base source; independently generated mechanical objects and visual materials. | Apache-2.0 | Native new arm controller and fixed-base mount; same game layout, scene, seed draws, rules, scoring and parts. No copied game media or assets. |
| evidence/ | Actual native simulator images and receipts. | Original content Apache-2.0; third-party model attribution retained | Native views from actual robot physics. |
| results/ | Actual native simulator scenes and trials. | Original content Apache-2.0; third-party model attribution retained | Recorded from actual corresponding model physics. |
Full SHA-256 pins for the installed source URDFs, referenced mesh files and Hand license: [ROBOT_ASSETS.json](ROBOT_ASSETS.json). No robot mesh, game texture or source-game code is redistributed in this task.
