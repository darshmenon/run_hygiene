# Changelog

## Unreleased
- `probe-check --plot PNG`: measured vs reference, frozen stretches shaded. 10 tests.

## 0.1.0
- First release: `lock` / `verify` for pass-rule files (sha256, lock time, git HEAD and a text copy in an append-only ledger; diff on change; lock must precede the run) and `probe-check` (a flat measured signal while the reference moves). 9 unit tests on synthetic series and files. On a real probe log the reference covered only the part after the freeze, so the real frozen stretch is untested.
