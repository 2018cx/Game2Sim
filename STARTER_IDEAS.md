# Two starter ideas

Both use an original scene and one wheeled robot with a gripper. The tests below are our own. Before you write that a task matches its game, document what you observed there and which rules you added.

## Wash a panel

Catalog entry: PowerWash Simulator, basic manipulation

The robot holds a nozzle and cleans the visible face of a panel. Track the fraction of the surface that an unobstructed spray has reached. Choose and record a completion threshold before you run the trials. Demonstrate a sweep that succeeds. Then place a solid barrier in front of the panel and test whether a blocked spray still earns points. Report any area that was cleaned through the barrier, even when the final score does not change.

Task ID: `powerwash-simulator-panel`. [Propose this task](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md&title=%5BProposal%5D+PowerWash+Simulator%3A+wash+a+panel)

## Load parcels before a deadline

Catalog entry: Moving Out 2, time pressure

Build an original loading area with a marked destination and two parcels, which stand in for the furniture of the game. Keep the robot controller fixed. Compare a short route with a detour. Record a time limit before the evaluation, then repeat the same initial states without that limit. Check that a parcel does not count as delivered when it only passes through the destination. Record a timeout that you added separately from a loss under the rules of the game.

Task ID: `moving-out-2-parcels`. The [worked example](examples/parcels-toy) shows the same idea without physics. [Propose this task](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md&title=%5BProposal%5D+Moving+Out+2%3A+load+parcels+before+a+deadline)
