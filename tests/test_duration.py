import copy
import operator

import pytest

import abjad


def test_duration_Duration___abs__():

    assert abs(abjad.Duration(-1, 4)) == abjad.Duration(1, 4)


def test_duration_Duration___add__():

    duration = abjad.Duration(1, 4) + abjad.Duration(2, 4)
    assert duration == abjad.Duration(3, 4)

    durations = abjad.duration.durations([(1, 8), (2, 8), (3, 8)])
    assert sum(durations) == abjad.Duration(3, 4)


def test_duration_Duration___eq__():

    assert abjad.Duration(1, 4) == abjad.Duration(1, 4)
    assert abjad.Duration(1, 4) == abjad.Duration(2, 8)
    assert not abjad.Duration(1, 4) == abjad.Fraction(1, 4)


def test_duration_Duration___ge__():

    assert abjad.Duration(1, 4) >= abjad.Duration(1, 4)


def test_duration_Duration___gt__():

    assert abjad.Duration(2, 4) > abjad.Duration(1, 4)


def test_duration_Duration___le__():

    assert abjad.Duration(1, 4) <= abjad.Duration(1, 4)


def test_duration_Duration___lt__():

    assert abjad.Duration(1, 4) < abjad.Duration(2, 4)


def test_duration_Duration___ne__():

    assert abjad.Duration(1, 4) != abjad.Duration(2, 4)
    assert abjad.Duration(1, 4) != abjad.Fraction(1, 4)


def test_duration_Duration___neg__():

    assert -abjad.Duration(1, 4) == abjad.Duration(-1, 4)
    assert -abjad.Duration(-1, 4) == abjad.Duration(1, 4)


def test_duration_Duration___rmul__():

    assert 3 * abjad.Duration(1, 4) == abjad.Duration(3, 4)


def test_duration_Duration___sub__():

    result = abjad.Duration(5, 4) - abjad.Duration(4, 4)
    assert result == abjad.Duration(1, 4)

    result = abjad.Duration(4, 4) - abjad.Duration(5, 4)
    assert result == abjad.Duration(-1, 4)


def test_duration_Duration___truediv__():

    result = abjad.Duration(3, 4) / abjad.Duration(1, 4)
    assert result == abjad.Fraction(3, 1)

    result = abjad.Duration(3, 4) / abjad.Fraction(1, 4)
    assert result == abjad.Duration(3, 1)

    result = abjad.Duration(3, 4) / abjad.Duration(3, 1)
    assert result == abjad.Fraction(1, 4)

    result = abjad.Duration(3, 4) / abjad.Fraction(3, 1)
    assert result == abjad.Duration(1, 4)


@pytest.mark.parametrize(
    "duration",
    [abjad.Duration(-1, 4), abjad.Duration(0), abjad.Duration(1, 4)],
    ids=["negative", "zero", "positive"],
)
@pytest.mark.parametrize(
    "bound, rank",
    [(abjad.NegativeInfinity(), -1), (abjad.Infinity(), 1)],
    ids=["lower", "upper"],
)
@pytest.mark.parametrize(
    "reverse", [False, True], ids=["duration-first", "bound-first"]
)
@pytest.mark.parametrize(
    "compare",
    [operator.lt, operator.le, operator.gt, operator.ge, operator.eq, operator.ne],
)
def test_duration_infinity_comparison(duration, bound, rank, reverse, compare):
    # All finite durations occupy rank zero between the two bounds.
    if reverse:
        assert compare(bound, duration) is compare(rank, 0)
    else:
        assert compare(duration, bound) is compare(0, rank)


def test_duration_infinity_large_finite_values():
    # These durations are finite even though their magnitudes exceed float range.
    huge = abjad.Duration(10**400)
    assert abjad.NegativeInfinity() < -huge < huge < abjad.Infinity()


def test_duration_infinity_sort():
    lower = abjad.NegativeInfinity()
    upper = abjad.Infinity()
    short = abjad.Duration(1, 4)
    long = abjad.Duration(2**60 + 1, 2**62)
    assert sorted([long, lower, upper, short]) == [lower, short, long, upper]


