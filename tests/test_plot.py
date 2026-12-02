import numpy as np
import pytest

from run_hygiene.probe import frozen_windows, plot_probe


def test_plot_writes_png(tmp_path):
    pytest.importorskip('matplotlib')
    t = np.arange(0, 200, 2.0)
    ref = np.stack([t * 0.05, np.zeros_like(t)], 1)
    meas = ref.copy(); meas[30:80] = meas[30]
    hits = frozen_windows(t, meas, ref, 0.01, 0.5, 30.0)
    assert hits
    out = tmp_path / 'p.png'
    plot_probe(t, meas, ref, hits, str(out))
    assert out.stat().st_size > 1000
