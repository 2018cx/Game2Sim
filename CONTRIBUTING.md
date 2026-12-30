# Submit one task

The [Game2Sim Skill](skills/game2sim/SKILL.md) leads you and your AI assistant through everything below.

## 1. Claim one interaction

Check the [catalog](CATALOG.md) and the [open issues](https://github.com/primorLee/Game2Sim/issues). Then open an issue with [**Propose a task**](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md). Propose one interaction that can be tested, the evidence for its original rule, the robot, and a way to fail.

An accepted scope covers one interaction. Other teams can propose different questions about the same game. A maintainer records the scope, the lead, the date, and the next milestone in the issue and labels it `claimed`. Wait for that before you invest in a full implementation. If a claimed issue has no update for two weeks, we ask the lead and then open it to others again.

## 2. Make a small task that runs

Use a directory named `tasks/<task-id>/`. The ID is the catalog ID and the part you build, such as `powerwash-simulator-panel`. Include the files below, with working commands for your simulator. The script `skills/game2sim/scripts/new_task.py` creates all of them.

| File or folder | Contents |
|---|---|
| `README.md` | The completed [task card](skills/game2sim/assets/task/README.md), with the commands to install, reset, and evaluate |
| `RULES.md` | Every rule with its original number, its source, your number, and the reason for any change |
| `env/` | Environment code, configuration, and pinned dependencies |
| `policies/` | Demonstration scripts and the controls that apply |
| `tests/` | Checks for reset, score, success, prohibited actions, and termination |
| `results/` | Trial records, references to logs, and a link to a short demo |
| `ASSETS.md` | Origin, license, changes, and download instructions for every asset |

Record one row per trial in `results/trials.csv`. State the units, and keep the score of the game apart from any benchmark score you add. Keep credentials, proprietary binaries, and private data out of the repository.

## 3. Validate

Reproduce a success and inspect an attempt at a shortcut. To compare two strategies, keep the robot controller and the initial conditions fixed and vary one decision. Then remove the tested rule and replay the same seeds, when that makes sense. For basic manipulation, explain why a comparison or a removal does not apply. A timeout must be told apart from a loss under the rules of the game.

An AI assistant can help with the implementation, the tests, and the documentation. The team must own the research question, justify every change to the rules, and check the evidence. Record the human hours, the steps that needed help, the attempts that failed, and any direct help from the core team.

## 4. Request a review

Open a draft pull request against `main` as soon as a reviewer can reset your environment, and link the proposal. Read the [review criteria](REVIEW.md). After any material change, record a new commit and rerun the checks it affects. Keep a small set of logs that can be inspected, and point to a fixed download for large files. Read the [authorship policy](AUTHORSHIP.md) before your task goes into a release.