@pytest.mark.parametrize("extreme", [min, max])
def test_duration_infinity_timespan_extrema(extreme):
    offset = abjad.duration.offset
    spans = [
        abjad.Timespan(offset(0), offset(1, 4)),
        abjad.Timespan(start_offset=offset(1)),
    ]
    expected = abjad.Duration(1, 4) if extreme is min else abjad.Infinity()
    assert extreme(span.duration() for span in spans) == expected


def test_duration_Offset___copy__():

    offset_1 = abjad.Offset(
        abjad.Fraction(1, 4),
        displacement=abjad.Duration(-1, 16),
    )
    offset_2 = copy.copy(offset_1)

    assert offset_1 == offset_2
    assert offset_1 is not offset_2


def test_duration_Offset___deepcopy__():

    offset_1 = abjad.Offset(
        abjad.Fraction(1, 4),
        displacement=abjad.Duration(-1, 16),
    )
    offset_2 = copy.deepcopy(offset_1)

    assert offset_1 == offset_2
    assert offset_1 is not offset_2


def test_duration_Offset___eq__():

    # With equal numerators, denominators and displacement:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))
    offset_2 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))

    assert offset_1 == offset_1
    assert offset_1 == offset_2
    assert offset_2 == offset_1
    assert offset_2 == offset_2

    # With equal numerators and denominators but differing grace displacements:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 8))
    offset_2 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))

    assert offset_1 == offset_1
    assert not offset_1 == offset_2
    assert not offset_2 == offset_1
    assert offset_2 == offset_2

    # With differing numerators and denominators. Ignores grace displacements:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4))
    offset_2 = abjad.Offset(abjad.Fraction(1, 2), displacement=abjad.Duration(-99))

    assert offset_1 == offset_1
    assert not offset_1 == offset_2
    assert not offset_2 == offset_1
    assert offset_2 == offset_2


def test_duration_Offset___ge__():

    # With equal numerators, denominators and displacement:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))
    offset_2 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))

    assert offset_1 >= offset_1
    assert offset_1 >= offset_2
    assert offset_2 >= offset_1
    assert offset_2 >= offset_2

    # With equal numerators and denominators but differing grace displacements:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 8))
    offset_2 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))

    assert offset_1 >= offset_1
    assert not offset_1 >= offset_2
    assert offset_2 >= offset_1
    assert offset_2 >= offset_2

    # With differing numerators and denominators. Ignores grace displacements:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4))
    offset_2 = abjad.Offset(abjad.Fraction(1, 2), displacement=abjad.Duration(-99))

    assert offset_1 >= offset_1
    assert not offset_1 >= offset_2
    assert offset_2 >= offset_1
    assert offset_2 >= offset_2


def test_duration_Offset___gt__():

    # With equal numerators, denominators and displacement:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))
    offset_2 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))

    assert not offset_1 > offset_1
    assert not offset_1 > offset_2
    assert not offset_2 > offset_1
    assert not offset_2 > offset_2

    # With equal numerators and denominators but differing grace displacements:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 8))
    offset_2 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))

    assert not offset_1 > offset_1
    assert not offset_1 > offset_2
    assert offset_2 > offset_1
    assert not offset_2 > offset_2

    # With differing numerators and denominators. Ignores grace displacements:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4))
    offset_2 = abjad.Offset(abjad.Fraction(1, 2), displacement=abjad.Duration(-99))

    assert not offset_1 > offset_1
    assert not offset_1 > offset_2
    assert offset_2 > offset_1
    assert not offset_2 > offset_2


def test_duration_Offset_zero_displacement():
    fraction = abjad.Fraction(1, 4)
    plain = abjad.Offset(fraction)
    explicit = abjad.Offset(fraction, displacement=abjad.Duration(0))
    assert explicit == plain
    assert explicit.displacement is None
    assert explicit.duration() == plain.duration()
    assert repr(explicit) == repr(plain)


