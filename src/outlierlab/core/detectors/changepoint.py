from __future__ import annotations

import time
from typing import Any

import numpy as np
import pandas as pd
import ruptures as rpt
from ruptures.base import BaseCost
from ruptures.costs import CostL2, CostRbf

from outlierlab.core.detectors.base import AlarmInterval, Detector, RunResult
from outlierlab.core.registry import default_params


def _prepare_signal(series: pd.Series) -> np.ndarray:
    """Convert a pandas Series to a clean, z-scored 1-D float array."""
    x = series.to_numpy(dtype=float)
    if x.ndim != 1 or len(x) == 0:
        raise ValueError("Series must be a non-empty 1-D array")
    if np.isnan(x).any():
        raise ValueError("Series contains NaN values; clean missing data before running detectors")
    std = float(x.std())
    return (x - x.mean()) / std if std > 0 else x - x.mean()


def _resolve_pen(params: dict[str, Any], n: int) -> float:
    """Resolve penalty: BIC (2 * log(n) on z-scored data) in auto mode, or manual slider."""
    if params.get("pen_mode", "auto (BIC)") == "auto (BIC)":
        return float(2.0 * np.log(max(n, 2)))
    return float(params["pen"])


def _bkps_to_alarms(bkps: list[int], length: int) -> list[AlarmInterval]:
    """Convert ruptures breakpoint indices (dropping trailing length) to AlarmIntervals."""
    points = sorted({min(length - 1, max(0, int(b))) for b in bkps if b < length})
    return [(b, b) for b in points]


class _BaseRupturesDetector(Detector):
    family = "change"
    uses_seed = False

    def _predict_bkps(self, x: np.ndarray, params: dict[str, Any]) -> list[int]:
        raise NotImplementedError

    def fit_detect(
        self,
        series: pd.Series,
        seed: int = 42,
        **params: Any,
    ) -> RunResult:
        merged = {**default_params(self.key), **params}
        if "pen" in params and "pen_mode" not in params and "pen_mode" in merged:
            merged["pen_mode"] = "manual"
        x = _prepare_signal(series)
        t0 = time.perf_counter()
        bkps = self._predict_bkps(x, merged)
        runtime_s = time.perf_counter() - t0
        return RunResult(
            detector_key=self.key,
            detector_name=self.name,
            family="change",
            alarms=_bkps_to_alarms(bkps, len(x)),
            runtime_s=runtime_s,
            status="done",
        )


class PeltDetector(_BaseRupturesDetector):
    key = "pelt"
    name = "PELT"

    def _predict_bkps(self, x: np.ndarray, params: dict[str, Any]) -> list[int]:
        algo = rpt.Pelt(
            model=str(params["model"]),
            min_size=int(params["min_size"]),
            jump=int(params["jump"]),
        ).fit(x)
        return algo.predict(pen=_resolve_pen(params, len(x)))


class BinsegDetector(_BaseRupturesDetector):
    key = "binseg"
    name = "Binseg"

    def _predict_bkps(self, x: np.ndarray, params: dict[str, Any]) -> list[int]:
        algo = rpt.Binseg(
            model=str(params["model"]),
            min_size=int(params["min_size"]),
            jump=int(params["jump"]),
        ).fit(x)
        return algo.predict(n_bkps=int(params["n_bkps"]))


class BottomUpDetector(_BaseRupturesDetector):
    key = "bottomup"
    name = "Bottom-up"

    def _predict_bkps(self, x: np.ndarray, params: dict[str, Any]) -> list[int]:
        algo = rpt.BottomUp(
            model=str(params["model"]),
            min_size=int(params["min_size"]),
            jump=int(params["jump"]),
        ).fit(x)
        return algo.predict(n_bkps=int(params["n_bkps"]))


class WindowDetector(_BaseRupturesDetector):
    key = "window"
    name = "Window"

    def _predict_bkps(self, x: np.ndarray, params: dict[str, Any]) -> list[int]:
        algo = rpt.Window(
            width=int(params["width"]),
            model=str(params["model"]),
            jump=int(params["jump"]),
        ).fit(x)
        return algo.predict(n_bkps=int(params["n_bkps"]))


class _CostCosine(BaseCost):
    """Kernel cost for the cosine kernel, for ruptures versions without CostCosine."""

    model = "cosine"
    min_size = 1

    def fit(self, signal: np.ndarray) -> "_CostCosine":
        x = signal.reshape(-1, 1) if signal.ndim == 1 else signal
        norms = np.linalg.norm(x, axis=1, keepdims=True)
        x = np.divide(x, norms, out=np.zeros_like(x, dtype=float), where=norms != 0)
        self.signal = x
        self.gram = x @ x.T
        return self

    def error(self, start: int, end: int) -> float:
        sub = self.gram[start:end, start:end]
        return float(np.trace(sub) - sub.sum() / (end - start))


def _kernel_bkps(x: np.ndarray, kernel: str, min_size: int, pen: float) -> list[int]:
    """Penalised kernel change point detection.

    ruptures >= 1.1 has KernelCPD, a compiled solver. Its compiled part has no
    ready-made Windows or macOS packages for Python 3.14+, so there OutlierLab
    installs the pure-Python ruptures 1.0.6 instead. That version has no
    KernelCPD, so we solve the same penalised objective with its pure-Python
    PELT and the same kernel cost (linear kernel = L2 cost; rbf with the median
    heuristic; cosine). Results are the same, only slower on long signals.
    """
    if hasattr(rpt, "KernelCPD"):
        return rpt.KernelCPD(kernel=kernel, min_size=min_size).fit(x).predict(pen=pen)
    costs = {"linear": CostL2, "rbf": CostRbf, "cosine": _CostCosine}
    if kernel not in costs:
        raise ValueError(f"Kernel not found: {kernel}")
    algo = rpt.Pelt(custom_cost=costs[kernel](), min_size=min_size, jump=1).fit(x)
    return algo.predict(pen=pen)


class KernelCPDDetector(_BaseRupturesDetector):
    key = "kernel"
    name = "KernelCPD"

    def _predict_bkps(self, x: np.ndarray, params: dict[str, Any]) -> list[int]:
        return _kernel_bkps(
            x, str(params["kernel"]), int(params["min_size"]), _resolve_pen(params, len(x)),
        )


CHANGE_DETECTORS: dict[str, type[Detector]] = {
    "pelt": PeltDetector,
    "binseg": BinsegDetector,
    "bottomup": BottomUpDetector,
    "window": WindowDetector,
    "kernel": KernelCPDDetector,
}