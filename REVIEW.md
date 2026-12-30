# Review a task

Record two reviews against the same commit. A reviewer should be independent of the submitted implementation. If a maintainer wrote the task, assign an outside reviewer. Read untrusted code before you run it, and use an isolated test environment without credentials.

## Review A · Reproduction

- Record the commit, simulator build, machine, dependencies, access to assets, and commands.
- Reset from a clean checkout and reproduce the positive demonstration without undocumented changes.
- Replay the seeds that were declared in advance. Check the raw logs, including failures, against the summary.
- Record assistance, changes, and mismatches. Confirm that another run can be made without local secrets or inaccessible paths.

## Review B · Measurement

- Check the evidence for the source rule and identify the changes made in simulation. Verify scoring, units, handling of timeouts, and termination.
- Inspect an attempt at a shortcut. A tied score can still hide a forbidden bypass, so read the event trace.
- For paired strategies, keep the low-level skills fixed while one decision changes. Remove the target rule and replay the losing strategy with the same seeds. When rules cannot be separated, test the components on their own.
- For basic manipulation, require a success and a shortcut check. Record why the paired check and the removal do not apply.

## Decision

Use **revise**, **accept**, or **defer**, with reasons and open limitations. Merge only after both reviews pass and the origin of every asset is documented. Disagreements go to a maintainer without a conflict. Test again whatever a change affects.

**What each label means**

- **Simulation reproduced.** An independent reviewer could repeat the reported simulation results. Report which checks ran, including negative results.
- **Matched strategy evidence.** This is a separate claim. Document comparable plans and outcomes in the original game and in simulation, with the controls held fixed. Under the strict criterion of the paper, the positive plan wins every trial and the comparison wins none. Report the result with the rule removed where it applies, and inspect prohibited shortcuts. If evidence is missing or inconsistent, describe the gap.
- **Included in the paper.** This is decided at the cutoff of a round, from the evidence for each claim. A merge into the repository alone establishes no result about the original game.

## Paste into the pull request

```
Reviewer and role
Commit and machine
Commands, seeds, and observed results
Differences from the submitted report
Evidence supported and limitations
Requested fixes
Decision
```
