# Tasks

All levels of Game2Sim live here. Every accepted task has its own folder, named after its game and the part it covers, such as `powerwash-simulator-panel`.

| Task | From | What it tests | Robot | Simulator | Films |
|---|---|---|---|---|---|
| [`repo-arctic-station`](repo-arctic-station) | R.E.P.O. | Awareness of others: cross a hall behind the back of a golem | Wheeled, gripper | Isaac Lab | [Win](https://primorlee.github.io/Game2Sim/film/arctic-win.mp4), [loss](https://primorlee.github.io/Game2Sim/film/arctic-lose.mp4) |

A folder holds the code, the settings, the rules, the plans, the tests, and the results. Files over 10 MB stay in a dataset, and `ASSETS.md` has the command that downloads them. See [large files](../CONTRIBUTING.md#large-files).

To add one, follow the [guide](../CONTRIBUTING.md), and look at the task above to see where it leads. Run this from the root of the repository to create the folder:

```bash
python skills/game2sim/scripts/new_task.py powerwash-simulator-panel
```
