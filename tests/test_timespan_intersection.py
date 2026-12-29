"""Symmetric intersection reconciles annotations. Clipping retains each source."""

import itertools

import pytest

import abjad

zero, one, two, three = map(abjad.duration.offset, range(4))
before = abjad.Offset(one.fraction, displacement=abjad.Duration(-1, 16))
after = abjad.Offset(one.fraction, displacement=abjad.Duration(1, 16))
left = abjad.NegativeInfinity()
right = abjad.Infinity()
modes = ("binary", "collective", "clip")


def _intersect(mode, source, window):
    if mode == "binary":
        result = source & window
        assert isinstance(result, abjad.TimespanList)
        return result
    if mode == "collective":
        inventory = abjad.TimespanList([source, window])
        assert inventory.compute_logical_and() is inventory
    else:
        inventory = abjad.TimespanList([source])
        assert (inventory & window) is inventory
    return inventory


# Each row gives two input intervals and their shared temporal extent.
examples = {
    "partial": ((zero, two), (one, three), (one, two)),
    "nested": ((zero, three), (one, two), (one, two)),
    "coincident": ((zero, one), (zero, one), (zero, one)),
    "disjoint": ((zero, one), (two, three), None),
    "touch": ((zero, one), (one, two), None),
    "point": ((zero, two), (one, one), None),
    "grace-overlap": ((zero, after), (before, two), (before, after)),
    "grace-touch": ((before, one), (one, after), None),
    "rays": ((left, two), (one, right), (one, two)),
    "left": ((left, one), (left, two), (left, one)),
    "right": ((one, right), (two, right), (two, right)),
    "universal": ((left, right), (left, right), (left, right)),
}


@pytest.mark.parametrize("mode", modes)
@pytest.mark.parametrize("name", examples)
def test_intersection_geometry_and_provenance(mode, name):
    a, b, expected = examples[name]
    first = abjad.Timespan(*a, annotation=["violin"])
    second = abjad.Timespan(*b, annotation=["viola"])
    for source, window in ((first, second), (second, first)):
        result = _intersect(mode, source, window)
        if expected is None:
            assert result == []
        else:
            assert [span.offsets() for span in result] == [expected]
            assert result[0].annotation is (
                source.annotation if mode == "clip" else None
            )


class _Opaque:
    def __eq__(self, other):
        raise ValueError("No equality comparison available.")

    def __deepcopy__(self, memo):
        raise AssertionError("Copied an opaque annotation.")


@pytest.mark.parametrize("mode", modes)
@pytest.mark.parametrize(
    "case",
    [
        "missing",
        "equal-lists",
        "shared-list",
        "opaque",
        "shared-opaque",
        "notes",
        "shared-note",
    ],
)
def test_annotation_ownership(mode, case):
    if case == "missing":
        a, b = ["A"], None
    elif case == "equal-lists":
        a, b = ["A"], ["A"]
    elif case == "shared-list":
        a = b = ["A"]
    elif case == "opaque":
        a, b = _Opaque(), _Opaque()
    elif case == "shared-opaque":
        a = b = _Opaque()
    elif case == "notes":
        a, b = abjad.Note("c'4"), abjad.Note("d'4")
    else:
        a = b = abjad.Note("c'4")
    first = abjad.Timespan(zero, two, annotation=a)
    second = abjad.Timespan(one, three, annotation=b)
    for source, window in ((first, second), (second, first)):
        result = _intersect(mode, source, window)
        assert [span.offsets() for span in result] == [(one, two)]
        tag = result[0].annotation
        if mode == "clip":
            assert tag is source.annotation
        elif case == "equal-lists":
            assert tag is a or tag is b
        elif a is b:
            assert tag is a
        else:
            assert tag is None
    assert first.annotation is a and second.annotation is b


@pytest.mark.parametrize("case", ["agree", "conflict", "missing", "opaque"])
def test_collective_provenance_in_every_order(case):
    common = ["A"]
    tags = [
        common,
        common,
        {"agree": ["A"], "conflict": ["B"], "missing": None, "opaque": _Opaque()}[case],
    ]
    spans = [
        abjad.Timespan(left, after, annotation=tags[0]),
        abjad.Timespan(before, right, annotation=tags[1]),
        abjad.Timespan(zero, two, annotation=tags[2]),
    ]
    for order in itertools.permutations(spans):
        inventory = abjad.TimespanList(list(order))
        assert inventory.compute_logical_and() is inventory
        assert [s.offsets() for s in inventory] == [(before, after)]
        if case == "agree":
            assert any(inventory[0].annotation is tag for tag in tags)
        else:
            assert inventory[0].annotation is None


def test_clipping_preserves_coincident_components_and_multiplicity():
    violin = abjad.Note("c'4")
    viola = abjad.Note("d'4")
    a = abjad.Timespan(left, two, annotation=violin)
    b = abjad.Timespan(zero, right, annotation=viola)
    point = abjad.Timespan(one, one, annotation=["marker"])
    inventory = abjad.TimespanList([b, point, a, b])
    window = abjad.Timespan(before, after, annotation=_Opaque())
    assert (inventory & window) is inventory
    assert [s.offsets() for s in inventory] == [(before, after)] * 3
    assert sum(s.annotation is violin for s in inventory) == 1
    assert sum(s.annotation is viola for s in inventory) == 2


def test_clipped_fragment_shares_mutable_source_annotation():
    tag = ["A"]
    source = abjad.Timespan(zero, two, annotation=tag)
    window = abjad.Timespan(one, three, annotation=["B"])
    result = abjad.TimespanList([source]) & window
    result[0].annotation.append("C")
    assert source.annotation == ["A", "C"]
    assert window.annotation == ["B"]


def test_geometry_operations_do_not_compare_annotations():
    comparisons = []

    class Annotation:
        def __eq__(self, other):
            comparisons.append(other)
            return True

    source = abjad.Timespan(zero, two, annotation=Annotation())
    window = abjad.Timespan(one, three, annotation=Annotation())
    assert source.overlap_with_timespan(window) == abjad.Duration(1)
    assert (source - window)[0].annotation is source.annotation
    assert (abjad.TimespanList([source]) & window)[0].annotation is source.annotation
    assert comparisons == []
