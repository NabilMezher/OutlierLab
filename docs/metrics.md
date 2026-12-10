# Event scoring

The core API runs without the GUI. The Compare tab, Scores tab and exports
should all use these functions for consistent results.

```python
from outlierlab.core.detectors.base import RunResult
from outlierlab.core.events import Event
from outlierlab.core.metrics import match_alarms, score

result = RunResult(
    detector_key="example",
    detector_name="Example detector",
    family="anomaly",
    alarms=[(12, 12), (29, 29), (70, 70), (90, 90)],
)
events = [Event(10, 10), Event(30, 32), Event(50, 50)]
metrics = score(result, events, tolerance=2)
matches = match_alarms(result, events, tolerance=2)
# 2 found events, 1 missed event, 2 false alarms
# precision = 1/2, recall = 2/3, F1 = 4/7, mean delay = 1 sample
```

Intervals include both endpoints. All positions, tolerance and delays use
samples (row positions), independent of the DataFrame's timestamp index.
An alarm qualifies when it overlaps an event expanded by the tolerance on
both sides. A `change` run is compared only with `change` events; an `anomaly`
run is compared only with `anomaly` events. Annotations of the other type do
not contribute to the recall denominator.

Matching uses a **breadth-first augmenting-path algorithm for maximum bipartite
matching**, a breadth-first variant of Kuhn's method. It builds a bipartite
graph with events on one side and alarms on the other; eligible pairs form
the edges. It processes one event at a time and searches for an alternating
path to an unused alarm, reassigning earlier pairs if necessary. It does not
use Hopcroft-Karp's layered, batched augmentation.

Matching maximizes the number of one-to-one pairs. Each event counts at most
once, each alarm counts at most once, and duplicate alarms left unmatched
count as false alarms. A broad alarm spanning several events can claim only
one event. For ambiguous matches, chronological event order and alarm
start/end order give deterministic results, with original list indices as
tie breakers. The algorithm does not optimize delay separately. Returned
`AlarmMatch` indices always refer to the original input lists, so plotting
can distinguish matched alarms from false alarms.

## Worked example with three events and four alarms

Use anomaly events E0 = [10, 10], E1 = [20, 20], E2 = [30, 30], with
tolerance 2. All identifiers below are the original zero-based list indices.

| Alarm | Inclusive interval | Eligible events |
| --- | --- | --- |
| A0 | [0, 20] | E0, E1 |
| A1 | [12, 12] | E0 |
| A2 | [31, 31] | E2 |
| A3 | [90, 90] | None |

A first-eligible greedy pass assigns A0 to E0, leaving no alarm for E1, and
then assigns A2 to E2: only two events are found. The augmenting-path method
initially makes the same choice for E0. While processing E1, its breadth-first
search follows E1 → A0 → E0 → A1. It moves A0 to E1 and assigns the unused A1
to E0. E2 then receives A2, giving three matches. A3 remains a false alarm.

| Event | Assigned alarm | Delay in samples |
| --- | --- | ---: |
| E0 | A1 | max(0, 12 - 10) = 2 |
| E1 | A0 | max(0, 0 - 20) = 0 |
| E2 | A2 | max(0, 31 - 30) = 1 |

There are 3 found events, 0 missed events, and 1 false alarm. Precision is
3/4, recall is 1, F1 is 6/7, and mean delay is (2 + 0 + 1)/3 = 1 sample.
The zero for E1 follows the documented clipping rule for an alarm already
active before its event; the matching does not minimize delay separately.

The exact alarm/event pairs, delays, greedy baseline, and aggregate scores
are checked by
`test_three_event_four_alarm_worked_example_reassigns_greedy_choice` in
[`tests/test_metrics.py`](../tests/test_metrics.py).

Suggested sentence for manuscript Section 2.5:

> Matching uses a breadth-first augmenting-path algorithm for maximum bipartite
> matching (a breadth-first variant of Kuhn's method), allowing earlier pairs
> to be reassigned to preserve the maximum hit count; a worked example with
> three events and four alarms is included in the repository's metrics
> documentation and tests.

## Score definitions

`Score` contains `found_events`, `missed_events`, `false_alarms`, `precision`,
`recall`, `f1` and `mean_delay`. Precision divides matched pairs by the alarm
count; recall divides by the number of events of the relevant type. F1 is
their harmonic mean. Zero denominators produce `0.0`. With no relevant
annotations, all alarms are unmatched and these rates do not establish
detector quality.

Delay is the alarm start minus the matched event's reference row (`Event.ref`),
clipped at zero. When `ref` is absent or `None`, the event start is used, so
existing annotations and reports retain their previous scoring behavior.
The optional reference must be an integer inside the inclusive event window;
it changes delay only, not alarm eligibility, matching order, or other metrics.
An early alarm accepted through tolerance, or an alarm active at the reference,
therefore has zero delay. Mean delay averages matched events only; it is
`None` when no event matched, which exports as JSON `null`. Runtime stays
in `RunResult.runtime_s`.

```python
event = Event(100, 200, ref=150)
# An alarm starting at row 155 has delay 5, rather than 55 from the window start.
# An alarm at row 120 still matches the window and has clipped delay zero.
```

For NAB range labels, use the anomaly timestamp from `combined_labels.json`
as the reference, not the start or an assumed midpoint of the window. See
[the verified timestamp-to-row mapping](nab-reference-points.md). Exports save
`ref` in each event and reproduction restores it; old reports that omit the
field load with `ref=None`. Positions refer to the analyzed rows: remap labels
if preprocessing removes or reorders samples. This remains an offline,
nonnegative sample offset, not a measurement of prospective warning time.

## Precision-recall curves and sampled area

`pr_curve(result, events, tolerance, sweep)` returns triples of
`(contamination, precision, recall)` sorted by contamination. Pass a completed
anomaly `RunResult`, marked anomaly events and the mapping returned by
`outlierlab.core.detectors.outlier.sweep_alarms(result.scores)`. The helper
reuses the fitted scores, thresholds them at each `(1 - contamination)`
quantile using strict `>`, and groups contiguous flagged rows into alarms.
Each point is scored with the existing one-to-one event matching; it is not
a sample-wise classification metric.

```python
from outlierlab.core.detectors.outlier import sweep_alarms
from outlierlab.core.metrics import pr_curve, pr_auc, pr_summary

points = pr_curve(result, events, tolerance=6, sweep=sweep_alarms(result.scores))
area = pr_auc(points)
summary = pr_summary(result, events, tolerance=6)  # default sweep, no refitting
```

The default levels are 0.005, 0.01, 0.02, 0.03, 0.05, 0.075 and 0.10. Keep
the same levels, annotations and tolerance when comparing results. Increasing
contamination can merge alarm intervals, so event recall need not increase
monotonically with contamination.

`pr_auc(points)` sorts by recall, retaining the highest measured precision
at each duplicate recall. For adjacent distinct points it sums
`(recall2 - recall1) * (precision1 + precision2) / 2`. There is no synthetic
endpoint, extrapolation, recall-span normalization or precision envelope
across distinct recall values. The result is the area over the **observed
recall range only**. Empty input or fewer than two distinct recall values
give zero area; constant perfect precision/recall also has zero-width area.
The numeric bounds are 0 to 1, but reaching only a narrow recall range can
give a low value. Inspect the measured points and recall range together.

This is a finite-sweep, event-level PR area, not average precision or VUS-PR
and not a fully threshold-free evaluation. Trapezoidal interpolation also
differs from non-interpolated average precision; see the
[scikit-learn metric documentation](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html).

`pr_summary` returns a `PRSummary` containing `.points`, `.auc` and `.reason`.
It returns `auc=None` with a reason for changepoints, non-completed runs,
missing or non-finite score arrays, absent anomaly labels, or an inconsistent
signal length. Pass `n_rows=len(series)` to check score-array length. The
optional `levels` argument replays a saved sweep instead of current defaults.
Basic `Score` values and the `score()` API are unchanged.

The Scores tab and exporter use this same summary function. Reports keep
`pr_auc` and `pr_curves` keyed by detector, with JSON null for unavailable
values, and capture the level list and area rule in `pr_evaluation`.
`reproduce_run.py` verifies both curves and areas when these fields are
present; legacy reports without them continue to check their original event
scores. See [export details](export.md).

Only runs with status `done` are scored. Other statuses raise `ValueError`;
the GUI should display their status without numeric scores. Invalid
tolerance, interval endpoints or event types also raise `ValueError`.

Run the focused checks with:

```sh
python -m pytest tests/test_metrics.py
```
