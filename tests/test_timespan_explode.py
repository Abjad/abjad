"""Temporal conflict, load arithmetic and allocation in TimespanList.explode()."""

import itertools

import pytest

import abjad

zero, one, two, three, four = (abjad.duration.offset(i) for i in range(5))
before = abjad.Offset(one.fraction, displacement=abjad.Duration(-1, 16))
after = abjad.Offset(one.fraction, displacement=abjad.Duration(1, 16))
left = abjad.NegativeInfinity()
right = abjad.Infinity()


def _explode(pairs, count=None):
    spans = [abjad.Timespan(a, b) for a, b in pairs]
    inventory = abjad.TimespanList(spans[:])
    layers = inventory.explode(inventory_count=count)
    assert isinstance(layers, tuple)
    assert all(isinstance(layer, abjad.TimespanList) for layer in layers)
    assert list(map(id, inventory)) == list(map(id, spans))
    positions = {id(span): i for i, span in enumerate(spans)}
    groups = [[positions[id(span)] for span in layer] for layer in layers]
    assert sorted(i for group in groups for i in group) == list(range(len(spans)))
    if count is not None:
        assert len(groups) == count
    return groups


# Expected layer counts for pairs are independent of allocation strategy.
pairs = {
    "finite-touch": ([(zero, one), (one, two)], 1),
    "finite-overlap": ([(zero, two), (one, three)], 2),
    "finite-duplicate": ([(zero, one)] * 2, 2),
    "displaced-touch": ([(zero, before), (before, two)], 1),
    "displaced-gap": ([(zero, before), (after, two)], 1),
    "displaced-overlap": ([(zero, after), (before, two)], 2),
    "grace-touch": ([(before, one), (one, after)], 1),
    "grace-duplicate": ([(before, after)] * 2, 2),
    "grace-in-sustain": ([(zero, two), (before, after)], 2),
    "point-in-sustain": ([(zero, two), (one, one)], 1),
    "point-at-start": ([(zero, two), (zero, zero)], 1),
    "point-at-stop": ([(zero, two), (two, two)], 1),
    "point-in-grace": ([(before, after), (one, one)], 1),
    "point-duplicate": ([(one, one)] * 2, 1),
    "rays-touch": ([(left, one), (one, right)], 1),
    "rays-overlap": ([(left, two), (one, right)], 2),
    "rays-grace-overlap": ([(left, after), (before, right)], 2),
    "universal-duplicate": ([(left, right)] * 2, 2),
    "universal-grace": ([(left, right), (before, after)], 2),
    "universal-point": ([(left, right), (one, one)], 1),
}


@pytest.mark.parametrize("name", pairs)
@pytest.mark.parametrize("reverse", [False, True], ids=["forward", "reverse"])
def test_temporal_conflict(name, reverse):
    items, expected = pairs[name]
    groups = _explode(items[::-1] if reverse else items)
    assert len(groups) == expected
    assert all(groups)


@pytest.mark.parametrize("count", [None, 1, 3])
def test_empty(count):
    assert _explode([], count) == [[] for _ in range(count or 0)]


@pytest.mark.parametrize(
    "name",
    ["point-duplicate", "grace-duplicate", "rays-overlap", "universal-duplicate"],
)
def test_single_layer_retains_every_occurrence(name):
    items, _ = pairs[name]
    assert _explode(items, 1) == [[0, 1]]


@pytest.mark.parametrize(
    "items, expected",
    [
        pytest.param(
            [(zero, two), (zero, one), (two, three)], [[0], [1, 2]], id="finite-load"
        ),
        pytest.param(
            [(zero, three), (left, one), (three, four)],
            [[0, 2], [1]],
            id="unbounded-load",
        ),
        pytest.param(
            [(left, one), (left, zero), (zero, two), (two, three)],
            [[0, 3], [1, 2]],
            id="finite-load-after-rays",
        ),
        pytest.param(
            [(zero, two), (zero, after), (before, three)],
            [[0], [1, 2]],
            id="least-forced-overlap",
        ),
        pytest.param(
            [(one, four), (zero, one), (before, one)],
            [[0, 2], [1]],
            id="avoid-grace-conflict",
        ),
        pytest.param(
            [(zero, three), (two, four), (two, four)],
            [[0, 2], [1]],
            id="least-positive-overlap",
        ),
        pytest.param(
            [(before, one), (before, after), (one, after), (before, after)],
            [[0, 2], [1, 3]],
            id="fewest-grace-conflicts",
        ),
    ],
)
def test_two_layer_priorities(items, expected):
    # Compare memberships independently of layer numbering.
    assert sorted(_explode(items, 2)) == expected


