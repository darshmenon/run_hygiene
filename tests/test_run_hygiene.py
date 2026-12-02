import numpy as np

from run_hygiene import align, frozen_windows, lock, verify
from run_hygiene.ledger import load_ledger


def _t():
    return np.arange(0, 120, 1.0)


def test_frozen_probe_flagged():
    t = _t()
    ref = np.stack([t * 0.1, np.zeros_like(t)], 1)            # robot moves 0.1 m/s
    meas = ref.copy(); meas[40:] = meas[40]                    # probe freezes at t=40
    hits = frozen_windows(t, meas, ref, min_s=30)
    assert len(hits) == 1 and hits[0][0] == 40.0 and hits[0][2] > 5.0


def test_healthy_probe_not_flagged():
    t = _t(); ref = np.stack([t * 0.1, np.zeros_like(t)], 1)
    assert frozen_windows(t, ref + 0.001, ref) == []


def test_reference_also_still_no_alarm():
    t = _t(); const = np.tile([2.0, 3.0], (len(t), 1))
    assert frozen_windows(t, const, const) == []


def test_short_flat_run_ignored():
    t = _t(); ref = np.stack([t * 0.5, t * 0.0], 1)
    meas = ref.copy(); meas[10:20] = meas[10]                  # 9 s flat only
    assert frozen_windows(t, meas, ref, min_s=30) == []


def test_align_interpolates_overlap():
    t, m, r = align([5, 10, 15, 100], [[1], [2], [3], [4]], [0, 20], [[0], [20]])
    assert list(t) == [5, 10, 15] and list(r[:, 0]) == [5, 10, 15]


def test_lock_verify_unchanged(tmp_path):
    rule = tmp_path / 'rule.md'; rule.write_text('pass if x >= 4\n')
    lock(str(rule), now=100.0)
    ok, msgs = verify(str(rule), run_start=200.0)
    assert ok and not any('changed' in m for m in msgs)


def test_rule_changed_after_lock_reports_diff(tmp_path):
    rule = tmp_path / 'rule.md'; rule.write_text('pass if x >= 4\n')
    lock(str(rule), now=100.0)
    rule.write_text('pass if x >= 3\n')
    ok, msgs = verify(str(rule), run_start=200.0)
    assert not ok and 'rule changed after lock' in msgs[0] and '-pass if x >= 4' in msgs[0] and '+pass if x >= 3' in msgs[0]


def test_lock_after_run_start_fails(tmp_path):
    rule = tmp_path / 'rule.md'; rule.write_text('r\n')
    lock(str(rule), now=500.0)
    ok, msgs = verify(str(rule), run_start=200.0)
    assert not ok and 'locked after results' in ' '.join(msgs)


def test_ledger_append_only_keeps_copy(tmp_path):
    rule = tmp_path / 'rule.md'; rule.write_text('v1\n'); lock(str(rule), now=1.0)
    rule.write_text('v2\n'); lock(str(rule), now=2.0)
    e = load_ledger(str(rule))
    assert len(e) == 2 and e[0]['text'] == 'v1\n' and e[1]['text'] == 'v2\n'
