"""Binary set operations preserve canonical geometry and musical provenance."""

import itertools
import operator

import pytest

import abjad

zero, one, two, three = map(abjad.duration.offset, range(4))
before = abjad.Offset(one.fraction, displacement=abjad.Duration(-1, 16))
after = abjad.Offset(one.fraction, displacement=abjad.Duration(1, 16))
left = abjad.NegativeInfinity()
right = abjad.Infinity()
bounds = (left, zero, before, one, after, two, right)
intervals = [(i, j) for i in range(6) for j in range(max(1, i), 7)]
operations = (operator.or_, operator.xor, operator.sub)


@pytest.mark.parametrize("operation", operations)
def test_binary_geometry(operation):
    # Use sets of elementary regions to calculate maximal connected runs.
    spans = {(i, j): abjad.Timespan(bounds[i], bounds[j]) for i, j in intervals}
    for a, b in itertools.product(intervals, repeat=2):
        occupied = operation(set(range(*a)), set(range(*b)))
        starts = [i for i in sorted(occupied) if i - 1 not in occupied]
        stops = [i + 1 for i in sorted(occupied) if i + 1 not in occupied]
        expected = [(bounds[i], bounds[j]) for i, j in zip(starts, stops, strict=True)]
        result = operation(spans[a], spans[b])
        assert isinstance(result, abjad.TimespanList)
        assert [span.offsets() for span in result] == expected, (a, b)


@pytest.mark.parametrize("operation", [operator.or_, operator.xor])
def test_binary_matches_collection(operation):
    for first, second in itertools.product(intervals, repeat=2):
        a = abjad.Timespan(bounds[first[0]], bounds[first[1]], annotation=["A"])
        b = abjad.Timespan(bounds[second[0]], bounds[second[1]], annotation=["B"])
        inventory = abjad.TimespanList([a, b])
        if operation is operator.or_:
            expected = inventory.compute_logical_or()
        else:
            expected = inventory.compute_logical_xor()
        result = operation(a, b)
        assert result == expected, (first, second)
        for actual, reference in zip(result, expected, strict=True):
            assert actual.annotation is reference.annotation, (first, second)


# Rows give the two sources and expected provenance in chronological order.
# A dash marks a fused region with incompatible contributors.
examples = {
    "disjoint": ((zero, one), (two, three), "AB", "AB"),
    "touch": ((zero, one), (one, two), "-", "-"),
    "overlap": ((zero, two), (one, three), "-", "AB"),
    "nested": ((zero, three), (one, two), "-", "AA"),
    "coincident": ((zero, one), (zero, one), "-", ""),
    "point": ((zero, two), (one, one), "A", "A"),
    "two-points": ((zero, zero), (one, one), "", ""),
    "grace-overlap": ((zero, after), (before, two), "-", "AB"),
    "grace-gap": ((zero, before), (after, two), "AB", "AB"),
    "grace-touch": ((before, one), (one, after), "-", "-"),
    "unbounded": ((left, two), (one, right), "-", "AB"),
    "universal": ((left, right), (before, after), "-", "AA"),
}


@pytest.mark.parametrize("name", examples)
@pytest.mark.parametrize("operation", [operator.or_, operator.xor])
def test_provenance_in_both_orders(name, operation):
    first, second, union, parity = examples[name]
    tags = {"A": ["violin"], "B": ["viola"], "-": None}
    a = abjad.Timespan(*first, annotation=tags["A"])
    b = abjad.Timespan(*second, annotation=tags["B"])
    expected = union if operation is operator.or_ else parity
    for arguments in ((a, b), (b, a)):
        result = operation(*arguments)
        assert len(result) == len(expected)
        for span, key in zip(result, expected, strict=True):
            assert span.annotation is tags[key]
    assert a.annotation is tags["A"] and b.annotation is tags["B"]


@pytest.mark.parametrize("name", examples)
def test_subtraction_preserves_left_annotation(name):
    first, second, _, _ = examples[name]
    a = abjad.Timespan(*first, annotation=["violin"])
    b = abjad.Timespan(*second, annotation=["viola"])
    for source, mask in ((a, b), (b, a)):
        for fragment in source - mask:
            assert fragment.annotation is source.annotation


@pytest.mark.parametrize("operation", [operator.or_, operator.xor])
@pytest.mark.parametrize("shared", [False, True])
def test_agreeing_annotations_on_adjacent_gestures(operation, shared):
    tag = ["violin"]
    other = tag if shared else tag.copy()
    a = abjad.Timespan(zero, one, annotation=tag)
    b = abjad.Timespan(one, two, annotation=other)
    for arguments in ((a, b), (b, a)):
        result = operation(*arguments)
        assert [s.offsets() for s in result] == [(zero, two)]
        assert result[0].annotation == tag
        assert result[0].annotation is tag or result[0].annotation is other


class _Noncopyable:
    def __deepcopy__(self, memo):
        raise AssertionError("Copied a musical annotation.")


@pytest.mark.parametrize("operation", operations)
def test_disjoint_noncopyable_annotations(operation):
    a = abjad.Timespan(zero, one, annotation=_Noncopyable())
    b = abjad.Timespan(two, three, annotation=_Noncopyable())
    result = operation(a, b)
    expected = [a] if operation is operator.sub else [a, b]
    assert result == expected
    for span, source in zip(result, expected, strict=True):
        assert span.annotation is source.annotation


@pytest.mark.parametrize("operation", operations)
def test_component_identity(operation):
    note = abjad.Note("c'4")
    gesture = abjad.Timespan(zero, one, annotation=note)
    window = abjad.Timespan(two, three)
    assert operation(gesture, window)[0].annotation is note
