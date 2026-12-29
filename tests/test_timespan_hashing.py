"""Timespan equality and hashing depend only on the complete endpoints."""

import itertools

import pytest

import abjad

zero = abjad.duration.offset(0)
one = abjad.duration.offset(1)
before = abjad.Offset(one.fraction, displacement=abjad.Duration(-1, 16))
after = abjad.Offset(one.fraction, displacement=abjad.Duration(1, 16))
left = abjad.NegativeInfinity()
right = abjad.Infinity()

bounds = {
    "finite": (zero, one),
    "point": (one, one),
    "displaced-stop": (zero, before),
    "displaced-start": (before, one),
    "grace": (before, after),
    "left-ray": (left, one),
    "right-ray": (one, right),
    "universal": (left, right),
}


@pytest.mark.parametrize("name", bounds)
def test_annotation_does_not_affect_equality(name):
    start, stop = bounds[name]
    plain = abjad.Timespan(start, stop)
    first = abjad.Timespan(start, stop, annotation="A")
    second = abjad.Timespan(start, stop, annotation=["B"])
    assert plain == first == second == plain


@pytest.mark.parametrize("name", bounds)
def test_equal_timespans_have_equal_hashes(name):
    start, stop = bounds[name]
    first = abjad.Timespan(start, stop, annotation="A")
    second = abjad.Timespan(start, stop, annotation="B")
    assert hash(first) == hash(second) == hash(abjad.Timespan(start, stop))


@pytest.mark.parametrize("name", bounds)
def test_set_collapses_equal_timespans(name):
    start, stop = bounds[name]
    first = abjad.Timespan(start, stop, annotation="A")
    second = abjad.Timespan(start, stop, annotation="B")
    assert len({first, second}) == 1


@pytest.mark.parametrize("name", bounds)
def test_dictionary_accepts_equivalent_keys(name):
    start, stop = bounds[name]
    first = abjad.Timespan(start, stop, annotation="A")
    second = abjad.Timespan(start, stop, annotation="B")
    mapping = {first: 1}
    assert mapping[second] == 1
    mapping[second] = 2
    assert len(mapping) == 1
    assert mapping[first] == 2


@pytest.mark.parametrize("name", bounds)
def test_mutating_annotation_preserves_key(name):
    start, stop = bounds[name]
    annotation = ["A"]
    span = abjad.Timespan(start, stop, annotation=annotation)
    original = hash(span)
    mapping = {span: 1}
    annotation.append("B")
    assert hash(span) == original
    assert mapping[span] == mapping[abjad.Timespan(start, stop)] == 1


def test_distinct_complete_endpoints_remain_distinct_keys():
    spans = [abjad.Timespan(a, b, annotation="A") for a, b in bounds.values()]
    for first, second in itertools.combinations(spans, 2):
        assert first != second
    assert len(set(spans)) == len(spans)
    assert len(dict.fromkeys(spans)) == len(spans)


class _OpaqueAnnotation:
    def __eq__(self, other):
        raise AssertionError("Timespan equality compared annotations.")

    def __hash__(self):
        raise AssertionError("Timespan hashing inspected an annotation.")


def test_equality_ignores_opaque_annotations():
    first = abjad.Timespan(zero, one, annotation=_OpaqueAnnotation())
    second = abjad.Timespan(zero, one, annotation=_OpaqueAnnotation())
    assert first == second


def test_hashing_ignores_opaque_annotations():
    span = abjad.Timespan(zero, one, annotation=_OpaqueAnnotation())
    assert hash(span) == hash(abjad.Timespan(zero, one))
