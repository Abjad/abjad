"""Chronological ordering compares complete endpoints across timespan types."""

import dataclasses
import itertools
import operator

import pytest

import abjad


@dataclasses.dataclass(frozen=True, slots=True, eq=False)
class VoiceTimespan(abjad.Timespan):
    voice: int = 1


@dataclasses.dataclass(frozen=True, slots=True)
class PartTimespan(abjad.Timespan):
    part: int = 1


zero, one, two = map(abjad.duration.offset, range(3))
before = abjad.Offset(one.fraction, displacement=abjad.Duration(-1, 16))
after = abjad.Offset(one.fraction, displacement=abjad.Duration(1, 16))
bounds = (abjad.NegativeInfinity(), zero, before, one, after, two, abjad.Infinity())
# Integer pairs give an independent chronological order, including finite points.
pairs = [(i, j) for i in range(6) for j in range(max(1, i), 7)]
classes = [abjad.Timespan, VoiceTimespan, PartTimespan]


def _spans(cls):
    return [cls(bounds[i], bounds[j]) for i, j in pairs]


@pytest.mark.parametrize("first", classes)
@pytest.mark.parametrize("second", classes)
@pytest.mark.parametrize(
    "compare", [operator.lt, operator.le, operator.gt, operator.ge]
)
def test_chronological_comparison(first, second, compare):
    a, b = _spans(first), _spans(second)
    failures = [
        (x, y)
        for i, x in enumerate(pairs)
        for j, y in enumerate(pairs)
        if compare(a[i], b[j]) != compare(x, y)
    ]
    assert not failures, (len(failures), failures[:3])


@pytest.mark.parametrize("first", classes)
@pytest.mark.parametrize("second", classes)
def test_sort_is_stable_across_types(first, second):
    # Identity distinguishes equal endpoints and preserves their supplied order.
    rows = list(zip(pairs, _spans(first), strict=True))
    rows.extend(zip(pairs, _spans(second), strict=True))
    rows.reverse()
    expected = [id(span) for _, span in sorted(rows, key=operator.itemgetter(0))]
    inventory = abjad.TimespanList([span for _, span in rows])
    inventory.sort()
    assert list(map(id, inventory)) == expected
    assert inventory.is_sorted()


def test_chronological_ties_do_not_require_object_equality():
    a = PartTimespan(zero, one, part=1)
    b = PartTimespan(zero, one, part=2)
    assert a != b
    assert a <= b and b <= a
    assert a >= b and b >= a
    assert not a < b and not b < a


@pytest.mark.parametrize("first", classes)
@pytest.mark.parametrize("second", classes)
@pytest.mark.parametrize("method", ["all_are_nonoverlapping", "partition"])
def test_order_independent_overlap_classification(first, second, method):
    a, b = _spans(first), _spans(second)
    failures = []
    for (i, x), (j, y) in itertools.product(enumerate(pairs), repeat=2):
        inventory = abjad.TimespanList([a[i], b[j]])
        overlaps = max(x[0], y[0]) < min(x[1], y[1])
        if method == "partition":
            actual = len(inventory.partition()) == 1
        else:
            actual = not inventory.all_are_nonoverlapping()
        if actual != overlaps:
            failures.append((x, y))
    assert not failures, (len(failures), failures[:3])


@pytest.mark.parametrize("first", classes)
@pytest.mark.parametrize("second", classes)
def test_concrete_type_equality_and_hashing(first, second):
    for a, b in zip(_spans(first), _spans(second), strict=True):
        if first is second:
            assert a == b
            assert hash(a) == hash(b)
            assert {a: "gesture"}[b] == "gesture"
        else:
            assert a != b and b != a
            assert len({a, b}) == 2
            assert b not in {a: "gesture"}


def test_subclass_equality_policies():
    a = VoiceTimespan(zero, one, annotation=["A"], voice=1)
    b = VoiceTimespan(zero, one, annotation=["B"], voice=2)
    assert a == b and hash(a) == hash(b)
    c = PartTimespan(zero, one, part=1)
    d = PartTimespan(zero, one, part=2)
    plain = abjad.Timespan(zero, one)
    assert c != plain and plain != d and c != d
    assert len({plain, a, b, c, d}) == 4


@pytest.mark.parametrize("cls", classes)
def test_inclusive_offset_containment(cls):
    for (start, stop), span in zip(pairs, _spans(cls), strict=True):
        for i, offset in enumerate(bounds[1:-1], start=1):
            assert (offset in span) == (start <= i <= stop)


@pytest.mark.parametrize("outer", classes)
@pytest.mark.parametrize("inner", classes)
def test_timespan_containment_across_types(outer, inner):
    for (i, j), a in zip(pairs, _spans(outer), strict=True):
        for (k, m), b in zip(pairs, _spans(inner), strict=True):
            assert (b in a) == (i <= k and m <= j)


@pytest.mark.parametrize("method", ["__eq__", "__lt__", "__le__", "__gt__", "__ge__"])
def test_unsupported_comparison_returns_not_implemented(method):
    span = abjad.Timespan(zero, one)
    assert getattr(span, method)(object()) is NotImplemented


@pytest.mark.parametrize(
    "compare", [operator.lt, operator.le, operator.gt, operator.ge]
)
def test_unrelated_objects_have_no_chronological_order(compare):
    with pytest.raises(TypeError):
        compare(abjad.Timespan(zero, one), object())
