<h2 align="center">Game2Sim: Scaling Long-Horizon Environments for Robot-Use Agents</h2>

<p align="center">
  Wenzhen Li<sup>1,*</sup> · Haojian Huang<sup>2,3,*</sup>
</p>

<p align="center">
  <sup>1</sup>University of Macau · <sup>2</sup>The Hong Kong University of Science and Technology (Guangzhou) · <sup>3</sup>The University of Hong Kong
  <br>
  <sup>*</sup>Equal contribution
</p>

<p align="center">
  <a href="https://primorlee.github.io/Game2Sim/"><b>Project Page</b></a> ·
  <a href="skills/game2sim/SKILL.md"><b>Skill</b></a> ·
  <a href="CATALOG.md"><b>53 Games</b></a> ·
  <a href="CONTRIBUTING.md"><b>Contribute</b></a> ·
  <b>Paper</b> (coming soon)
</p>

<p align="center">
  <a href="https://primorlee.github.io/Game2Sim/"><img src="https://primorlee.github.io/Game2Sim/card.jpg" width="100%" alt="Screenshots of video games on the left, a robot pushing a piano in a simulator on the right"></a>
</p>

Robot-use agents need long tasks in many different worlds, and video games already have them. Game2Sim turns one game after another into a simulation environment. The game sets the task, and a robot has to do the work in a physics simulator. We sort 53 games by the main skill they test, describe six steps from a game to a benchmark, and work through a first example with ten levels adapted from R.E.P.O.

## One game gives many environments

Each game brings its own goals and rules, and its levels add new difficulties. A random seed then lays out a new house. These are some of the houses for the fifth level of R.E.P.O. On the [project page](https://primorlee.github.io/Game2Sim/#scale) you can look at 800 of them and follow a run of 258 tool calls from start to end.

<p align="center">
  <a href="https://primorlee.github.io/Game2Sim/#scale"><img src="https://primorlee.github.io/Game2Sim/media/v4-wall.webp" width="100%" alt="Dozens of house plans seen from above, each with its own rooms and furniture"></a>
</p>

## Open call for contributors and co-authors

**Turn your favorite video game into a robotics benchmark.**

We invite researchers and developers worldwide to contribute new embodied simulation benchmarks to Game2Sim. Contributors whose work makes a substantial contribution to the paper will be considered for co-authorship. The [authorship policy](AUTHORSHIP.md) says what counts and how we decide.

One game is built and two are next. The other 50 are waiting in the [catalog](CATALOG.md).

1. **Claim.** Pick a game, or bring your own, and [propose the one part of it](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md) that you want to build.
2. **Build.** Start once we confirm the scope. The Skill leads you and your AI assistant from the rules of the game to a tested task.
3. **Review.** One reviewer reruns your code. Another checks what the task measures. Both follow the [review criteria](REVIEW.md).
4. **Merge.** The task joins the repository with your names on it, and its authors are considered for the next version of the paper.

New to this? Take one of the [two starter ideas](STARTER_IDEAS.md).

## Use the Game2Sim Skill

The Skill works with Claude Code, Codex, and other assistants that read `SKILL.md` files. It fits any game mechanic, any robot, and any physics simulator. Get the repository and start your assistant in it:

```bash
git clone https://github.com/primorLee/Game2Sim.git
cd Game2Sim
```

Then say what you want to build:

> Use the Game2Sim skill to turn **the timed loading of parcels** in **Moving Out 2** into a robot task in **Isaac Lab**.

It takes you through eight steps: the rules, the robot, the physical actions, an original scene, the scoring, the plans that should win and lose, the tests, and the pull request. It stops three times to ask you. Then it helps you grow one level into many, with new layouts from random seeds and new levels with their own difficulties.

To use it in another project, copy the folder `skills/game2sim` to `.claude/skills/` for Claude Code or to `.agents/skills/` for Codex.

You can see what a finished folder looks like without any simulator. The [worked example](examples/parcels-toy) runs in seconds with Python alone:

```bash
python skills/game2sim/scripts/run_trials.py examples/parcels-toy --again
python skills/game2sim/scripts/check_task.py examples/parcels-toy
```

## What is in the repository

| | |
|---|---|
| [`skills/game2sim/`](skills/game2sim) | The Skill, with its reference pages, scripts, and the template of a task folder |
| [`tasks/`](tasks) | Accepted tasks. The first ones are on their way |
| [`examples/parcels-toy/`](examples/parcels-toy) | A small worked example without a simulator |
| [`CATALOG.md`](CATALOG.md) | 53 games, the ability each one tests, the robot we suggest, and who is working on it |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | From the claim to the pull request |
| [`AUTHORSHIP.md`](AUTHORSHIP.md) | Credit and authorship |
| [`REVIEW.md`](REVIEW.md) | What the two reviewers check |

The code of the ten R.E.P.O. levels is not in the repository yet. It will go into `examples/repo/`.

## Citation

```bibtex
@misc{li2026game2sim,
  title  = {Game2Sim: Scaling Long-Horizon Environments for Robot-Use Agents},
  author = {Li, Wenzhen and Huang, Haojian},
  year   = {2026},
  month  = dec,
  note   = {Technical report},
  url    = {https://primorlee.github.io/Game2Sim/}
}
```

Game images and icons belong to their rights holders and are shown to identify the games. Game2Sim is not affiliated with them. Tasks in this repository use original scenes and contain no files of the games.
