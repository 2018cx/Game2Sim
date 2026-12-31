# Notes

For the next person or assistant who works on this folder.

## The brief

This level was built before the Skill had a brief. In one page, it would have said:

- **Part of the game.** One round of R.E.P.O. on its arctic map: collect valuables, fill the docks, and get back to the truck.
- **What makes it hard.** One of the two docks lies behind the largest hall, and a golem walks its rounds there. A player has to know where it looks before entering.
- **Rules.** Damage, quotas, and docks follow the game. The golem is our own. [RULES.md](RULES.md) has every number and its source.
- **Robot.** A wheeled base with one arm and a gripper. All the work is driving, holding, pushing, and pressing, so it needs no legs and no fingers that move one by one.
- **Should win:** wait until the golem looks away, then cross behind its back.
- **Should lose:** the same work, as if there were no golem.
- **Shortcut:** put enough for both docks onto the near one, and stay out of the hall.

It is the first level to be published, because one decision separates winning from losing.

## Measurements of the robot

The times are medians over the 16 winning trials, with the shortest and the longest in brackets.

| Measure | Value | Compared with |
|---|---|---|
| Grip | Each finger presses with 40 N, and the friction of its pad is set to 2.0. Two fingers hold 160 N. The hand allows 70 N, but then the fingers sink into thin handles | The heaviest things for the hand weigh 3 kg, which is 29 N |
| Push | The base pushes with up to 150 N in each direction | The cryo pod weighs 30 kg and rolls on four casters. At 0.5 m/s that takes about 12 N |
| Reach | The lift moves the arm up by 0.30 m | Goods stand between the floor and 0.90 m. The winning plan takes them from the floor and from 0.52, 0.60, and 0.80 m, and the shortcut also from 0.75 to 0.90 m |
| Grip width | 80 mm | The widest grasp is 69 mm, on coffee cups and hard disks |
| Width | The base is 0.50 m wide, and the cryo pod 0.64 m | Every doorway is 1.30 m wide |
| Speed | The plans drive at 0.70 m/s alone, at 0.55 m/s with the cart, and at 0.65 m/s with the cart through the hall. The base can do 0.8 m/s | The golem walks at 0.45 m/s and chases at 0.55 m/s |
| Time for one grasp | 9 s (7 to 11) | |
| Time to put a thing into the cart | 9 s (7 to 14) | |
| Time to press a button | 7 s (3 to 7) | |
| Time to cross the hall with the cart | 41 s | One round of the golem takes 87 s. The winning plan finds 2 to 3 s in each round in which it may start |
| Time to push the cryo pod to Dock A | 81 s (78 to 89) | The limit for the whole round is 3,600 s |

## Done

- The level, its rules, three plans, and the recorder
- 16 seeds, which change where on its round the golem begins and how much a knock costs
- The three checks with 64 trials, see the [README](README.md#results)
- Tests of the rules, a test that the two recordings in `results/games` say the same as the trial table, and a test that every surface is downloaded
- Films of one win and one loss

## Open

- Nobody has compared this level with the original game yet. With a copy of the game, one can time the countdown of an extraction point and see what a fall costs.
- No model and no learned policy has played it. The server in `env/haul/server.py` is ready for that.
- There is one layout. The next step is to let the seed choose the rooms and the goods, see [scaling](../../skills/game2sim/references/scaling.md).

## Failed, and why

- **A losing plan that was bad at everything.** At first, two clumsy scripts were meant to lose. They lost all of their 20 rounds, but they also bumped into things, so nobody could say whether the golem beat them. The losing plan of today does the same work as the winning one and ignores only the golem.
- **A slow cart.** By the forecast of the winning plan, a cart at 0.5 m/s never gets through the hall unseen. At 0.65 m/s, there are 2.2 s in each round in which it may start. The tools for a model push it at 0.55 m/s, which leaves 2 s at most. Run `python -m haul.places.station_round` in `env/` to see these numbers.
- **Trials that all said `crashed`.** NumPy numbers went into the recording as `3.0` where the report wanted `3`. All games had been fine. Play one trial and look at its row in the table before you start all of them.
- **Trials that took hours.** A dozen games shared two processor cores. With three to five cores for each game, all 64 were done in a quarter of an hour.
- **Isaac Sim crashed while it took pictures.** This happened with NVIDIA driver 590 and later. Driver 580 works. The trials take no pictures, so they do not need a graphics card.
- **Six kinds of goods that were as tough as all others.** In the game they are not. A second reader, also an AI, found it by comparing every rule with the page it comes from. We changed the code and played all 64 trials again. Let somebody else read your `RULES.md` before you play yours.
- **Scanned models in plain gray.** We removed what looked unused from the list of surfaces. The pictures of all scanned models went with it, because the code puts their names together while it runs. No trial noticed, since the games stayed the same. After a cleanup, compare new pictures with old ones. A test looks at the list now.
- **Wrong numbers in the film.** The load of the cart was counted twice when the cart stood on a dock. Compare the numbers in your film with the trial table before you publish it.
