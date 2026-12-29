"""Metrical transformations preserve each offset's own grace displacement."""

import itertools

import pytest

import abjad

F = abjad.Fraction
D = abjad.Duration
axis = abjad.Offset(F(1, 4))
negative = abjad.NegativeInfinity()
positive = abjad.Infinity()


def _point(time, displacement):
    grace = D(displacement, 16) if displacement else None
    return abjad.Offset(F(time), displacement=grace)


points = [_point(t, d) for t in (-1, 0, 1) for d in (-1, 0, 1)]
finite = list(itertools.combinations(points, 2))
rays = [(negative, x) for x in points] + [(x, positive) for x in points]
pairs = finite + rays + [(negative, positive)]


def _image(point, transform):
    if isinstance(point, abjad.Offset):
        return abjad.Offset(transform(point.fraction), displacement=point.displacement)
    return point


def _label(pair):
    start, stop = pair

    def label(point):
        if isinstance(point, abjad.Offset):
            d = point.displacement
            return f"{point.fraction}@{d.as_fraction() if d else 0}"
        return "-inf" if point == negative else "+inf"

    return f"{label(start)}..{label(stop)}"


@pytest.fixture(params=pairs, ids=_label)
def span(request):
    start, stop = request.param
    return abjad.Timespan(start, stop, annotation=["voice"])


def _check(original, result, start, stop):
    assert result.offsets() == (start, stop)
    assert result.is_wellformed()
    assert result.annotation is original.annotation


def test_translation(span):
    start, stop = span.offsets()

    def shift(t):
        return t - F(3, 8)

    result = span.translate(D(-3, 8))
    _check(span, result, _image(start, shift), _image(stop, shift))
    assert result.translate(D(3, 8)) == span
    assert span.translate(D(0)) == span


def test_stretch_identity(span):
    assert span.stretch(F(1), axis) == span


def test_stretch(span):
    def transform(t):
        return F(1, 4) + F(3, 2) * (t - F(1, 4))

    start, stop = span.offsets()
    result = span.stretch(F(3, 2), axis)
    _check(span, result, _image(start, transform), _image(stop, transform))


def test_stretch_composition(span):
    first = span.stretch(F(3, 2), axis)
    assert first.stretch(F(2, 3), axis) == span
    assert first.stretch(F(2), axis) == span.stretch(F(3), axis)


def test_reflection(span):
    def reflect(point):
        if point == negative:
            return positive
        if point == positive:
            return negative
        return _image(point, lambda t: F(1, 2) - t)

    # Reflection reverses metrical order, preserving order within a grace group.
    start, stop = span.offsets()
    if (
        isinstance(start, abjad.Offset)
        and isinstance(stop, abjad.Offset)
        and start.fraction == stop.fraction
    ):
        expected = (reflect(start), reflect(stop))
    else:
        expected = (reflect(stop), reflect(start))
    _check(span, span.reflect(axis), *expected)


def test_double_reflection(span):
    assert span.reflect(axis).reflect(axis) == span


def test_reflection_composition(span):
    other = abjad.Offset(F(3, 4))
    assert span.reflect(axis).reflect(other) == span.translate(D(1))


@pytest.mark.parametrize("anchor", [abjad.LEFT, abjad.RIGHT])
def test_scale(span, anchor):
    start, stop = span.offsets()
    fixed = start if anchor == abjad.LEFT else stop
    if not isinstance(fixed, abjad.Offset):
        with pytest.raises(ValueError):
            span.scale(F(2), anchor)
        return

    def transform(t):
        return fixed.fraction + 2 * (t - fixed.fraction)

    result = span.scale(F(2), anchor)
    _check(span, result, _image(start, transform), _image(stop, transform))
    assert result.scale(F(1, 2), anchor) == span


@pytest.mark.parametrize("anchor", [abjad.LEFT, abjad.RIGHT])
@pytest.mark.parametrize("start, stop", finite, ids=[_label(pair) for pair in finite])
def test_scale_identity(start, stop, anchor):
    span = abjad.Timespan(start, stop)
    assert span.scale(F(1), anchor) == span


