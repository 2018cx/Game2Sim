# Step 3: Physical actions and events

Numbers marked with † come from our first example, R.E.P.O., with a wheeled robot, one arm, and a two-finger gripper in Isaac Lab. Take them as a start and measure your own.

## From a button to an action

| In the game | The robot | Event | Detector |
|---|---|---|---|
| Pick up, carry, put down | Grips, lifts, drives, lowers until it feels contact, opens | picked up, placed | `Held`: touching the gripper and off its support. `Held`: inside the area, let go, and at rest |
| Mine, chop, hammer | Swings a tool held in the hand | blow | `Strikes`: the head of the tool meets the target fast enough, then comes off |
| Wash, paint, wipe, mow | Sweeps a nozzle, brush, or cloth | cell done | `Coverage`, with a ray test that nothing stands in between |
| Press, pull, turn | Moves a button, lever, valve, or door | on, open, shut | `Held` on the position of the joint |
| Put together, plug in, lay a pattern | Lines up and pushes in | joined | `Held` on the error in position and angle |
| Cook, charge, wait | Puts it there and takes it out in time | done, burned | `tick()` in the rules, while the object lies there |
| Pour, scoop | Tilts, shakes | filled | Count of the particles inside the target |
| Move something heavy | Pushes it on casters, uses a cart | delivered | As for placed |
| Sneak, hide | Stays out of sight, moves gently | seen, heard | `seen()`, and one radius for each class of noise |
| Climb, balance | Moves its whole body | arrived, fallen | `inside()` for the body, height of the torso |
| Hold for a partner | One robot holds while the other works | both at once | Two `Held` that are on at the same time |

The detectors are in `env/detect.py` with tests. `Held` fires once any condition has been true for a set time. They follow one object each and need no simulator.

## What physics cannot do

Some events have no physics: a recipe turns planks into a table, a broken block leaves a small cube, a customer appears. Let the rules cause them, and list them in the README under what is simplified. Create all bodies before the start and park them out of view. Adding or deleting bodies in a running simulation breaks many simulators.

## Detectors you can trust

- Read them after every step of physics. A blow is over before the next control step.
- Measure a hit by the change of speed, as `Hits` does, or by force times time. The peak force depends on the size of the time step.
- Let every condition hold for a moment before it counts, and end only after a moment without it.
- Count a hit against the robot only if the robot caused it: the object is in the hand, or was a moment ago, or the robot or its load touches it. Objects that roll or hop by themselves cost nothing.
- If a small error in position is punished, show the limit in the scene, and make the tolerance larger than the robot's own error when it places something.
- Test each detector with a case that must fire and one that must not, such as an object that only passes through the target.

## A grip that holds

