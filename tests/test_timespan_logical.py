"""Collection union, odd coverage and regions with one contributing gesture."""

import itertools

import pytest

import abjad

zero, one, two, three, four, five = map(abjad.duration.offset, range(6))
before = abjad.Offset(one.fraction, displacement=abjad.Duration(-1, 16))
after = abjad.Offset(one.fraction, displacement=abjad.Duration(1, 16))
left = abjad.NegativeInfinity()
right = abjad.Infinity()
operations = (
    "compute_logical_or",
    "compute_logical_xor",
    "compute_exclusive_regions",
)


def _compute(items, operation):
    inventory = abjad.TimespanList(list(items))
    result = getattr(inventory, operation)()
    assert result is inventory
    return inventory


# Inputs and expected outputs are ordered endpoint pairs. Each row gives the
# input, union, parity and exactly-one regions, respectively.
a = (zero, one)
b = (one, two)
c = (two, three)
whole = (zero, three)
universe = (left, right)
grace = (before, after)
point = (one, one)
examples = {
    "empty": ([], [], [], []),
    "points": ([point, (after, after)], [], [], []),
    "point-in-sustain": ([whole, point], [whole], [whole], [whole]),
    "disjoint": ([a, c], [a, c], [a, c], [a, c]),
    "adjacent": ([a, b, c], [whole], [whole], [a, b, c]),
    "bridge": (
        [(zero, two), (one, four), (three, five)],
        [(zero, five)],
        [a, c, (four, five)],
        [a, c, (four, five)],
    ),
    "nested": ([whole, b], [whole], [a, c], [a, c]),
    "double": ([whole] * 2, [whole], [], []),
    "triple": ([whole] * 3, [whole], [whole], []),
    "quadruple": ([whole] * 4, [whole], [], []),
    "depth-one-three-one": ([whole, b, b], [whole], [whole], [a, c]),
    "staggered": (
        [whole, (one, four), (two, five)],
        [(zero, five)],
        [a, c, (four, five)],
        [a, (four, five)],
    ),
    "grace-only": ([grace], [grace], [grace], [grace]),
    "grace-point": ([grace, point], [grace], [grace], [grace]),
    "grace-touch": (
        [(before, one), (one, after)],
        [grace],
        [grace],
        [(before, one), (one, after)],
    ),
    "grace-overlap": (
        [(zero, after), (before, two)],
        [(zero, two)],
        [(zero, before), (after, two)],
        [(zero, before), (after, two)],
    ),
    "universal": ([universe], [universe], [universe], [universe]),
    "rays-touch": (
        [(left, one), (one, right)],
        [universe],
        [universe],
        [(left, one), (one, right)],
    ),
    "rays-gap": (
        [(left, before), (after, right)],
        [(left, before), (after, right)],
        [(left, before), (after, right)],
        [(left, before), (after, right)],
    ),
    "rays-and-universe": (
        [(left, after), (before, right), universe],
        [universe],
        [grace],
        [],
    ),
}


@pytest.mark.parametrize("operation", operations)
@pytest.mark.parametrize("name", examples)
def test_regions_in_every_order(name, operation):
    inputs, *outputs = examples[name]
    expected = outputs[operations.index(operation)]
    spans = [abjad.Timespan(start, stop) for start, stop in inputs]
    for order in itertools.permutations(spans):
        result = _compute(order, operation)
        assert [span.offsets() for span in result] == expected, order


@pytest.mark.parametrize("operation", operations)
def test_repeated_object_counts_each_occurrence(operation):
    span = abjad.Timespan(zero, one, annotation=["A"])
    result = _compute([span] * 3, operation)
    assert result == ([] if operation == "compute_exclusive_regions" else [span])
    if result:
        assert result[0].annotation == ["A"]


@pytest.mark.parametrize("operation", operations)
@pytest.mark.parametrize("same", [True, False], ids=["agree", "conflict"])
def test_annotation_at_shared_boundary(operation, same):
    first = abjad.Timespan(zero, one, annotation=["A"])
    second = abjad.Timespan(one, two, annotation=["A" if same else "B"])
    for order in itertools.permutations([first, second]):
        result = _compute(order, operation)
        if operation == "compute_exclusive_regions":
            assert result == [first, second]
            assert [s.annotation for s in result] == [
                first.annotation,
                second.annotation,
            ]
        else:
            assert result == [abjad.Timespan(zero, two)]
            assert result[0].annotation == (["A"] if same else None)


@pytest.mark.parametrize("operation", operations)
def test_annotated_overlapping_sources(operation):
    first = abjad.Timespan(zero, two, annotation="A")
    second = abjad.Timespan(one, three, annotation="B")
    for order in itertools.permutations([first, second]):
        result = _compute(order, operation)
        if operation == "compute_logical_or":
            assert result == [abjad.Timespan(zero, three)]
            assert result[0].annotation is None
        else:
            assert [s.offsets() for s in result] == [a, c]
            assert [s.annotation for s in result] == ["A", "B"]


@pytest.mark.parametrize("operation", operations)
def test_coincident_sources_with_different_annotations(operation):
    spans = [abjad.Timespan(zero, one, annotation=tag) for tag in "ABC"]
    for order in itertools.permutations(spans):
        result = _compute(order, operation)
        if operation == "compute_exclusive_regions":
            assert result == []
        else:
            assert result == [abjad.Timespan(zero, one)]
            assert result[0].annotation is None


@pytest.mark.parametrize("operation", operations)
def test_missing_commands(operation):
    # The 2013 interpreter added the score extent to the command inventory.
    # Only the score contributes where a default command is required.
    score = abjad.Timespan(zero, five, annotation="score")
    first = abjad.Timespan(one, three, annotation="A")
    second = abjad.Timespan(two, four, annotation="B")
    result = _compute([first, second, score], operation)
    if operation == "compute_logical_or":
        assert [s.offsets() for s in result] == [(zero, five)]
    elif operation == "compute_logical_xor":
        assert [s.offsets() for s in result] == [a, c, (four, five)]
    else:
        assert [s.offsets() for s in result] == [a, (four, five)]
        assert [s.annotation for s in result] == ["score", "score"]


class _Opaque:
    def __eq__(self, other):
        raise ValueError("Annotation comparison is undefined.")


@pytest.mark.parametrize("operation", operations[:2])
@pytest.mark.parametrize("shared", [True, False])
def test_opaque_annotations(operation, shared):
    tag = _Opaque()
    other = tag if shared else _Opaque()
    items = [abjad.Timespan(zero, one, tag), abjad.Timespan(one, two, other)]
    result = _compute(items, operation)
    assert len(result) == 1
    assert result[0].annotation is (tag if shared else None)
