"""Points mark boundaries but occupy no temporal region."""

import itertools
import operator

import pytest

import abjad

zero, one, two, three = (abjad.duration.offset(i) for i in range(4))
before = abjad.Offset(one.fraction, displacement=abjad.Duration(-1, 16))
after = abjad.Offset(one.fraction, displacement=abjad.Duration(1, 16))
sustain = abjad.Timespan(zero, two)
grace = abjad.Timespan(before, after)
point = abjad.Timespan(one, one)

# Include the two endpoints separately to expose asymmetric comparisons.
examples = {
    "interior": (sustain, one),
    "start": (sustain, zero),
    "stop": (sustain, two),
    "outside": (sustain, three),
    "grace": (grace, one),
    "displaced": (sustain, before),
    "left-ray": (abjad.Timespan(stop_offset=two), one),
    "right-ray": (abjad.Timespan(start_offset=zero), one),
    "universal": (abjad.Timespan(), one),
}


@pytest.mark.parametrize("name", examples)
@pytest.mark.parametrize("reverse", [False, True], ids=["span-first", "point-first"])
@pytest.mark.parametrize("operation", [operator.and_, operator.sub, operator.xor])
def test_binary_point_operations(name, reverse, operation):
    span, offset = examples[name]
    marker = abjad.Timespan(offset, offset)
    a, b = (marker, span) if reverse else (span, marker)
    result = operation(a, b)
    if operation is operator.and_ or (operation is operator.sub and reverse):
        assert result == []
    else:
        # Subtracting a point must not split a sustained gesture.
        assert result == [span]


@pytest.mark.parametrize("offset", [one, after], ids=["coincident", "distinct"])
@pytest.mark.parametrize("operation", [operator.and_, operator.sub, operator.xor])
def test_two_points_have_no_occupied_result(offset, operation):
    assert operation(point, abjad.Timespan(offset, offset)) == []


@pytest.mark.parametrize("name", examples)
def test_point_does_not_contribute_duration_or_conflict(name):
    span, offset = examples[name]
    marker = abjad.Timespan(offset, offset)
    assert span.overlap_with_timespan(marker) == abjad.Duration(0)
    assert marker.overlap_with_timespan(span) == abjad.Duration(0)
    assert abjad.TimespanList([span, marker]).all_are_nonoverlapping()


@pytest.mark.parametrize("name", examples)
def test_logical_and_with_point_is_empty_in_every_order(name):
    span, offset = examples[name]
    marker = abjad.Timespan(offset, offset)
    for order in itertools.permutations([span, marker, abjad.Timespan()]):
        inventory = abjad.TimespanList(list(order))
        assert inventory.compute_logical_and() is inventory
        assert inventory == [], order


def test_logical_and_of_single_point():
    assert abjad.TimespanList([point]).compute_logical_and() == []


@pytest.mark.parametrize("reverse", [False, True])
def test_logical_and_of_interior_point_and_sustain(reverse):
    items = [sustain, point]
    assert (
        abjad.TimespanList(items[::-1] if reverse else items).compute_logical_and()
        == []
    )


def test_inventory_intersection_with_point():
    inventory = abjad.TimespanList([sustain, grace, abjad.Timespan()])
    assert (inventory & point) == []


def test_inventory_subtraction_preserves_segmentation():
    inventory = abjad.TimespanList([sustain, grace])
    assert (inventory - point) == [sustain, grace]


@pytest.mark.parametrize("name", examples)
@pytest.mark.parametrize("tangent", [False, True], ids=["strict", "tangent"])
def test_partition_retains_points(name, tangent):
    span, offset = examples[name]
    marker = abjad.Timespan(offset, offset)
    inventory = abjad.TimespanList([marker, span])
    groups = inventory.partition(include_tangent_timespans=tangent)
    # Only a shared endpoint can connect a point in tangent mode.
    connected = tangent and offset in span.offsets()
    assert len(groups) == (1 if connected else 2)
    assert sorted(id(x) for group in groups for x in group) == sorted(
        map(id, inventory)
    )


@pytest.mark.parametrize("tangent", [False, True])
def test_partition_interior_point_does_not_break_overlap_chain(tangent):
    other = abjad.Timespan(after, three)
    groups = abjad.TimespanList([other, point, sustain]).partition(tangent)
    assert [list(group) for group in groups] == [[sustain, other], [point]]


@pytest.mark.parametrize("tangent", [False, True])
def test_partition_coincident_points(tangent):
    groups = abjad.TimespanList([point, point]).partition(tangent)
    assert [len(group) for group in groups] == ([2] if tangent else [1, 1])


def test_grace_extent_survives_intersection():
    assert (sustain & grace) == [grace]
    assert abjad.TimespanList([grace, sustain]).compute_logical_and() == [grace]
    assert len(abjad.TimespanList([grace, sustain]).partition()) == 1


@pytest.mark.parametrize(
    "nested", [abjad.Timespan(zero, one), abjad.Timespan(one, two)]
)
def test_tangent_point_matches_endpoint_inside_group(nested):
    inventory = abjad.TimespanList([point, nested, sustain])
    assert len(inventory.partition()) == 2
    assert inventory.partition(include_tangent_timespans=True) == (sorted(inventory),)
