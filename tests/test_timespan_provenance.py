"""Preserve a unique source's specialization without inventing provenance."""

import dataclasses
import operator

import pytest

import abjad


@dataclasses.dataclass(frozen=True, slots=True, eq=False)
class VoiceTimespan(abjad.Timespan):
    voice: int = 1


@dataclasses.dataclass(frozen=True, slots=True, eq=False)
class PartTimespan(abjad.Timespan):
    part: int = 1


@dataclasses.dataclass(frozen=True, eq=False)
class KeyedTimespan(abjad.Timespan):
    # A construction-only argument that dataclasses.replace() can not recover.
    key: dataclasses.InitVar[int] = dataclasses.field(kw_only=True)

    def __post_init__(self, key):
        super().__post_init__()


zero, one, two, three = map(abjad.duration.offset, range(4))
before = abjad.Offset(one.fraction, displacement=abjad.Duration(-1, 16))
after = abjad.Offset(one.fraction, displacement=abjad.Duration(1, 16))
left = abjad.NegativeInfinity()
right = abjad.Infinity()


def _check_fragment(fragment, source, endpoints):
    assert type(fragment) is type(source)
    assert fragment.offsets() == endpoints
    assert fragment.annotation is source.annotation
    if isinstance(source, VoiceTimespan):
        assert fragment.voice == source.voice
    else:
        assert fragment.part == source.part


@pytest.mark.parametrize("bounds", [(zero, three), (left, right), (before, after)])
def test_split_preserves_source(bounds):
    source = VoiceTimespan(*bounds, annotation=["A"], voice=7)
    a, b = source.split_at_offset(one)
    _check_fragment(a, source, (bounds[0], one))
    _check_fragment(b, source, (one, bounds[1]))


@pytest.mark.parametrize("mask_type", [abjad.Timespan, VoiceTimespan, PartTimespan])
def test_subtraction_and_clipping_preserve_source(mask_type):
    source = VoiceTimespan(left, right, annotation=["A"], voice=7)
    mask = mask_type(before, after, annotation=["B"])
    a, b = source - mask
    _check_fragment(a, source, (left, before))
    _check_fragment(b, source, (after, right))
    (clipped,) = abjad.TimespanList([source]) & mask
    _check_fragment(clipped, source, (before, after))


@pytest.mark.parametrize(
    "method",
    [
        "compute_logical_or",
        "compute_logical_xor",
        "compute_logical_and",
        "compute_exclusive_regions",
    ],
)
def test_single_source(method):
    source = VoiceTimespan(before, after, annotation=["A"], voice=7)
    (fragment,) = getattr(abjad.TimespanList([source]), method)()
    _check_fragment(fragment, source, source.offsets())


@pytest.mark.parametrize("operation", [operator.or_, operator.xor])
@pytest.mark.parametrize("marker", [False, True])
def test_independent_sources(operation, marker):
    a = VoiceTimespan(left, before, annotation=["A"], voice=7)
    b = PartTimespan(after, right, annotation=["B"], part=9)
    if marker:
        b = PartTimespan(one, one, annotation=["B"], part=9)
    for x, y in ((a, b), (b, a)):
        result = operation(x, y)
        assert len(result) == (1 if marker else 2)
        _check_fragment(result[0], a, a.offsets())
        if not marker:
            _check_fragment(result[1], b, b.offsets())


@pytest.mark.parametrize("method", ["compute_logical_xor", "compute_exclusive_regions"])
def test_unique_survivors_of_overlap(method):
    a = VoiceTimespan(left, after, annotation=["A"], voice=7)
    b = PartTimespan(before, right, annotation=["B"], part=9)
    for order in ([a, b], [b, a]):
        first, second = getattr(abjad.TimespanList(order), method)()
        _check_fragment(first, a, (left, before))
        _check_fragment(second, b, (after, right))


def _combine(mode, a, b):
    if mode == "intersection":
        return a & b
    if mode == "collective":
        return abjad.TimespanList([a, b]).compute_logical_and()
    if mode == "union":
        return a | b
    return a ^ b


@pytest.mark.parametrize(
    "mode", ["intersection", "collective", "union", "adjacent-xor"]
)
@pytest.mark.parametrize("kind", ["same-type", "different-type", "plain"])
@pytest.mark.parametrize("shared", [True, False])
def test_synthesized_region_has_no_arbitrary_specialization(mode, kind, shared):
    tag = ["A"]
    other = tag if shared else ["B"]
    a = VoiceTimespan(zero, two, annotation=tag, voice=7)
    start = two if mode == "adjacent-xor" else one
    if kind == "same-type":
        b = VoiceTimespan(start, three, annotation=other, voice=8)
    elif kind == "different-type":
        b = PartTimespan(start, three, annotation=other, part=9)
    else:
        b = abjad.Timespan(start, three, annotation=other)
    endpoints = (one, two) if mode in ("intersection", "collective") else (zero, three)
    for x, y in ((a, b), (b, a)):
        (result,) = _combine(mode, x, y)
        assert result.offsets() == endpoints
        assert result.annotation is (tag if shared else None)
        assert type(result) is abjad.Timespan


@pytest.mark.parametrize(
    "method", ["compute_logical_or", "compute_logical_xor", "compute_logical_and"]
)
def test_equal_but_distinct_sources(method):
    tag = ["A"]
    spans = [VoiceTimespan(before, after, annotation=tag, voice=7) for _ in range(3)]
    (result,) = getattr(abjad.TimespanList(spans), method)()
    assert result.offsets() == (before, after)
    assert result.annotation is tag
    assert type(result) is abjad.Timespan


@pytest.mark.parametrize(
    "bounds, window, expected",
    [
        ((zero, two), (one, three), abjad.Duration(1)),
        ((zero, one), (one, two), abjad.Duration(0)),
        ((zero, after), (before, two), abjad.Duration(0)),
        ((left, two), (one, right), abjad.Duration(1)),
        ((left, right), (one, right), right),
    ],
)
def test_overlap_duration_needs_no_fragment_constructor(bounds, window, expected):
    source = KeyedTimespan(*bounds, key=7)
    mask = abjad.Timespan(*window)
    assert mask.overlap_with_timespan(source) == expected
    assert source.overlap_with_timespan(mask) == expected


def test_overlap_factor_needs_no_fragment_constructor():
    source = KeyedTimespan(left, one, key=7)
    inventory = abjad.TimespanList([source])
    assert inventory.compute_overlap_factor(
        abjad.Timespan(zero, two)
    ) == abjad.Fraction(1, 2)


@pytest.mark.parametrize(
    "method", ["compute_logical_and", "compute_logical_or", "compute_logical_xor"]
)
def test_repeated_reference_has_one_source(method):
    source = VoiceTimespan(before, after, annotation=["A"], voice=7)
    (result,) = getattr(abjad.TimespanList([source] * 3), method)()
    _check_fragment(result, source, source.offsets())


def test_fusion_needs_no_intermediate_subclass_constructor():
    source = KeyedTimespan(zero, two, key=7)
    other = abjad.Timespan(one, three)
    (union,) = source | other
    (intersection,) = source & other
    assert type(union) is type(intersection) is abjad.Timespan
    assert union.offsets() == (zero, three)
    assert intersection.offsets() == (one, two)
