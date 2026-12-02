"""probe_check core: flag a measured signal that is flat while its reference moves (a frozen-but-plausible probe).

Generic flatline detectors only see a flat series. A frozen probe reading a plausible constant is only wrong
because the reference (e.g. ground truth) keeps changing, so both signals are compared over the same windows."""
from __future__ import annotations

import numpy as np


def frozen_windows(t, measured, reference, flat_tol=0.01, ref_move=0.5, min_s=30.0):
    """t: seconds (increasing); measured, reference: (N,) or (N,D). Returns [(t_start, t_end, ref_moved)].

    A run is reported when, over >= min_s seconds, the measured range is < flat_tol in every dimension while the
    reference moved by more than ref_move (max over dimensions of its range). Both in the same units."""
    t = np.asarray(t, float)
    m = np.asarray(measured, float).reshape(len(t), -1)
    r = np.asarray(reference, float).reshape(len(t), -1)
    out, i, n = [], 0, len(t)
    while i < n:
        j = i
        base = m[i]
        while j + 1 < n and np.all(np.abs(m[j + 1] - base) <= flat_tol):
            j += 1
        if t[j] - t[i] >= min_s:
            moved = float(np.max(r[i:j + 1].max(0) - r[i:j + 1].min(0)))
            if moved > ref_move:
                out.append((float(t[i]), float(t[j]), moved))
        i = j + 1
    return out


def align(t_meas, meas, t_ref, ref):
    """Linearly interpolate the reference onto the measurement times. Returns (t, meas, ref_on_t) over the overlap."""
    t_meas, t_ref = np.asarray(t_meas, float), np.asarray(t_ref, float)
    meas, ref = np.asarray(meas, float).reshape(len(t_meas), -1), np.asarray(ref, float).reshape(len(t_ref), -1)
    keep = (t_meas >= t_ref[0]) & (t_meas <= t_ref[-1])
    t = t_meas[keep]
    r = np.stack([np.interp(t, t_ref, ref[:, k]) for k in range(ref.shape[1])], 1)
    return t, meas[keep], r
