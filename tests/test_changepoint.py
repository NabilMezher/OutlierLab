import numpy as np
import pandas as pd
import pytest

from outlierlab.core.detectors.changepoint import CHANGE_DETECTORS, PeltDetector
from outlierlab.core.seeding import set_global_seed


def _step_series() -> pd.Series:
    rng = set_global_seed(7)
    a = rng.normal(0.0, 0.3, size=150)
    b = rng.normal(8.0, 0.3, size=150)
    return pd.Series(np.concatenate([a, b]))


@pytest.mark.parametrize("key", list(CHANGE_DETECTORS))
def test_changepoint_detectors_return_valid_result(key: str):
    series = _step_series()
    detector = CHANGE_DETECTORS[key]()
    res = detector.fit_detect(series)

    assert res.detector_key == key
    assert res.family == "change"
    assert res.status == "done"
    assert res.runtime_s >= 0.0
    assert len(res.alarms) >= 1
    for start, end in res.alarms:
        assert 0 <= start <= end < len(series)


def test_pelt_finds_planted_level_shift():
    series = _step_series()
    res = PeltDetector().fit_detect(series, model="l2", pen=10)
    assert any(abs(start - 150) <= 10 for start, _ in res.alarms)


def test_changepoint_rejects_nan_series():
    series = pd.Series([1.0, np.nan, 2.0, 3.0])
    with pytest.raises(ValueError, match="NaN"):
        PeltDetector().fit_detect(series)


@pytest.mark.parametrize("kernel", ["linear", "rbf", "cosine"])
def test_kernel_fallback_matches_kernelcpd(kernel, monkeypatch):
    """On Python 3.14+ ruptures 1.0.6 has no KernelCPD; the PELT fallback must agree."""
    import ruptures as rpt

    from outlierlab.core.detectors.changepoint import _kernel_bkps

    rng = np.random.default_rng(0)
    x = np.concatenate([rng.normal(0, 1, 120), rng.normal(0, 4, 120), rng.normal(3, 1, 60)])
    expected = _kernel_bkps(x, kernel, 2, 12.0) if hasattr(rpt, "KernelCPD") else None
    monkeypatch.delattr(rpt, "KernelCPD", raising=False)
    fallback = [int(b) for b in _kernel_bkps(x, kernel, 2, 12.0)]
    assert fallback[-1] == len(x)
    if expected is not None:
        assert fallback == [int(b) for b in expected]


def test_pelt_is_scale_invariant():
    series = _step_series()
    r1 = PeltDetector().fit_detect(series, model="l2")
    r2 = PeltDetector().fit_detect(series * 10_000.0, model="l2")
    assert r1.alarms == r2.alarms


def test_auto_bic_penalty_equals_two_log_n():
    from outlierlab.core.detectors.changepoint import _resolve_pen

    assert _resolve_pen({"pen_mode": "auto (BIC)", "pen": 10}, 500) == pytest.approx(2.0 * np.log(500))
    assert _resolve_pen({"pen_mode": "manual", "pen": 25}, 500) == pytest.approx(25.0)


def test_changepoint_handles_constant_series():
    series = pd.Series(np.full(100, 42.0))
    res = PeltDetector().fit_detect(series, model="l2")
    assert res.status == "done"
    assert res.alarms == []