- **Test it while driving.** Lift each object, drive six routes with turns, stop hard four times, and put it back. An object that stays in the hand at rest can still slide out on the way.
- **Raise the friction of the finger pads before the force.** Too much force pushes the fingers into thin handles. Our first example uses 40 N per finger and a friction coefficient of 2.0†. [ManiSkill](https://github.com/haosulab/ManiSkill/blob/main/mani_skill/agents/robots/panda/panda.py) and [robosuite](https://github.com/ARISE-Initiative/robosuite/blob/master/robosuite/models/assets/grippers/panda_gripper.xml) also use 2.0 for the pads of the Franka gripper.
- **Give every object two flat, parallel places to grip**, about as long as the finger pads. A round or flared shape is held at two points and swings like a pendulum.
- **Never let the commanded speed jump while something is in the hand.** Every movement starts from the current speed and brakes at a fixed limit, even between two parts of a route.
- **Before the hand opens, compare its height with the expected one.** The hand may have stopped on an edge, or may never have moved down.
- **Never fasten an object to the hand.** Friction holds it, or it falls.

## Tools and blows

- A tool in a two-finger gripper fails by turning in the grip. Hold it close to the head, close the fingers along the direction of the blow, and give the handle flat sides.
- Count a blow only from the head of the tool, only above a minimum speed, and only after the tool has come off again.
- Model a nail, plug, or bolt as a body that slides along one axis against friction. Make the friction larger than a slow push can overcome, so that only a blow works.
- Watch the time step. At 2 m/s a tool moves 10 mm in 5 ms, so parts thinner than that let it pass, and the blow lasts one or two steps. Go to 2 ms or less.

## The time step

| Work | Settings that worked |
|---|---|
| Tight assembly | 1/120 s with 192 position iterations, [Isaac Lab Factory](https://github.com/isaac-sim/IsaacLab/blob/v2.3.2/source/isaaclab_tasks/isaaclab_tasks/direct/factory/factory_env_cfg.py) |
| Gripping, driving, pushing | 5 ms for physics and 10 ms for control† |

Halve the step once and run the same trials. If the results change, the step was too long.

## Driving with a load

- Plan with the arm and the load in their carrying pose, not only with the footprint of the base. Turn where there is room, then go straight into the narrow place.
- Distinguish a blocked robot from one that lags behind its command. Slow down in corners first, then set the rule for being blocked.
- When something pushed has to go through a door, compute the smallest gap along the planned path and compare it with the error you measured.

## Characters, machines, and dangers

- Everything that moves has a mass and is moved by a force. So it can be blocked, pushed, and caught.
- Senses are geometry. Sight is a distance, an angle, and an unblocked line. Hearing is one radius for each class of noise.
- Write a timetable or patrol as a function of time. The simulation and your winning plan can both call it.
- Let an attacker strike when it has stopped getting closer, not only within a fixed distance. Otherwise a box in between keeps it away forever.
- Every danger gives a warning that the robot can see or hear. The time from the warning to the strike must be longer than the time to look, think, and move. Write both in seconds. A script thinks in no time, and a large model may need 10 seconds or more.
- If the clock runs while the robot thinks, give the level a place or a state in which it can stop without being punished.
- If you have to invent numbers, choose them relative to the speed of your robot, so that it faces the same choice as the player. A chaser that is slower than the free robot and faster than the loaded one makes it choose between the load and its safety.

## Fit the numbers to the robot

Measure the robot first, then choose. Keep the order of events, the condition for completion, and what makes the part hard.

**Time.** Let the winning plan take $T_g$ in the game and $T_r$ with the robot, without any time limit. Multiply every time of the game by the same factor $\lambda = T_r / T_g$: countdowns, cooking, patience, the return of a platform. If only one of them changes, the choices change with it. Write the factor down, even when it is 1.

**Speed.** If the robot moves at $v_r$ and the character of the game at $v_g$, start with $v_r / v_g$ times each speed limit and chasing speed.

**Quantities.** A robot is slower at each piece of work. If you reduce the number of pieces $N$, check that the tool still pays off:

$$t_{\text{make}} + N\,t_{\text{tool}} < N\,t_{\text{hand}}$$

**Sizes.** Fit doors, heights, and handles to the robot, and keep what they mean. A gap that no player can jump stays too wide for the robot.

| Ability | Keep | Adjust |
|---|---|---|
| Time pressure | The ratios between all times | One factor for all of them |
| Thinking ahead | The number of slots and the forbidden moves | Take layouts that can be solved, scale the clock |
| Careful handling | How much a hit costs, by how hard it is | The limits, if the robot moves at another speed |
| Awareness of others | Being seen, being chased, and what a catch costs | Speed and senses of the other character |
| Cooperation | Each robot has its own part | The time between the two actions, so that one robot cannot do both |
| Long-horizon planning | Recipes and the order of tools | Quantities, with the inequality above |
| Understanding mechanisms | The instruction does not tell the solution | The size of the obstacles |

## Test each action alone

Build one empty test room and try every action there, starting with the one you trust least. Have another way ready in case it fails. Give each test an expected number: the cart moves 1.2 m, the nail goes in by 10 mm per blow, the chaser strikes after 1.1 s. When a result looks strange, check the test first, because the fault is often there.

## Done when

- [ ] Each action works in the test room, repeated often enough that you know how often it fails.
- [ ] Each detector fires once when it should, and never when it should not.
- [ ] Nothing is glued to the hand or staged by a script.
- [ ] Every changed number is in `RULES.md` with both values and the reason.
