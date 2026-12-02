# run_hygiene

Two small checks for experiment runs (simulation benchmarks, SLAM trials, anything where you declare a pass rule first). No ROS needed; only numpy.

## 1. Lock the pass rule before the run

```bash
python3 -m run_hygiene lock rule.md                    # before the run
python3 -m run_hygiene verify rule.md --results out/*.json   # after it
```

`lock` stores the file's sha256, the time, the git HEAD of its directory and a **full copy of the text** in `rule.md.ledger.json` (an append-only list). `verify` exits 0 only if the file is unchanged and was locked before the run started (`--run-start` unix time, or the earliest mtime among `--results`). If the rule changed it prints `rule changed after lock` with a unified diff. The copy matters because a stored hash alone cannot show what changed, and git commit hashes break when history is rewritten.

## 2. Catch a frozen probe

```bash
python3 -m run_hygiene probe-check probe.log reference.csv --cols x y --min-s 30 --plot probe.png
```

Flags a stretch where the measured signal is flat (range below `--flat-tol` in every column for at least `--min-s` seconds) while the reference moved by more than `--ref-move`. Generic flatline detectors (tseda, autom8qc, NREL FLASC, open-fdd) only see a flat series; a probe frozen on a plausible value is only wrong because the reference keeps moving, so this compares the two. If both are still, nothing is reported.

Inputs: CSV or JSONL with a `t` column plus the named columns, or a `probe.log` with `map_base=(x,y)` lines.

Why it exists: a SLAM probe froze at `err_vs_gt=0.00m` for four minutes while the robot kept driving, and a perfect-looking score was nearly accepted.

## Tested with rosnav
Used on a 3D-lidar SLAM trial in the rosnav simulation (Gazebo maze, headless, 600 s).
- **Real data:** `probe-check` on that run's `probe.log` against the recorded `/ground_truth`: 58 probe lines, 21 aligned samples (470-670 s of run time), no frozen probe reported. That is the correct answer for that stretch, where the probe was moving.
- **Not tested on real data:** the freeze itself. The probe was frozen at one position from 130 to 360 s, but the ground-truth recording started at 470 s, so the reference does not cover it. The frozen, healthy and both-still cases are tested on synthetic series only.
- **`lock` / `verify`:** unit tests with temporary files only; not yet used on a real run.

## Limits
- `verify` proves the file text did not change after `lock`; it cannot prove you did not edit the ledger too (commit the ledger, or lock in CI, if that matters).
- A rule file locked later than the run start is flagged only if you give a run start or result files.
- `probe-check` needs both series in the same time base and compares movement, not position, so they may be in different frames. It does not say why the probe froze.
- Checked on synthetic series only for the frozen case. On a real probe log (a 3D SLAM run) the reference recording covered only the last part of the run, after the probe had recovered, so the real frozen stretch could not be tested.

Apache-2.0.

![frozen probe example](docs/frozen_probe_example.png)

`--plot` draws measured vs reference with frozen stretches shaded (synthetic example above; needs matplotlib).
