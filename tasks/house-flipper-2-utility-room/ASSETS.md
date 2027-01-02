# Asset provenance and licenses

| File or folder | Source | License / changes |
|---|---|---|
| env/materials | Original generated surface and tool textures | Apache-2.0; no copied game assets. |
| env/flexible-face.obj | Original generated triangular deformable tool mesh | Apache-2.0; custom mass-spring/bending deformable skin with physical Bullet particle contacts. |
| env/context_detail.py | Original procedural architectural finish, storage and utility context | Apache-2.0. |
| evidence | Native camera samples from actual simulation and exact runtime | Apache-2.0. |
| recordings | Native integration-state streams for this task | Apache-2.0; external immutable archive. |
| Franka Panda | Pinned PyBullet 3.2.7 packaged panda URDF, meshes and LICENSE.txt ([upstream](https://github.com/bulletphysics/bullet3/tree/master/examples/pybullet/gym/pybullet_data/franka_panda)) | Apache-2.0; unchanged assets downloaded from package, not copied into this task. |
| Simulation runtime | PyBullet 3.2.7, NumPy and Pillow pinned in requirements | Runtime upstream license. |
