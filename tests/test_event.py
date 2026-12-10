import pytest

from outlierlab.core.events import Event, check_events, events_from_labels


def test_point_event_is_valid():
    e = Event(5, 5)
    assert e.kind == "anomaly"


@pytest.mark.parametrize("ref", [None, 10, 15, 20])
def test_optional_reference_must_be_inside_event(ref):
    assert Event(10, 20, ref=ref).ref == ref


@pytest.mark.parametrize("ref", [9, 21, -1, 15.0, True, False, "15", float("nan")])
def test_invalid_reference_is_rejected(ref):
    with pytest.raises(ValueError, match="ref"):
        Event(10, 20, ref=ref)


def test_event_checks_reject_a_reference_mutated_outside_its_window():
    event = Event(10, 20, ref=15)
    event.ref = 21
    with pytest.raises(ValueError, match="ref"):
        check_events([event], n_rows=30)


def test_legacy_positional_note_and_missing_reference_remain_compatible():
    event = Event(10, 20, "anomaly", "Legacy note")
    assert event.note == "Legacy note" and event.ref is None


def test_backwards_range_is_rejected():
    with pytest.raises(ValueError):
        Event(10, 3)


def test_runs_become_intervals():
    ev = events_from_labels([0, 1, 1, 0, 0, 1])
    assert [(e.start, e.end) for e in ev] == [(1, 2), (5, 5)]


def test_no_labels_no_events():
    assert events_from_labels([0, 0, 0]) == []


def test_overlap_rejected():
    with pytest.raises(ValueError, match="overlap"):
        check_events([Event(1, 5), Event(4, 6)], n_rows=10)


def test_past_end_rejected():
    with pytest.raises(ValueError):
        check_events([Event(8, 12)], n_rows=10)
