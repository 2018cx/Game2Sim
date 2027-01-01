# Physical replay evidence

- [Win plan, seed 41](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/f0f394f29aeaf35a7498c00809889719099a5570/factorio-win-41.mp4): two plates kept, four belts physically shipped.
- [Losing plan, seed 41](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/f0f394f29aeaf35a7498c00809889719099a5570/factorio-lose-41.mp4): all six plates converted to gears, no iron plates left for the belt recipe.
- [Compressed full-state captures](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/f0f394f29aeaf35a7498c00809889719099a5570/factorio-recordings.tar.gz) and [manifest](https://huggingface.co/datasets/daodandaodan/game2sim-robot-task-media/resolve/f0f394f29aeaf35a7498c00809889719099a5570/factorio-manifest.json): sixteen exact winning traces from the official trials and one additional loss trace, recorded at 20 Hz plus relevant event boundaries. Each record gives action, joint position/speed/force, material poses/velocities, contact points/forces, held parts, recipe/delivery events, public and benchmark score and physical camera transforms.
- Still images: [robot-area overview](overview.png), [wrist over ore rack](wrist.png), [oblique work-cell](shop.png), [physical selector press](selector.png). Actual TinyRenderer views, not render mockups.
- The clips use the actual replay and camera views with a HUD and labels; no external gameplay clips, images or music.

From the task folder, `python tools/replay_media.py --condition win --seed 41 --video replay.mp4 --trajectory replay.jsonl.gz` regenerates local evidence; FFmpeg must be available on PATH.