def test_duration_Offset___hash__():
    fraction = abjad.Fraction(1, 4)
    plain = abjad.Offset(fraction)
    explicit = abjad.Offset(fraction, displacement=abjad.Duration(0))
    assert hash(plain) == hash(explicit)
    assert len({plain, explicit}) == 1
    assert {plain: "beat"}[explicit] == "beat"
    assert {explicit: "beat"}[plain] == "beat"


def test_duration_Offset_displaced_keys():
    fraction = abjad.Fraction(1, 4)
    before = abjad.Offset(fraction, displacement=abjad.Duration(-1, 16))
    beat = abjad.Offset(fraction)
    after = abjad.Offset(fraction, displacement=abjad.Duration(1, 16))
    assert before < beat < after
    assert len({before, beat, after}) == 3
    equivalent = abjad.Offset(fraction, displacement=abjad.Duration(2, 32))
    assert {after: "grace"}[equivalent] == "grace"


def test_duration_Offset_shared_boundary():
    start = abjad.duration.offset(0)
    middle = abjad.duration.offset(1, 4)
    explicit = abjad.Offset(middle.fraction, displacement=abjad.Duration(0))
    stop = abjad.duration.offset(1, 2)
    spans = abjad.TimespanList(
        [abjad.Timespan(start, middle), abjad.Timespan(explicit, stop)]
    )
    assert spans.count_offsets().sorted_offset_to_count == {
        start: 1,
        middle: 2,
        stop: 1,
    }


def test_duration_Offset___le__():

    # With equal numerators, denominators and displacement:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))
    offset_2 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))

    assert offset_1 <= offset_1
    assert offset_1 <= offset_2
    assert offset_2 <= offset_1
    assert offset_2 <= offset_2

    # With equal numerators and denominators but differing grace displacements:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 8))
    offset_2 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))

    assert offset_1 <= offset_1
    assert offset_1 <= offset_2
    assert not offset_2 <= offset_1
    assert offset_2 <= offset_2

    # With differing numerators and denominators. Ignores grace displacements:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4))
    offset_2 = abjad.Offset(abjad.Fraction(1, 2), displacement=abjad.Duration(-99))

    assert offset_1 <= offset_1
    assert offset_1 <= offset_2
    assert not offset_2 <= offset_1
    assert offset_2 <= offset_2


def test_duration_Offset___lt__():

    # With equal numerators, denominators and displacement:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))
    offset_2 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))

    assert not offset_1 < offset_1
    assert not offset_1 < offset_2
    assert not offset_2 < offset_1
    assert not offset_2 < offset_2

    # With equal numerators and denominators but differing nonzero grace displacements:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 8))
    offset_2 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))

    assert not offset_1 < offset_1
    assert offset_1 < offset_2
    assert not offset_2 < offset_1
    assert not offset_2 < offset_2

    # With equal numerators and denominators but differing zero-valued displacement:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 8))
    offset_2 = abjad.Offset(abjad.Fraction(1, 4))

    assert not offset_1 < offset_1
    assert offset_1 < offset_2
    assert not offset_2 < offset_1
    assert not offset_2 < offset_2

    # With differing numerators and denominators. Ignores grace displacements:
    offset_1 = abjad.Offset(abjad.Fraction(1, 4))
    offset_2 = abjad.Offset(abjad.Fraction(1, 2), displacement=abjad.Duration(-99))

    assert not offset_1 < offset_1
    assert offset_1 < offset_2
    assert not offset_2 < offset_1
    assert not offset_2 < offset_2


def test_duration_Offset___sub__():

    # Offset taken from offset returns duration:
    offset_1 = abjad.Offset(abjad.Fraction(2))
    offset_2 = abjad.Offset(abjad.Fraction(1, 2))
    assert offset_1 - offset_2 == abjad.Duration(3, 2)

    # Duration taken from offset returns another offset:
    offset = abjad.Offset(abjad.Fraction(2))
    duration = abjad.Duration(1, 2)
    assert offset - duration == abjad.Offset(abjad.Fraction(3, 2))
