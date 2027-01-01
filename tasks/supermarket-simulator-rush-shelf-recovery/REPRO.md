# Stretch 3 revision reproduction

Runtime source commit: `796885e4c123347c16a6f6c4c272ca1c2cbf4a4c`; official trial code digest `35ed388926`. The pre-revision published PR snapshot was `11b10b68aedd5115cf752b09dc534e66460e212c`. The source bundle is incremental against that original commit; it includes the revision's actual runtime and final evidence commits. A separate packaged recording archive contains original simulator states, not manufactured event traces.

From repository root:

```bash
T=tasks/supermarket-simulator-rush-shelf-recovery
python -m pip install -r "$T/env/requirements.txt"
(cd "$T" && python -m env.fetch_stretch)
(cd "$T" && M="$PWD/STRETCH3-SHA256SUMS.txt" && cd downloads/stretch3 && sha256sum -c "$M")
(cd "$T" && python -m unittest discover -s tests -v && python review_layouts.py)
python skills/game2sim/scripts/run_trials.py "$T" --replay --endings
python skills/game2sim/scripts/check_task.py "$T" --strict
```

To regenerate the full recording set from real official trials, run the official runner on the committed version before results have been generated, or into a disposable fresh checkout removing its old CSV. Set `MARKET_FULL_RECORDINGS` to an absolute output directory.

```bash
export MARKET_FULL_RECORDINGS="$PWD/full-recordings"
python skills/game2sim/scripts/run_trials.py "$T" --again
# Or regenerate individual raw states independently:
cd "$T"
python -m env.trial --seed 0 --plan urgent_first --record "$MARKET_FULL_RECORDINGS/win-00.jsonl.gz"
python -m env.trial --seed 0 --plan bulk_first --record "$MARKET_FULL_RECORDINGS/lose-00.jsonl.gz"
export MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=1
python capture_stills.py --record "$MARKET_FULL_RECORDINGS/win-00.jsonl.gz" --out media
python render_review.py --recordings "$MARKET_FULL_RECORDINGS" --out media
python validate_evidence.py --recordings "$MARKET_FULL_RECORDINGS" --media media
```

The exact image tool can also be smoke-tested directly:

```bash
printf '%s\n' '{"tool":"observe","args":{"camera":"wrist"}}' | python -m env.agent --seed 0
```

Native model assets are downloaded from the pinned Menagerie commit, directly from the manufacturer's Apache-2.0 model; see `ASSETS.md` and the checksums. No commercial game files, mesh substitutes, or learned policy results are included.
