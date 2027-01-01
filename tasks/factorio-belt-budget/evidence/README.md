# Physical replay evidence

- [Win plan, seed 41](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-win-41.mp4): two plates kept, four belts physically shipped.
- [Losing plan, seed 41](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-lose-41.mp4): all six plates converted to gears, no iron plates left for the belt recipe.
- [Compressed full-state captures](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-recordings.tar.gz) and [manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-manifest.json): sixteen exact winning traces from the official trials and one additional loss trace, recorded at 20 Hz plus relevant event boundaries. Each record gives action, joint position/speed/force, material poses/velocities, contact points/forces, held parts, recipe/delivery events, public and benchmark score and physical camera transforms.
- Still images: [whole scene](whole-scene.png), [handled objects](objects-closeup.png), [robot working](robot-working.png), [actual model-facing camera](robot-camera.png), [overview](overview.png). The native-images tool regenerates these directly from simulation. Actual TinyRenderer views, not render mockups.
- The clips use the actual replay and camera views with a HUD and labels; no external gameplay clips, images or music.

From the task folder, `python tools/replay_media.py --condition win --seed 41 --video replay.mp4 --trajectory replay.jsonl.gz` regenerates local evidence; FFmpeg must be available on PATH.

Actual unique products emerging at the recipe trays: [plate](product-plate.png), [gear](product-gear.png), [belt](product-belt.png). These are native images captured at their creation during the full winning replay.