def test_reflection_carries_displacement_with_original_endpoint():
    span = abjad.Timespan(_point(2, -1), _point(5, 0))
    assert span.reflect(_point(0, 0)).offsets() == (_point(-5, 0), _point(-2, -1))


def test_grace_only_reflection_preserves_local_order():
    span = abjad.Timespan(_point(2, -2), _point(2, -1))
    assert span.reflect(_point(0, 0)).offsets() == (_point(-2, -2), _point(-2, -1))


def test_implicit_reflection_preserves_endpoint_displacements():
    span = abjad.Timespan(_point(2, -1), _point(5, 0))
    assert span.reflect().offsets() == (_point(2, 0), _point(5, -1))


def test_implicit_stretch_about_displaced_start():
    span = abjad.Timespan(_point(2, -1), _point(5, 1))
    assert span.stretch(F(2)).offsets() == (_point(2, -1), _point(8, 1))


def test_displaced_axis_does_not_supply_endpoint_displacements():
    span = abjad.Timespan(_point(2, 0), _point(5, -1))
    assert span.reflect(_point(1, 1)).offsets() == (_point(-3, -1), _point(0, 0))


# Each annotation identifies a list position, including coincident spans.
def _inventory(intervals):
    return abjad.TimespanList(
        [abjad.Timespan(*pair, annotation=[i]) for i, pair in enumerate(intervals)]
    )


def _check_positions(inventory, expected):
    assert len(inventory) == len(expected)
    for actual, target in zip(inventory, expected, strict=True):
        assert actual.offsets() == target.offsets()
        assert actual.annotation is target.annotation


zero = _point(0, 0)
one = _point(1, 0)
two = _point(2, 0)
three = _point(3, 0)
collections = {
    "chronological": [(zero, one), (one, two), (two, three)],
    "unsorted": [(one, two), (zero, one), (two, three)],
    "nested": [(zero, three), (one, two)],
    "overlapping": [(zero, two), (one, three)],
    "coincident": [(one, two), (one, two)],
    "grace": [(_point(1, -2), _point(1, -1)), (_point(1, -1), one)],
    "unbounded": [(negative, one), (negative, positive), (two, positive)],
}


@pytest.mark.parametrize("name", collections)
def test_collection_reflection_preserves_positions(name):
    inventory = _inventory(collections[name])
    expected = [item.reflect(axis) for item in inventory]
    assert inventory.reflect(axis) is inventory
    _check_positions(inventory, expected)


@pytest.mark.parametrize("name", collections)
def test_collection_double_reflection(name):
    inventory = _inventory(collections[name])
    original = list(inventory)
    inventory.reflect(axis).reflect(axis)
    _check_positions(inventory, original)


def test_collection_implicit_reflection():
    inventory = _inventory([(one, two), (zero, one), (two, three)])
    expected = [item.reflect(abjad.Offset(F(3, 2))) for item in inventory]
    assert inventory.reflect() is inventory
    _check_positions(inventory, expected)


def test_collection_on_beat_reflection():
    # Two grace sixteenths precede the displaced attack of the principal note.
    g1, g2 = _point(1, 1), _point(1, 2)
    inventory = _inventory([(zero, one), (one, g1), (g1, g2), (g2, two)])
    original = list(inventory)
    inventory.reflect(one)
    assert [item.offsets() for item in inventory] == [
        (one, two),
        (one, g1),
        (g1, g2),
        (zero, g2),
    ]
    for grace in inventory[1:3]:
        assert grace in inventory[3]
        assert grace.overlap_with_timespan(inventory[3]) == D(0)
    assert inventory.duration() == D(2)
    inventory.reflect(one)
    _check_positions(inventory, original)


@pytest.mark.parametrize(
    "method, args",
    [
        ("reflect", ()),
        ("reflect", (axis,)),
        ("stretch", (F(2),)),
        ("stretch", (F(2), axis)),
        ("scale", (F(2),)),
        ("translate", (D(1),)),
        ("rotate", (1,)),
    ],
)
def test_collection_empty_transform(method, args):
    inventory = abjad.TimespanList()
    assert getattr(inventory, method)(*args) is inventory
    assert not inventory


