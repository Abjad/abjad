"""Preserve meter selection through windows without boundary events."""

import pytest

import abjad


def _fit(counter, limit=None):
    meters = [abjad.Meter(abjad.meter.make_best_guess_rtc((i, 4))) for i in (3, 4, 5)]
    return abjad.Meter.fit_meters(counter, meters, maximum_run_length=limit)


@pytest.mark.parametrize(
    "counter",
    [
        abjad.OffsetCounter(),
        abjad.TimespanList([abjad.Timespan()]).count_offsets(),
    ],
    ids=["empty", "universal"],
)
def test_fit_without_finite_boundaries(counter):
    assert _fit(counter) == []


@pytest.mark.parametrize(
    "quarters, limit, expected",
    [
        # The first event lies beyond every candidate meter.
        ((6,), None, (3, 3)),
        ((6,), 1, (3, 4)),
        ((6,), 2, (3, 3)),
        # Interior gaps can span several complete windows.
        ((0, 11), None, (3, 5, 3)),
        ((0, 12), 1, (3, 5, 4)),
        ((0, 18), None, (3, 5, 5, 5)),
        ((0, 18), 1, (3, 5, 4, 3, 4)),
        ((0, 18), 2, (3, 5, 5, 4, 3)),
        # Regular four-quarter pulses exercise both run limits.
        ((0, 4, 8, 12, 16), None, (4, 4, 4, 4)),
        ((0, 4, 8, 12, 16), 1, (4, 3, 5, 4)),
        ((0, 4, 8, 12, 16), 2, (4, 4, 3, 5)),
    ],
)
def test_fit_meter_sequences(quarters, limit, expected):
    counter = abjad.OffsetCounter([abjad.duration.offset(t, 4) for t in quarters])
    result = _fit(counter, limit)
    assert [m.implied_time_signature().pair for m in result] == [
        (n, 4) for n in expected
    ]
