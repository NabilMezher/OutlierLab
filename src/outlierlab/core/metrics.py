"""Event-level scoring shared by the GUI, reports and reproduction scripts.

All intervals include both endpoints and use row positions, not timestamps.
Only events of the detector's family contribute to its recall denominator.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, replace
import hashlib
import math
from numbers import Integral, Real
from typing import Sequence

import numpy as np

from outlierlab.core.detectors.base import RunResult
from outlierlab.core.events import Event


@dataclass(frozen=True)
class AlarmMatch:
    """A matched pair, with indices into the original alarms and events lists."""

    alarm_index: int
    event_index: int
    delay: int


@dataclass(frozen=True)
class Score:
    """Event metrics; mean_delay is None when no event was detected."""

    found_events: int
    missed_events: int
    false_alarms: int
    precision: float
    recall: float
    f1: float
    mean_delay: float | None


PRPoint = tuple[float, float, float]  # contamination, precision, recall
PR_AUC_RULE = "step_average_precision_from_recall_zero_max_precision_at_ties"


@dataclass(frozen=True)
class PRSummary:
    """Measured sweep points and area; unavailable metrics are never zero-filled."""

    points: tuple[PRPoint, ...] = ()
    auc: float | None = None
    reason: str = ""


def _score_fingerprint(scores) -> tuple | None:
    """Detect replaced or in-place edited score arrays in GUI snapshot caches."""
    if scores is None:
        return None
    try:
        array = np.asarray(scores, dtype=float)
        return array.shape, hashlib.sha256(array.tobytes()).digest()
    except (TypeError, ValueError):
        return (repr(scores),)


def _unit_number(value, name: str, *, open_interval: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
        raise ValueError(f"{name} must be finite and numeric")
    if not (0 < value < 1 if open_interval else 0 <= value <= 1):
        raise ValueError(f"{name} must be within {'(0, 1)' if open_interval else '[0, 1]'}")
    return float(value)


def pr_curve(
    result: RunResult, events: Sequence[Event], tolerance: int,
    sweep: Mapping[float, Sequence[tuple[int, int]]],
) -> list[PRPoint]:
    """Score each supplied anomaly-alarm sweep using the same event matching.

    Return (contamination, precision, recall) triples ordered by contamination.
    No fitting or pointwise classification is performed. Anomaly annotations
    are required; a run with no relevant labels cannot establish PR quality.
    """
    if result.family != "anomaly" or result.status != "done":
        raise ValueError("PR curves require a completed anomaly detector")
    score(result, events, tolerance)  # Validate even an empty sweep.
    if not any(event.kind == "anomaly" for event in events):
        raise ValueError("PR curves require marked anomaly events")
    points = []
    for level, alarms in sweep.items():
        contamination = _unit_number(level, "contamination", open_interval=True)
        metrics = score(replace(result, alarms=list(alarms)), events, tolerance)
        points.append((contamination, metrics.precision, metrics.recall))
    return sorted(points)


def _pr_coordinates(points: Sequence[PRPoint]) -> list[tuple[float, float]]:
    """Use the highest measured precision at each distinct recall value."""
    by_recall: dict[float, float] = {}
    for contamination, precision, recall in points:
        _unit_number(contamination, "contamination", open_interval=True)
        precision = _unit_number(precision, "precision")
        recall = _unit_number(recall, "recall")
        by_recall[recall] = max(precision, by_recall.get(recall, 0.0))
    return sorted(by_recall.items())


def pr_auc(points: Sequence[PRPoint]) -> float:
    """Sampled event-level average precision (step rule from recall zero).

    Sort by recall, retaining maximum precision at duplicate recall values,
    then sum (r_i - r_{i-1}) * p_i with r_0 = 0, as non-interpolated average
    precision does. A detector that finds every event with perfect precision
    at every level scores 1.0; empty input scores 0.0. Recall beyond the
    highest measured value adds nothing, so the area never extrapolates.
    This is neither VUS-PR nor a fully threshold-free score: it depends on
    the chosen sweep levels, labels, and matching tolerance.
    """
    coordinates = _pr_coordinates(points)
    area, previous_recall = 0.0, 0.0
    for recall, precision in coordinates:
        area += (recall - previous_recall) * precision
        previous_recall = recall
    return float(area)


def pr_summary(
    result: RunResult, events: Sequence[Event], tolerance: int = 6,
    *, n_rows: int | None = None, levels: Sequence[float] | None = None,
) -> PRSummary:
    """Summarize the default PyOD sweep without refitting; explain missing data."""
    if result.status != "done":
        return PRSummary(reason="Run did not complete")
    if result.family != "anomaly":
        return PRSummary(reason="PR-AUC applies to anomaly detectors only")
    if result.scores is None:
        return PRSummary(reason="Per-sample anomaly scores are unavailable")
    if not any(event.kind == "anomaly" for event in events):
        return PRSummary(reason="No marked anomaly events")
    try:
        values = np.asarray(result.scores, dtype=float)
        if values.ndim != 1 or len(values) == 0 or not np.isfinite(values).all():
            raise ValueError("PR-AUC requires a non-empty finite 1-D score array")
        if n_rows is not None and len(values) != n_rows:
            raise ValueError("Per-sample scores must match the loaded signal length")
        if any(event.end >= len(values) for event in events):
            raise ValueError("Events must lie within the per-sample scores")
        from outlierlab.core.detectors.outlier import SWEEP_LEVELS, sweep_alarms

        sweep = sweep_alarms(values, list(SWEEP_LEVELS if levels is None else levels))
        if not sweep:
            raise ValueError("At least one contamination level is required")
        points = pr_curve(result, events, tolerance, sweep)
        return PRSummary(tuple(points), pr_auc(points))
    except (TypeError, ValueError) as exc:
        return PRSummary(reason=str(exc))


def pr_evaluation_settings() -> dict:
    """Capture the current sweep and integration rule for exported reports."""
    from outlierlab.core.detectors.outlier import SWEEP_LEVELS

    return {
        "contamination_levels": list(SWEEP_LEVELS),
        "area_rule": PR_AUC_RULE,
        "threshold_rule": "score > quantile(scores, 1 - contamination)",
        "unit": "one-to-one anomaly events",
    }


def _validate_interval(start: int, end: int) -> None:
    if (
        isinstance(start, bool)
        or isinstance(end, bool)
        or not isinstance(start, Integral)
        or not isinstance(end, Integral)
        or start < 0
        or end < start
    ):
        raise ValueError("Interval endpoints must be non-negative integer row positions")


def match_alarms(
    result: RunResult, events: Sequence[Event], tolerance: int = 6
) -> list[AlarmMatch]:
    """Find a deterministic maximum-cardinality, one-to-one event matching.

    An alarm [a, b] can match [s, e] when a <= e + tolerance and
    b >= s - tolerance, and result.family equals event.kind. Each alarm and
    event may appear at most once. Duplicate alarms therefore incur false
    alarms, and a single broad alarm cannot claim several events.

    Matching uses a breadth-first augmenting-path algorithm for maximum
    bipartite matching (a breadth-first variant of Kuhn's method, not
    Hopcroft-Karp). Events are visited chronologically, with candidate alarms
    in start/end order (original index breaks ties). Reassigning an existing
    pair along an augmenting path avoids losing hits when a greedy choice
    would block another event. Ties are deterministic; the matching maximizes
    the hit count, not a separate delay objective. A three-event, four-alarm
    worked example is documented in docs/metrics.md and tests/test_metrics.py.

    Delay is max(0, alarm.start - anchor), in samples, where anchor is the
    event's optional ref or, when absent, its start. A reference changes delay
    only, not eligibility, matching order, or the precision/recall counts.
    An alarm active before the anchor has delay zero. Non-completed runs
    are rejected.
    """
    if isinstance(tolerance, bool) or not isinstance(tolerance, Integral) or tolerance < 0:
        raise ValueError("tolerance must be a non-negative integer number of samples")
    if result.status != "done":
        raise ValueError(f"Cannot score a run with status {result.status!r}")
    if result.family not in ("anomaly", "change"):
        raise ValueError(f"Unknown detector family: {result.family!r}")
    for start, end in result.alarms:
        _validate_interval(start, end)
    for event in events:
        _validate_interval(event.start, event.end)
        event.validate_ref()
        if event.kind not in ("anomaly", "change"):
            raise ValueError(f"Unknown event kind: {event.kind!r}")

    event_indices = sorted(
        (i for i, event in enumerate(events) if event.kind == result.family),
        key=lambda i: (events[i].start, events[i].end, i),
    )
    alarm_indices = sorted(
        range(len(result.alarms)), key=lambda i: (*result.alarms[i], i)
    )
    candidates = {
        i: [
            j for j in alarm_indices
            if result.alarms[j][0] <= events[i].end + tolerance
            and result.alarms[j][1] >= events[i].start - tolerance
        ]
        for i in event_indices
    }
    alarm_to_event: dict[int, int] = {}
    event_to_alarm: dict[int, int] = {}
    for root in event_indices:
        queue = deque([root])
        visited_events = {root}
        # Records the alternating path used to reach each alarm.
        parents: dict[int, int] = {}
        free_alarm = None
        while queue and free_alarm is None:
            event_index = queue.popleft()
            for alarm_index in candidates[event_index]:
                if alarm_index in parents:
                    continue
                parents[alarm_index] = event_index
                if alarm_index not in alarm_to_event:
                    free_alarm = alarm_index
                    break
                owner = alarm_to_event[alarm_index]
                if owner not in visited_events:
                    visited_events.add(owner)
                    queue.append(owner)
        while free_alarm is not None:
            event_index = parents[free_alarm]
            previous_alarm = event_to_alarm.get(event_index)
            alarm_to_event[free_alarm] = event_index
            event_to_alarm[event_index] = free_alarm
            free_alarm = previous_alarm

    return [
        AlarmMatch(
            alarm_index=alarm_index,
            event_index=event_index,
            delay=max(0, int(result.alarms[alarm_index][0] - (
                events[event_index].ref if events[event_index].ref is not None
                else events[event_index].start
            ))),
        )
        for event_index, alarm_index in sorted(event_to_alarm.items())
    ]


def score(result: RunResult, events: Sequence[Event], tolerance: int = 6) -> Score:
    """Score one completed run using match_alarms as the source of truth.

    Precision = matched alarms / all alarms; recall = matched events / events
    of this detector's family. A zero denominator gives 0.0, including F1.
    Runs without relevant annotations cannot establish detector quality;
    their alarms are unmatched, and all three rates are defined as zero.
    """
    matches = match_alarms(result, events, tolerance)
    found = len(matches)
    relevant_events = sum(event.kind == result.family for event in events)
    precision = found / len(result.alarms) if result.alarms else 0.0
    recall = found / relevant_events if relevant_events else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return Score(
        found_events=found,
        missed_events=relevant_events - found,
        false_alarms=len(result.alarms) - found,
        precision=precision,
        recall=recall,
        f1=f1,
        mean_delay=sum(match.delay for match in matches) / found if found else None,
    )
