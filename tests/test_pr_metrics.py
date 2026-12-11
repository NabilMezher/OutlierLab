from dataclasses import replace
from itertools import permutations

import numpy as np
import pytest

from outlierlab.core.detectors.base import RunResult
from outlierlab.core.events import Event
from outlierlab.core.metrics import pr_auc, pr_curve, pr_summary, score


@pytest.fixture
def anomaly_scores():
    values = np.zeros(200)
    values[np.arange(10, 200, 20)] = np.arange(1, 11)
    return RunResult('iforest', 'IForest', 'anomaly', [(190, 190)], scores=values)


@pytest.fixture
def annotations():
    return [Event(90, 90), Event(130, 130), Event(190, 190)]


def test_curve_uses_event_matching_and_sorts_contamination(anomaly_scores):
    events = [Event(10, 12), Event(30, 30), Event(20, 20, 'change')]
    sweep = {0.1: [(10, 10), (12, 12), (30, 30), (70, 70)], 0.01: [(10, 10)]}
    assert pr_curve(anomaly_scores, events, 0, sweep) == [
        (0.01, 1.0, 0.5), (0.1, 0.5, 1.0),
    ]
    assert anomaly_scores.alarms == [(190, 190)]
    assert score(replace(anomaly_scores, alarms=sweep[0.1]), events, 0).false_alarms == 2


def test_auc_matches_hand_calculation_and_is_order_independent():
    points = [(0.005, 1.0, .25), (.02, .8, .5), (.1, .3, 1.0)]
    for order in permutations(points):
        assert pr_auc(order) == pytest.approx(.6)  # .25*1 + .25*.8 + .5*.3


def test_auc_duplicate_recalls_use_max_precision_without_arbitrary_order():
    points = [(.005, .4, .5), (.01, .8, .5), (.1, .2, 1.0)]
    for order in permutations(points):
        assert pr_auc(order) == pytest.approx(.5)  # .5*.8 + .5*.2


def test_empty_sweep_has_zero_area():
    assert pr_auc([]) == 0.0
    assert isinstance(pr_auc([]), float)


@pytest.mark.parametrize('points', [[(.01, 1, 1)], [(.01, 1, 1), (.02, 1, 1)]])
def test_perfect_detector_scores_one_even_with_constant_recall(points):
    assert pr_auc(points) == pytest.approx(1.0)


def test_perfect_detector_beats_weak_detector():
    perfect = [(c, 1.0, 1.0) for c in (.005, .01, .02, .05, .1)]
    weak = [(.005, .2, .2), (.02, .1, .4), (.1, .05, .6)]
    assert pr_auc(weak) == pytest.approx(.07)  # .2*.2 + .2*.1 + .2*.05
    assert pr_auc(perfect) > pr_auc(weak)


def test_recall_beyond_measured_range_is_not_extrapolated():
    assert pr_auc([(.01, 1.0, .5)]) == pytest.approx(.5)


@pytest.mark.parametrize('point', [(.0, .5, .5), (1., .5, .5), (.01, -1, .5),
                                   (.01, .5, 1.1), (.01, float('nan'), .5),
                                   (.01, .5, float('inf')), (.01, True, .5)])
def test_auc_rejects_invalid_points(point):
    with pytest.raises(ValueError):
        pr_auc([point])


def test_curve_rejects_wrong_family_incomplete_runs_and_missing_labels(anomaly_scores):
    for result in [replace(anomaly_scores, family='change'), replace(anomaly_scores, status='failed')]:
        with pytest.raises(ValueError, match='completed anomaly'):
            pr_curve(result, [Event(10, 10)], 0, {})
    with pytest.raises(ValueError, match='marked anomaly'):
        pr_curve(anomaly_scores, [], 0, {})
    with pytest.raises(ValueError, match='tolerance'):
        pr_curve(anomaly_scores, [Event(10, 10)], -1, {})


def test_default_sweep_reuses_raw_scores_without_refitting(anomaly_scores, annotations, monkeypatch):
    from outlierlab.core.detectors import outlier

    def no_refitting(*args, **kwargs):
        pytest.fail('PR calculations must not refit detectors')
    monkeypatch.setattr(outlier._BasePyODDetector, 'fit_detect', no_refitting)
    before = anomaly_scores.scores.copy()
    summary = pr_summary(anomaly_scores, annotations, 0, n_rows=200)
    assert [p[0] for p in summary.points] == list(outlier.SWEEP_LEVELS)
    assert summary.points[0] == (.005, 1., 1/3)
    assert summary.auc == pytest.approx(2/3)  # 1/3*1 + 1/3*.5 + 1/3*.5
    assert not summary.reason
    np.testing.assert_array_equal(anomaly_scores.scores, before)


@pytest.mark.parametrize('change,reason', [
    ({'family': 'change'}, 'anomaly detectors only'),
    ({'status': 'timed_out'}, 'did not complete'),
    ({'scores': None}, 'unavailable'),
    ({'scores': np.array([0., np.nan])}, 'finite'),
    ({'scores': np.array([0., np.inf])}, 'finite'),
    ({'scores': np.ones((2, 2))}, '1-D'),
    ({'scores': np.ones(199)}, 'signal length'),
])
def test_unavailable_summary_is_blank_with_reason(anomaly_scores, annotations, change, reason):
    summary = pr_summary(replace(anomaly_scores, **change), annotations, 0, n_rows=200)
    assert summary.auc is None and not summary.points
    assert reason in summary.reason


def test_missing_labels_do_not_become_a_quality_score(anomaly_scores):
    assert pr_summary(anomaly_scores, [], 0).auc is None


def test_constant_scores_produce_real_zero_not_missing_metric(annotations):
    result = RunResult('ecod', 'ECOD', 'anomaly', scores=np.ones(200))
    summary = pr_summary(result, annotations, 0)
    assert summary.auc == 0 and not summary.reason
    assert all(precision == recall == 0 for _, precision, recall in summary.points)


def test_custom_levels_can_be_replayed_from_export_metadata(anomaly_scores, annotations):
    summary = pr_summary(anomaly_scores, annotations, 0, levels=[.005, .1])
    assert len(summary.points) == 2
    assert summary.auc == pytest.approx(1/3 * 1 + (1 - 1/3) * .3)