@pytest.mark.parametrize(
    "method, args, intervals",
    [
        ("stretch", (F(2), axis), collections["unbounded"]),
        ("translate", (D(-1),), collections["unbounded"]),
        ("scale", (F(2), abjad.LEFT), [(two, positive), (zero, one)]),
        ("scale", (F(2), abjad.RIGHT), [(zero, two), (one, three), (negative, three)]),
    ],
)
def test_collection_explicit_transform(method, args, intervals):
    inventory = _inventory(intervals)
    expected = [getattr(item, method)(*args) for item in inventory]
    assert getattr(inventory, method)(*args) is inventory
    _check_positions(inventory, expected)


def test_collection_implicit_stretch():
    inventory = _inventory([(two, positive), (one, two)])
    expected = [item.stretch(F(2), one) for item in inventory]
    assert inventory.stretch(F(2)) is inventory
    _check_positions(inventory, expected)


@pytest.mark.parametrize(
    "method, args, interval",
    [
        ("reflect", (), (negative, one)),
        ("reflect", (), (two, positive)),
        ("reflect", (), (negative, positive)),
        ("stretch", (F(2),), (negative, one)),
        ("stretch", (F(2),), (negative, positive)),
        ("scale", (F(2), abjad.LEFT), (negative, one)),
        ("scale", (F(2), abjad.RIGHT), (two, positive)),
    ],
)
def test_collection_invalid_anchor_preserves_input(method, args, interval):
    inventory = _inventory([(zero, one), interval])
    original = list(inventory)
    with pytest.raises(ValueError):
        getattr(inventory, method)(*args)
    _check_positions(inventory, original)


# Rounding changes only metrical positions. Include grace-only spans at
# every grid point, including those before metrical zero.
grid_points = [_point(F(i, 4), d) for i in range(-2, 3) for d in (-1, 0, 1)]
aligned = list(itertools.combinations(grid_points, 2))


@pytest.mark.parametrize("start, stop", aligned, ids=[_label(pair) for pair in aligned])
def test_rounding_grid_identity(start, stop):
    span = abjad.Timespan(start, stop, annotation=["voice"])
    _check(span, span.round_offsets(F(1, 4)), start, stop)


@pytest.mark.parametrize("anchor", [abjad.LEFT, abjad.RIGHT])
@pytest.mark.parametrize("repair", [True, False])
@pytest.mark.parametrize("first, last", list(itertools.product((-1, 0, 1), repeat=2)))
def test_rounding_collision(first, last, repair, anchor):
    # Both metrical positions round to zero. Only the displacements can
    # distinguish the two endpoints after rounding.
    span = abjad.Timespan(
        _point(F(1, 5), first), _point(F(2, 5), last), annotation=["voice"]
    )
    if first > last and not repair:
        with pytest.raises(ValueError):
            span.round_offsets(1, anchor=anchor, must_be_wellformed=False)
        return
    result = span.round_offsets(1, anchor=anchor, must_be_wellformed=repair)
    start = stop = 0
    if repair and first >= last:
        if anchor == abjad.LEFT:
            stop = 1
        else:
            start = -1
    assert result.offsets() == (_point(start, first), _point(stop, last))
    assert result.is_wellformed() == (repair or first < last)
    assert result.annotation is span.annotation


unbounded = (
    [(negative, x) for x in grid_points]
    + [(x, positive) for x in grid_points]
    + [(negative, positive)]
)


@pytest.mark.parametrize("anchor", [abjad.LEFT, abjad.RIGHT])
@pytest.mark.parametrize("repair", [True, False])
@pytest.mark.parametrize(
    "start, stop", unbounded, ids=[_label(pair) for pair in unbounded]
)
def test_rounding_unbounded(start, stop, repair, anchor):
    # Every finite endpoint here lies in [-1/2, 1/2], including ties to even.
    def expected(point):
        return _image(point, lambda _: F(0))

    span = abjad.Timespan(start, stop, annotation=["voice"])
    result = span.round_offsets(1, anchor=anchor, must_be_wellformed=repair)
    _check(span, result, expected(start), expected(stop))


