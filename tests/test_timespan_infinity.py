"""Contracts for finite and unbounded musical time."""

import itertools
import operator

import pytest

import abjad

offset = abjad.duration.offset
negative = abjad.NegativeInfinity()
positive = abjad.Infinity()

# Seven elementary regions, including the two infinite tails. The reference
# calculation uses integer indices only, independent of Abjad's comparisons.
bounds = (negative, *(offset(i) for i in range(-2, 4)), positive)
forms = {
    "finite": list(itertools.combinations(range(1, 7), 2)),
    "left": [(0, i) for i in range(1, 7)],
    "right": [(i, 7) for i in range(1, 7)],
    "universe": [(0, 7)],
}


def _span(pair):
    start, stop = pair
    return abjad.Timespan(bounds[start], bounds[stop])


def _regions(timespans):
    # Preserve the existing option of returning adjacent pieces separately.
    assert isinstance(timespans, abjad.TimespanList)
    result = set()
    previous_stop = 0
    for span in timespans:
        start = bounds.index(span.start_offset)
        stop = bounds.index(span.stop_offset)
        assert previous_stop <= start < stop
        result.update(range(start, stop))
        previous_stop = stop
    return result


@pytest.mark.parametrize(
    "operation", [operator.and_, operator.or_, operator.sub, operator.xor]
)
@pytest.mark.parametrize("left, right", list(itertools.product(forms, repeat=2)))
def test_set_operations(left, right, operation):
    for a, b in itertools.product(forms[left], forms[right]):
        expected = operation(set(range(*a)), set(range(*b)))
        actual = operation(_span(a), _span(b))
        assert _regions(actual) == expected, (a, b, actual)


@pytest.mark.parametrize(
    "displacement", [None, abjad.Duration(-1, 16), abjad.Duration(1, 16)]
)
def test_extended_order(displacement):
    point = abjad.Offset(abjad.Fraction(1, 3), displacement=displacement)
    for earlier, later in [(negative, point), (point, positive), (negative, positive)]:
        assert earlier < later and earlier <= later
        assert later > earlier and later >= earlier
        assert earlier != later
        assert later != earlier
        assert not earlier > later
        assert not later < earlier
        assert not earlier >= later
        assert not later <= earlier


@pytest.mark.parametrize(
    "start, stop", [(negative, offset(2)), (offset(-2), positive), (negative, positive)]
)
def test_unbounded_endpoints(start, stop):
    span = abjad.Timespan(start, stop)
    assert span.offsets() == (start, stop)
    assert span.is_wellformed()
    assert offset(0) in span
    assert abjad.Timespan(offset(-1), offset(1)) in span
    assert span.duration() == positive


def test_default_endpoints():
    assert abjad.Timespan().offsets() == (negative, positive)


@pytest.mark.parametrize("start, stop", [(positive, positive), (negative, negative)])
def test_illegal_infinite_bounds(start, stop):
    with pytest.raises((AssertionError, ValueError)):
        abjad.Timespan(start, stop)


def test_universal_duration():
    assert abjad.Timespan().duration() == positive


def test_universal_span_contains_finite_time():
    span = abjad.Timespan()
    assert offset(1, 3) in span
    assert abjad.Timespan(offset(-1), offset(2)) in span


def test_universal_span_minus_finite_passage():
    passage = abjad.Timespan(offset(1, 4), offset(3, 4))
    result = abjad.Timespan() - passage
    assert list(result) == [
        abjad.Timespan(stop_offset=passage.start_offset),
        abjad.Timespan(start_offset=passage.stop_offset),
    ]


def test_split_universe_at_displaced_offset():
    point = abjad.Offset(abjad.Fraction(1, 4), displacement=abjad.Duration(-1, 16))
    annotation = ["voice"]
    left, right = abjad.Timespan(annotation=annotation).split_at_offset(point)
    assert left.offsets() == (negative, point)
    assert right.offsets() == (point, positive)
    assert left.annotation is right.annotation is annotation


@pytest.mark.parametrize(
    "start, stop, translated, reflected",
    [
        (negative, offset(2), (negative, offset(5, 2)), (offset(4), positive)),
        (offset(2), positive, (offset(5, 2), positive), (negative, offset(4))),
        (negative, positive, (negative, positive), (negative, positive)),
    ],
)
def test_unbounded_transformations(start, stop, translated, reflected):
    span = abjad.Timespan(start, stop)
    assert span.translate(abjad.Duration(1, 2)).offsets() == translated
    assert span.reflect(axis=offset(3)).offsets() == reflected


@pytest.mark.parametrize(
    "method, args",
    [
        ("axis", ()),
        ("reflect", ()),
        ("divide_by_proportion", ((1, 2),)),
    ],
)
@pytest.mark.parametrize("form", ["universe", "left", "right"])
def test_undefined_operations(form, method, args):
    span = _span(forms[form][0])
    with pytest.raises(ValueError):
        getattr(span, method)(*args)


