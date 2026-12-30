# Two starter ideas

Both use an original scene, one wheeled robot, and a gripper. The scoring tests below are our own design choices. Before you claim that a task is faithful to a game, document what you observed there and which rules you added.

## Wash a panel

Catalog entry: PowerWash Simulator, basic manipulation

The robot holds a nozzle and cleans the visible face of a panel. Track the fraction of the surface that an unobstructed spray has reached. Choose and record a completion threshold before you run the trials. Demonstrate a sweep that succeeds. Then place a solid barrier in front of the panel and test whether a blocked spray still earns points. Report blocking errors even when they do not change the final score.

[Propose this task](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md&title=%5BProposal%5D+PowerWash+Simulator%3A+wash+a+panel)

## Load parcels before a deadline

Catalog entry: Moving Out 2, time pressure

Build an original loading area with two parcels and a marked destination. Keep the robot controller fixed. Compare a short route with a detour. Record a time limit before the evaluation, then repeat the same initial states without that limit. Check that a parcel earns no delivery when it only passes over the boundary of the destination. Tell a timeout that you introduced apart from any way to lose in the original game.

[Propose this task](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md&title=%5BProposal%5D+Moving+Out+2%3A+load+parcels+before+a+deadline)