@pytest.mark.parametrize("grid", [F(1, 2), D(1, 2), F(-1, 2)])
def test_rounding_halfway(grid):
    span = abjad.Timespan(_point(F(-3, 4), 0), _point(F(1, 4), 0))
    assert span.round_offsets(grid).offsets() == (_point(-1, 0), zero)


@pytest.mark.parametrize("d", [0, 1])
def test_rounding_collection_positions(d):
    inventory = _inventory([(_point(F(7, 4), d), _point(F(13, 4), -d)), (zero, one)])
    first, second = inventory
    assert inventory.round_offsets(1) is inventory
    assert inventory[0].offsets() == (_point(2, d), _point(3, -d))
    assert inventory[0].annotation is first.annotation
    assert inventory[1].offsets() == second.offsets()
    assert inventory[1].annotation is second.annotation


def test_rounding_collection_invalid_collision_preserves_input():
    inventory = _inventory(
        [(_point(F(-6, 5), 0), zero), (_point(F(1, 5), 1), _point(F(2, 5), -1))]
    )
    original = list(inventory)
    with pytest.raises(ValueError):
        inventory.round_offsets(1, must_be_wellformed=False)
    _check_positions(inventory, original)


def test_rounding_empty_collection():
    inventory = abjad.TimespanList()
    assert inventory.round_offsets(1) is inventory
    assert not inventory


# Changing metrical duration preserves the displacement at each finite endpoint.
displacements = list(itertools.product((-1, 0, 1), repeat=2))


@pytest.mark.parametrize("first, last", displacements)
@pytest.mark.parametrize("target", [0, 1, 2, 3])
def test_set_duration_finite(first, last, target):
    start, stop = _point(0, first), _point(2, last)
    span = abjad.Timespan(start, stop, annotation=["voice"])
    if target == 0 and first > last:
        with pytest.raises(ValueError):
            span.set_duration(D(0))
    else:
        result = span.set_duration(D(target))
        assert result.offsets() == (start, _point(target, last))
        assert result.annotation is span.annotation
    assert span.offsets() == (start, stop)


@pytest.mark.parametrize("d", [-1, 0, 1])
def test_set_duration_right_ray(d):
    start = _point(F(-1, 2), d)
    span = abjad.Timespan(start, positive, annotation=["voice"])
    _check(span, span.set_duration(D(1, 4)), start, _point(F(-1, 4), 0))


@pytest.mark.parametrize(
    "start, stop, target",
    [(negative, one, D(1)), (negative, positive, D(1)), (zero, two, D(-1, 4))],
)
def test_set_duration_invalid(start, stop, target):
    with pytest.raises(ValueError):
        abjad.Timespan(start, stop).set_duration(target)


def _check_clip(inventory, expected, **keywords):
    original = list(inventory)
    offsets = [item.offsets() for item in original]
    result = inventory.clip_timespan_durations(**keywords)
    assert isinstance(result, abjad.TimespanList)
    assert result is not inventory
    assert [item.offsets() for item in result] == expected
    assert [item.offsets() for item in inventory] == offsets
    _check_positions(inventory, original)
    for item, source in zip(result, original, strict=True):
        assert item.annotation is source.annotation


@pytest.mark.parametrize("anchor", [abjad.LEFT, abjad.RIGHT])
@pytest.mark.parametrize("first, last", displacements)
@pytest.mark.parametrize("target", [0, 1, 2, 3])
def test_clip_finite(first, last, target, anchor):
    inventory = _inventory([(_point(0, first), _point(2, last))])
    if target == 0 and first > last:
        with pytest.raises(ValueError):
            inventory.clip_timespan_durations(maximum=0, anchor=anchor)
        return
    start = 0 if anchor == abjad.LEFT else 2 - target
    expected = [(_point(start, first), _point(start + target, last))]
    _check_clip(inventory, expected, minimum=target, maximum=target, anchor=anchor)


