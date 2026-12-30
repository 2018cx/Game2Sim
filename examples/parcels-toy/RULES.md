# Rules of the worked example

A mover brings two parcels to a loading area before the time is up. The hard part is the clock, so the way they take matters. This example was made up to show the files. A real task names its game here and links a source for every rule.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `placed` | A parcel lies in the loading area, let go of and slower than 0.05 m/s, for 0.5 s | The score goes up by one | none | own choice | 0.5 s | A parcel that only passes through must not count |
| `taken away` | A placed parcel leaves the area | The score goes down by one | none | own choice | none | |
| `deadline` | The clock reaches the time limit | The level ends | none | measured | 38 s | The slowest win takes 34.2 s and the fastest loss 40.8 s over seeds 16 to 159 with the clock off. 38 s lies in between. The results use seeds 0 to 15, which had no part in this choice |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| none | | There is no game behind this example |

## Scoring, start, and end

- Score of the game: parcels in the loading area, 0 to 2
- Benchmark score: none
- Start of a level: the mover stands at the origin, and the seed places both parcels
- The level is completed when: both parcels are placed
- The level is lost when: the time is up
- Time limit: added for this example

## Other characters

None.

## What the player cannot do

Nothing in this example. A real task lists what stays forbidden for the robot, although physics would allow it.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning, `short_way` | Straight to the loading area | no game | 0 |
| Losing, `long_way` | Around the corner | no game | 0 |
| Shortcut, `drive_through` | Crosses the area without stopping | no game | 0 |

## Not found, or sources disagree

Nothing.