# Count occupancy in elementary regions using boundary indices alone.
# Equal indices denote a point, while distinct indices can share metrical time.
def _check_allocation(bounds, intervals, count):
    occupied = [set(range(start, stop)) for start, stop in intervals]
    depth = max(sum(i in region for region in occupied) for i in range(len(bounds) - 1))
    minimum = max(int(bool(intervals)), depth)
    items = [(bounds[start], bounds[stop]) for start, stop in intervals]
    groups = _explode(items, count)
    assert len(groups) == (count or minimum), (intervals, groups)
    for group in groups:
        assert group == sorted(group), (intervals, groups)
        if count is None or count >= minimum:
            for i, j in itertools.combinations(group, 2):
                assert occupied[i].isdisjoint(occupied[j]), (intervals, groups)


@pytest.mark.parametrize("count", [None, 2, 3])
def test_finite_allocation(count):
    bounds = [zero, one, two, three, four]
    intervals = itertools.combinations(range(len(bounds)), 2)
    for order in itertools.permutations(intervals, 4):
        _check_allocation(bounds, order, count)


# Each repair of the reversed chain must put later material before earlier
# material in the returned layers to preserve the caller's input order.
chain = [(2, 3), (1, 3), (0, 1), (0, 2)]


@pytest.mark.parametrize("count", [None, 2, 3])
@pytest.mark.parametrize(
    "bounds, intervals",
    [
        pytest.param([zero, one, two, three], chain, id="reversed"),
        pytest.param([left, one, two, right], chain, id="rays"),
        pytest.param([zero, before, after, two], chain, id="grace-conflict"),
        pytest.param([left, before, after, right], chain, id="displaced-rays"),
        pytest.param([zero, one, two, three], [(1, 1), *chain], id="point-first"),
        pytest.param([before, one, after], [(0, 0), (1, 1), (2, 2)], id="points"),
        pytest.param(
            [left, zero, one, right], [(0, 3), (1, 2), (1, 2)], id="duplicates"
        ),
        pytest.param(
            [zero, one, two, three], [(0, 1), (1, 2), (2, 3), (0, 3)], id="spare-layer"
        ),
    ],
)
def test_allocation_and_relative_order(bounds, intervals, count):
    _check_allocation(bounds, intervals, count)


# These assignments pin historical behavior and fixed-layer seeding. Always
# allocating chronologically would change even successful distributions.
@pytest.mark.parametrize(
    "items, count, expected",
    [
        pytest.param(
            [(zero, one), (zero, two), (three, four), (one, three)],
            None,
            [[0, 2, 3], [1]],
            id="minimum",
        ),
        pytest.param(
            [(zero, one), (zero, two), (two, three), (one, two)],
            2,
            [[1], [0, 2, 3]],
            id="exact",
        ),
        pytest.param(
            [(zero, one), (zero, two), (two, three), (one, three)],
            3,
            [[2], [1], [0, 3]],
            id="spare",
        ),
        pytest.param(
            [(two, four), (zero, three), (one, four), (zero, two)],
            2,
            [[1], [0, 2, 3]],
            id="unavoidable-overlap",
        ),
        pytest.param(
            [(two, three), (one, three), (zero, one), (zero, two)],
            5,
            [[], [3], [2], [1], [0]],
            id="empty-layer",
        ),
    ],
)
def test_preserve_historical_assignment(items, count, expected):
    assert _explode(items, count) == expected