@pytest.mark.parametrize("anchor", [abjad.LEFT, abjad.RIGHT])
@pytest.mark.parametrize(
    "start, stop", unbounded, ids=[_label(pair) for pair in unbounded]
)
def test_clip_unbounded_minimum(start, stop, anchor):
    _check_clip(_inventory([(start, stop)]), [(start, stop)], minimum=1, anchor=anchor)


@pytest.mark.parametrize("anchor", [abjad.LEFT, abjad.RIGHT])
@pytest.mark.parametrize(
    "start, stop", unbounded, ids=[_label(pair) for pair in unbounded]
)
def test_clip_unbounded_maximum(start, stop, anchor):
    inventory = _inventory([(start, stop)])
    if anchor == abjad.LEFT and isinstance(start, abjad.Offset):
        expected = [(start, _point(start.fraction + 1, 0))]
    elif anchor == abjad.RIGHT and isinstance(stop, abjad.Offset):
        expected = [(_point(stop.fraction - 1, 0), stop)]
    else:
        with pytest.raises(ValueError):
            inventory.clip_timespan_durations(maximum=1, anchor=anchor)
        return
    _check_clip(inventory, expected, maximum=1, anchor=anchor)


@pytest.mark.parametrize("bound", [D(1, 4), F(1, 4)])
@pytest.mark.parametrize("limit", ["minimum", "maximum"])
def test_clip_fractional_limit(bound, limit):
    stop = _point(F(1, 8), 0) if limit == "minimum" else one
    _check_clip(_inventory([(zero, stop)]), [(zero, axis)], **{limit: bound})


@pytest.mark.parametrize(
    "limits", [{"minimum": -1}, {"maximum": -1}, {"minimum": 2, "maximum": 1}]
)
def test_clip_invalid_limits(limits):
    with pytest.raises(ValueError):
        _inventory([(zero, one)]).clip_timespan_durations(**limits)


def test_clip_preserves_positions():
    inventory = _inventory([(two, three), (zero, _point(5, 0)), (one, three)])
    _check_clip(
        inventory,
        [(two, _point(4, 0)), (zero, three), (one, three)],
        minimum=2,
        maximum=3,
    )


def test_clip_empty():
    _check_clip(abjad.TimespanList(), [], minimum=1, maximum=2)


def test_clip_no_limits():
    _check_clip(_inventory(pairs), pairs)


def test_clip_invalid_anchor_preserves_input():
    inventory = _inventory([(zero, three), (negative, one)])
    original = list(inventory)
    with pytest.raises(ValueError):
        inventory.clip_timespan_durations(maximum=1)
    _check_positions(inventory, original)
    assert inventory[0].offsets() == (zero, three)


def test_set_duration_grace_identity():
    span = abjad.Timespan(_point(1, -1), one, annotation=["grace"])
    _check(span, span.set_duration(D(0)), _point(1, -1), one)


@pytest.mark.parametrize("anchor", [abjad.LEFT, abjad.RIGHT])
def test_clip_grace_minimum(anchor):
    inventory = _inventory([(_point(1, -1), one)])
    expected = (_point(1, -1), two) if anchor == abjad.LEFT else (_point(0, -1), one)
    _check_clip(inventory, [expected], minimum=1, anchor=anchor)


# Repetition copies the whole pattern, retaining list order within each cycle.
def _check_repetition(intervals, target, additions):
    inventory = _inventory(intervals)
    annotations = [item.annotation for item in inventory]
    assert inventory.repeat_to_stop_offset(target) is inventory
    expected = [(i, a, b) for i, (a, b) in enumerate(intervals)] + additions
    assert len(inventory) == len(expected)
    for item, (i, start, stop) in zip(inventory, expected, strict=True):
        assert item.offsets() == (start, stop)
        assert item.annotation is annotations[i]


@pytest.mark.parametrize("start", range(-10, 2))
@pytest.mark.parametrize("length", range(1, 5))
@pytest.mark.parametrize("extension", range(1, 9))
def test_repeat_absolute_target(start, length, extension):
    stop = start + length
    target = stop + extension
    offset = abjad.duration.offset
    additions = [
        (0, offset(i), offset(min(i + length, target)))
        for i in range(stop, target, length)
    ]
    _check_repetition([(offset(start), offset(stop))], offset(target), additions)


