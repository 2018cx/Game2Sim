# Stretch 3 revision reproduction

The current revision’s native-state recordings store actual simulator samples, not manufactured event traces. Full-state replay reconstructs all media offline after the manufacturer assets have been retrieved.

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
python audit_visual_clearance.py "$MARKET_FULL_RECORDINGS" clearance.json --stride 1
python verify_camera_parity.py "$MARKET_FULL_RECORDINGS" media camera-parity.json
```

The calibrated revision replays native samples at 1× starting two seconds before the first grasp, every scored placement, both checkout receipts and the terminal event, uses nominal 55× sampling on longer filler segments, and holds the final result on screen. The earlier published clip retained different speed settings. For exact timing, the accompanying `.frames.json` maps each selected actual simulation tick to its encoded video frame index. It also contains the uncompressed wrist API RGB and fitted inset SHA-256 digests.

The exact image tool can also be smoke-tested directly:

```bash
printf '%s\n' '{"tool":"observe","args":{"camera":"wrist"}}' | python -m env.agent --seed 0
```

Native model assets are downloaded from the pinned Menagerie commit, directly from the manufacturer's Apache-2.0 model; see `ASSETS.md` and the checksums. No commercial game files, mesh substitutes, or learned policy results are included.

For the independent causal and final render checks, also run from the task directory:
```bash
python -m env.trial --plan direct_scan --off shelf_origin_interlock --seed 0 --events
python audit_v3_controls.py . causal-traces.json
python audit_motor_speeds.py "$MARKET_FULL_RECORDINGS"/*.jsonl.gz
python audit_review_speed_windows.py "$MARKET_FULL_RECORDINGS" media review-speed.json
python audit_clip_hud.py "$MARKET_FULL_RECORDINGS" media results/trials.csv media
python probe_jsonl.py model-facing-probe.json
python audit_every_physics_step.py heldout-step-audit.jsonl --task . --heldout 170 171 172
```
