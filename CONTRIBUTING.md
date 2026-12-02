# Contributing

- The logic lives in `run_hygiene/ledger.py` and `run_hygiene/probe.py`, pure python/numpy: add a test in `tests/test_run_hygiene.py` with a synthetic file or series.
- The command line is `run_hygiene/cli.py`; keep parsing there and logic in the two modules.
- Run `python3 -m pytest tests -q` before sending a change. One-line commit messages, no prefixes.
- Declare thresholds before a run and do not change them after seeing the result; `lock` exists for that.