@pytest.mark.parametrize(
    "intervals, target, additions",
    [
        ([], two, []),
        ([(zero, one)], one, []),
        ([(one, one)], one, []),
        ([(negative, one)], one, []),
        (
            [(zero, one), (one, three)],
            _point(8, 0),
            [
                (0, three, _point(4, 0)),
                (1, _point(4, 0), _point(6, 0)),
                (0, _point(6, 0), _point(7, 0)),
                (1, _point(7, 0), _point(8, 0)),
            ],
        ),
        (
            [(zero, one), (two, three)],
            _point(6, 0),
            [(0, three, _point(4, 0)), (1, _point(5, 0), _point(6, 0))],
        ),
        ([(zero, one), (two, three)], _point(F(9, 2), 0), [(0, three, _point(4, 0))]),
        (
            [(zero, two), (one, three)],
            _point(6, 0),
            [(0, three, _point(5, 0)), (1, _point(4, 0), _point(6, 0))],
        ),
        (
            [(zero, two), (one, three)],
            _point(F(9, 2), 0),
            [(0, three, _point(F(9, 2), 0)), (1, _point(4, 0), _point(F(9, 2), 0))],
        ),
        (
            [(zero, three), (one, two)],
            _point(6, 0),
            [(0, three, _point(6, 0)), (1, _point(4, 0), _point(5, 0))],
        ),
        ([(zero, one), (zero, one)], two, [(0, one, two), (1, one, two)]),
        (
            [(one, three), (zero, one)],
            _point(6, 0),
            [(0, _point(4, 0), _point(6, 0)), (1, three, _point(4, 0))],
        ),
        ([(zero, zero), (zero, one)], two, [(0, one, one), (1, one, two)]),
    ],
    ids=[
        "empty",
        "at-stop",
        "point-at-stop",
        "left-ray-at-stop",
        "partial-cycle",
        "gap",
        "stop-in-gap",
        "overlap",
        "truncate-both",
        "nested",
        "coincident",
        "unsorted",
        "point-in-pattern",
    ],
)
def test_repeat_configuration(intervals, target, additions):
    _check_repetition(intervals, target, additions)


@pytest.mark.parametrize("displacement", [0, 1, 2])
def test_repeat_on_beat_grace(displacement):
    intervals = [
        (zero, one),
        (one, _point(1, 1)),
        (_point(1, 1), _point(1, 2)),
        (_point(1, 2), two),
    ]
    additions = [(0, two, three)]
    for i in range(displacement):
        additions.append((i + 1, _point(3, i), _point(3, i + 1)))
    _check_repetition(intervals, _point(3, displacement), additions)


def test_repeat_negative_displaced_target():
    _check_repetition(
        [(_point(-7, 0), _point(-4, 0))],
        _point(-2, -1),
        [(0, _point(-4, 0), _point(-2, -1))],
    )


@pytest.mark.parametrize(
    "intervals, target",
    [
        ([(one, one)], two),
        ([(_point(1, -2), _point(1, -1)), (_point(1, -1), one)], two),
        ([(zero, two)], one),
        ([(negative, one)], two),
        ([(zero, positive)], two),
        ([(negative, positive)], two),
    ],
    ids=["point", "grace-only", "earlier-target", "left-ray", "right-ray", "universal"],
)
def test_repeat_invalid_preserves_input(intervals, target):
    class BoundedList(abjad.TimespanList):
        def append(self, item):
            if len(self) >= 16:
                pytest.fail("Repetition failed to make progress.")
            super().append(item)

    inventory = BoundedList(_inventory(intervals))
    original = list(inventory)
    with pytest.raises(ValueError):
        inventory.repeat_to_stop_offset(target)
    _check_positions(inventory, original)


