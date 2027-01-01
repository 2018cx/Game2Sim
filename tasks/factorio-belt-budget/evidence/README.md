# Physical replay evidence

- Published previous-revision media: [Win plan, seed 41](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-win-41.mp4): two plates kept, four belts physically shipped.
- Published previous-revision media: [Losing plan, seed 41](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-lose-41.mp4): all six plates converted to gears, no iron plates left for the belt recipe.
- Published previous-revision evidence: [Compressed full-state captures](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-recordings.tar.gz) and [manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-manifest.json): sixteen exact winning traces from the official trials and one additional loss trace, recorded at 20 Hz plus relevant event boundaries. Each record gives action, joint position/speed/force, material poses/velocities, contact points/forces, held parts, recipe/delivery events, public and benchmark score and physical camera transforms.
- Still images: [whole scene](whole-scene.png), [handled objects](objects-closeup.png), [robot working](robot-working.png), [exact wrist observation](robot-camera.png), [exact fixed overview observation](model-overview.png), [high-resolution presentation overview](overview.png). The native-images tool regenerates these directly from simulation. Actual TinyRenderer views, not render mockups.
- The revised replay compositor decodes exactly the two model-facing JPEG observations at each displayed timestamp. It keeps the API aspect ratio and places the HUD outside both images. No external gameplay clips, images or music.

From the task folder, `python tools/replay_media.py --condition win --seed 41 --video replay.mp4 --trajectory replay.jsonl.gz` regenerates local evidence; FFmpeg must be available on PATH.

Actual unique products emerging at the recipe trays: [plate](product-plate.png), [gear](product-gear.png), [belt](product-belt.png). These are native images captured at their creation during the full winning replay.

Carriers are real rigid bodies with the same cylindrical contact fixture. Machine internals are not simulated: settled input contacts start a timed recipe; on completion, the simulation adds a new physical output body at the unobstructed output pad.