def test_finite_overlap_with_universe():
    finite = abjad.Timespan(offset(1, 4), offset(3, 4))
    assert abjad.Timespan().overlap_with_timespan(finite) == abjad.Duration(1, 2)
    assert finite.overlap_with_timespan(abjad.Timespan()) == abjad.Duration(1, 2)


def test_unbounded_overlap():
    assert abjad.Timespan().overlap_with_timespan(abjad.Timespan()) == positive


def test_finite_degenerate_span():
    point = offset(1, 3)
    span = abjad.Timespan(point, point)
    assert not span.is_wellformed()
    assert span.duration() == abjad.Duration(0)
    assert span.axis() == point


def test_displaced_finite_boundaries():
    point = offset(1, 4)
    earlier = abjad.Offset(point.fraction, displacement=abjad.Duration(-1, 16))
    later = abjad.Offset(point.fraction, displacement=abjad.Duration(1, 16))
    span = abjad.Timespan(earlier, later)
    assert span.is_wellformed()
    assert point in span
    assert [x.offsets() for x in span.split_at_offset(point)] == [
        (earlier, point),
        (point, later),
    ]


def test_reflection_across_zero():
    axis = offset(0)
    for span in [
        abjad.Timespan(offset(1), offset(3)),
        abjad.Timespan(start_offset=offset(1)),
    ]:
        reflected = span.reflect(axis)
        assert reflected.stop_offset == offset(-1)
        assert reflected.reflect(axis) == span


def test_split_universe_at_multiple_offsets():
    points = [offset(-1), offset(2)]
    pieces = abjad.Timespan().split_at_offsets(points)
    assert [piece.offsets() for piece in pieces] == [
        (negative, points[0]),
        tuple(points),
        (points[1], positive),
    ]


# Inventory bounds use indices into bounds. The finite example spans four
# units but occupies only two. A point retains its location even at length zero.
inventories = {
    "empty": ([], None, abjad.Duration(0), None),
    "point": ([(4, 4)], (4, 4), abjad.Duration(0), offset(1)),
    "gapped": ([(5, 6), (2, 3)], (2, 6), abjad.Duration(4), offset(1)),
    "left": ([(0, 3), (2, 5)], (0, 5), positive, None),
    "right": ([(4, 7), (2, 3)], (2, 7), positive, None),
    "two-rays": ([(5, 7), (0, 2)], (0, 7), positive, None),
    "universe": ([(0, 7)], (0, 7), positive, None),
}


def _inventory(name):
    return abjad.TimespanList([_span(pair) for pair in inventories[name][0]])


@pytest.mark.parametrize("name", inventories)
@pytest.mark.parametrize(
    "method", ["start_offset", "stop_offset", "timespan", "duration", "axis"]
)
def test_inventory_extent(name, method):
    _, extent, duration, axis = inventories[name]
    expected = {
        "start_offset": None if extent is None else bounds[extent[0]],
        "stop_offset": None if extent is None else bounds[extent[1]],
        "timespan": None if extent is None else _span(extent),
        "duration": duration,
        "axis": axis,
    }[method]
    actual = getattr(_inventory(name), method)()
    assert actual == expected
    assert type(actual) is type(expected)


@pytest.mark.parametrize(
    "name, gaps",
    [
        ("empty", []),
        ("gapped", [(3, 5)]),
        ("left", []),
        ("right", [(3, 4)]),
        ("two-rays", [(2, 5)]),
        ("universe", []),
    ],
)
def test_inventory_internal_gaps(name, gaps):
    inventory = _inventory(name)
    result = ~inventory
    assert isinstance(result, abjad.TimespanList)
    assert list(result) == [_span(pair) for pair in gaps]
    assert inventory == _inventory(name)


def test_inventory_overlap_factor_in_finite_windows():
    # Count occupied unit regions independently, with multiplicity.
    pairs = list(itertools.chain.from_iterable(forms.values()))
    for size in range(3):
        for group in itertools.combinations_with_replacement(pairs, size):
            inventory = abjad.TimespanList([_span(pair) for pair in group])
            for window in forms["finite"]:
                regions = set(range(*window))
                total = sum(len(regions.intersection(range(*pair))) for pair in group)
                expected = abjad.Fraction(total, len(regions))
                actual = inventory.compute_overlap_factor(_span(window))
                assert actual == expected, (group, window, actual, expected)


def test_inventory_implicit_finite_window():
    assert _inventory("gapped").compute_overlap_factor() == abjad.Fraction(1, 2)


@pytest.mark.parametrize(
    "name", ["empty", "point", "left", "right", "two-rays", "universe"]
)
def test_inventory_undefined_implicit_window(name):
    with pytest.raises(ValueError):
        _inventory(name).compute_overlap_factor()


@pytest.mark.parametrize("window", [(3, 3), (0, 3), (3, 7), (0, 7)])
@pytest.mark.parametrize("name", ["empty", "gapped", "universe"])
def test_inventory_undefined_explicit_window(name, window):
    with pytest.raises(ValueError):
        _inventory(name).compute_overlap_factor(_span(window))