def test_repeat_fractional_period_with_gap():
    def eighth(n):
        return abjad.duration.offset(n, 8)

    intervals = [(eighth(1), eighth(2)), (eighth(3), eighth(5))]
    additions = [
        (0, eighth(5), eighth(6)),
        (1, eighth(7), eighth(9)),
        (0, eighth(9), eighth(10)),
        (1, eighth(11), eighth(12)),
    ]
    _check_repetition(intervals, eighth(12), additions)


def _check_rotation(boundaries, count):
    inventory = _inventory(itertools.pairwise(boundaries))
    original = list(inventory)
    # Reconstruct positions from the permuted durations, independently of
    # the two block translations used by TimespanList.rotate().
    position = boundaries[0].fraction
    expected = []
    for i in range(len(original)):
        item = original[(i - count) % len(original)]
        start, stop = item.offsets()
        end = position + (stop.fraction - start.fraction)
        expected.append(
            abjad.Timespan(
                abjad.Offset(position, start.displacement),
                abjad.Offset(end, stop.displacement),
                annotation=item.annotation,
            )
        )
        position = end
    assert inventory.rotate(count) is inventory
    _check_positions(inventory, expected)
    assert inventory.is_sorted()
    assert inventory.all_are_contiguous()
    assert inventory[0].start_offset.fraction == boundaries[0].fraction
    assert inventory[-1].stop_offset.fraction == boundaries[-1].fraction
    assert inventory.rotate(-count) is inventory
    _check_positions(inventory, original)


def _check_invalid_rotation(intervals, count):
    inventory = _inventory(intervals)
    original = list(inventory)
    with pytest.raises(ValueError):
        inventory.rotate(count)
    _check_positions(inventory, original)


@pytest.mark.parametrize("count", range(-4, 5))
@pytest.mark.parametrize("lengths", list(itertools.product((1, 2, 3), repeat=3)))
def test_rotation_finite(lengths, count):
    boundaries = [_point(i, 0) for i in itertools.accumulate(lengths, initial=-4)]
    _check_rotation(boundaries, count)


@pytest.mark.parametrize("count", [-2, -1, 1, 2])
@pytest.mark.parametrize("displacements", list(itertools.product((-1, 0, 1), repeat=4)))
def test_rotation_displaced(displacements, count):
    boundaries = [_point(i, d) for i, d in enumerate(displacements)]
    # The old stop and start become a shared interior boundary.
    if displacements[0] == displacements[-1]:
        _check_rotation(boundaries, count)
    else:
        _check_invalid_rotation(itertools.pairwise(boundaries), count)


@pytest.mark.parametrize("count", [-3, -2, -1, 1, 2, 3])
def test_rotation_on_beat_grace(count):
    _check_rotation([zero, one, _point(1, 1), _point(1, 2), two], count)


invalid_rotations = {
    "unsorted": [(one, three), (three, _point(6, 0)), (zero, one)],
    "gap": [(zero, one), (two, three)],
    "overlap": [(zero, two), (one, three)],
    "grace-only": [(_point(1, -2), _point(1, -1)), (_point(1, -1), one)],
    "zero-duration": [(one, one), (one, one)],
    "left-ray": [(negative, one), (one, two)],
    "right-ray": [(zero, one), (one, positive)],
    "both-rays": [(negative, one), (one, positive)],
    "unequal-ends": [(_point(0, -1), one), (one, two)],
}


@pytest.mark.parametrize("name", invalid_rotations)
@pytest.mark.parametrize("count", [-1, 1])
def test_rotation_invalid(name, count):
    _check_invalid_rotation(invalid_rotations[name], count)


@pytest.mark.parametrize("name", invalid_rotations)
@pytest.mark.parametrize("cycles", [-1, 0, 1])
def test_rotation_identity(name, cycles):
    inventory = _inventory(invalid_rotations[name])
    original = list(inventory)
    assert inventory.rotate(cycles * len(inventory)) is inventory
    _check_positions(inventory, original)


@pytest.mark.parametrize("count", [-1, 0, 1])
def test_rotation_empty(count):
    inventory = abjad.TimespanList()
    assert inventory.rotate(count) is inventory
    assert not inventory
