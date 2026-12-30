# What goes wrong most often

Find the symptom, look at the likely causes in this order, and repair one thing at a time. Most of these happened while we built the first example, R.E.P.O.

## Plans and results

| Symptom | Look at |
|---|---|
| The winning plan fails on some seeds | The first moment it leaves the plan. Often it is a grasp from the same bad side again and again. Give the script a second way to approach |
| The same failure at the same spot, with different random errors | This is a fault of the script and says nothing about the level. Read what the hand did there |
| The losing plan wins too | The goal is too low, or the level has an easier way. Add up what can be had without the ability |
| The losing plan still loses with the rule off | It drops things, gets blocked, or runs out of time. Its handling differs from the winning plan |
| The shortcut fails, and you do not know why | Play it with the rule that should stop it switched off. If it still fails, the script is clumsy, and nobody knows yet whether the level can be cheated |
| A win with nothing delivered | Success is decided before the last event. Decide it from what is left at the very end |
| Harder levels show higher average scores | Points for parts of the goal. Show the wins next to the score |
| Two runs with one seed differ | A random draw without the seed, a clock, threads, or physics on the GPU. Compare the two traces, and find the first line that differs |
| A trial never ends | A wait, a chase, or a retry without a limit |

## Gripping and carrying

| Symptom | Look at |
|---|---|
| Objects slide out while driving | Jumps in the commanded speed, then friction of the finger pads, then the shape of the grip. In MuJoCo, first look for fingers that are not coupled and for soft contacts, see [physics.md](physics.md) |
| Fingers sink into the object | Too much force. Raise the friction, not the force |
| An object swings or tips when it is put down | It is held at a round or flared part. Give it two flat sides |
| Objects break when they are put down | The hand opens above the surface. Go down until contact, a little below the computed height |
| Objects drop into a box from a height | The forearm touched the edge, and the hand took this for the floor. Compare the height before opening |
| Many grasps are "not reachable" | A two-finger hand looks the same after half a turn. Take the angle that is closer to the current one |
| The robot turns and hits the door frame | The path was planned for the base alone. Plan with the arm and the load |
| The robot stops in free space | It lags behind its command in corners and takes this for an obstacle. Slow down in corners |
| The robot or a character walks around the building to reach something | The goal lies inside furniture, and the nearest free point is behind the wall. Plan to a place to stand |
| Two bodies stand in front of each other, and nothing happens | Neither plans around the other, or both wait for the other. Say who goes first |

## Contact and detectors

| Symptom | Look at |
|---|---|
| All contact forces are zero | Put a box of 1 kg on the floor. It has to read 9.8 N. In Isaac Lab 2.3.2 the object needs `activate_contact_sensors=True` in its spawn settings. With physics on the CPU, contact processing also stays off until the scene has a contact sensor |
| A light touch counts as a hard hit | The detector uses the peak force. Use the change of speed in a fixed short time |
| Damage while the object only swings in the hand | The detector counts a change of direction. Compare speeds, and take gravity out |
| Crashes with an object in the hand cost nothing | Contacts of the gripper are left out. Leave them in, and set the limit above what careful carrying causes |
| One blow counts twice | The tool bounces. Count the next blow only after it has come off |
| Fast tools pass through thin parts | Speed times time step is larger than the part. Use a smaller step or a thicker part |

## Scenes

| Symptom | Look at |
|---|---|
| Things jump at the start | They overlap. Place them with no gap and no overlap |
| Things vanish through walls | The contact shape of the wall is too thin |
| The robot is blocked by nothing | The contact shape is larger than the visible one |
| Objects cannot be reached | They stand in a corner between two deep pieces of furniture. Check for a place to stand |
| The robot moves by itself after a reset | The state was set and the motor targets were not |

## Tools for a robot-use agent

| Symptom | Look at |
|---|---|
| A tool answers "ok" and nothing happened | It stopped halfway. Every tool has to say how far it got |
| The agent knows whether its grip holds without looking | The answer gives it away: finger opening, height of the hand, time taken, or a refusal. Make the same call with a hit and with a miss, and compare the answers |
| The robot cannot see what it wants to pick up | Its own arm is in the way. Look through its cameras with the arm in the carrying pose |
| The robot is caught while the agent thinks | The danger acts faster than the agent answers. Give it a place where it can stop |

## Speed and machines

| Symptom | Look at |
|---|---|
| Trials are slow | The renderer runs although nobody needs pictures. Each process may also start too many threads |
| The first start seems to hang | Shaders are compiled once. This can take several minutes. Look for the first picture before you stop it |
| No pictures at all | Some data center GPUs have no ray tracing cores, and some driver versions fail. Render one test picture before you plan a render |
| Old results no longer repeat | Somebody changed shared code. Replay a few old trials after each change |
| The remote machine runs old code | Print a checksum of the code at the start of each run |
