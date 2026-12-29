"""Count finite boundaries with multiplicity, including grace displacement."""

import itertools

import pytest

import abjad

zero = abjad.duration.offset(0)
beat = abjad.duration.offset(1, 4)
stop = abjad.duration.offset(1, 2)
before = abjad.Offset(beat.fraction, displacement=abjad.Duration(-1, 16))
after = abjad.Offset(beat.fraction, displacement=abjad.Duration(1, 16))

# Each example names the finite events that the span contributes.
examples = {
    "finite": (abjad.Timespan(zero, beat), [zero, beat]),
    "adjacent": (abjad.Timespan(beat, stop), [beat, stop]),
    "point": (abjad.Timespan(beat, beat), [beat, beat]),
    "before": (abjad.Timespan(before, beat), [before, beat]),
    "after": (abjad.Timespan(beat, after), [beat, after]),
    "left": (abjad.Timespan(stop_offset=beat), [beat]),
    "right": (abjad.Timespan(start_offset=beat), [beat]),
    "left-grace": (abjad.Timespan(stop_offset=before), [before]),
    "right-grace": (abjad.Timespan(start_offset=after), [after]),
    "universe": (abjad.Timespan(), []),
}


def _check_counts(counter, events):
    expected = [(offset, events.count(offset)) for offset in sorted(set(events))]
    assert list(counter.sorted_offset_to_count.items()) == expected
    assert list(counter.items.items()) == expected
    assert bool(counter) == bool(events)


@pytest.mark.parametrize("first, second", list(itertools.product(examples, repeat=2)))
def test_boundary_pairs(first, second):
    a, events_a = examples[first]
    b, events_b = examples[second]
    inventory = abjad.TimespanList([a, b])
    _check_counts(inventory.count_offsets(), events_a + events_b)
    assert inventory[0] is a and inventory[1] is b


@pytest.mark.parametrize("name", examples)
def test_direct_counter(name):
    span, events = examples[name]
    _check_counts(abjad.OffsetCounter([span]), events)


def test_mixed_offsets_and_timespans():
    items = [after, abjad.Timespan(before, beat), beat, after, before]
    _check_counts(
        abjad.OffsetCounter(items), [before, before, beat, beat, after, after]
    )


def test_unbounded_mixed_input():
    items = [abjad.Timespan(), beat, abjad.Timespan(start_offset=beat)]
    _check_counts(abjad.OffsetCounter(items), [beat, beat])


def test_zero_displacement_shares_key():
    explicit = abjad.Offset(beat.fraction, displacement=abjad.Duration(0))
    _check_counts(abjad.OffsetCounter([explicit, beat]), [beat, beat])


def test_empty_counter():
    _check_counts(abjad.OffsetCounter(), [])


def test_empty_inventory():
    _check_counts(abjad.TimespanList().count_offsets(), [])


def test_on_beat_grace_boundaries():
    voice = abjad.Voice("c'4 d'4", name="Voice")
    abjad.on_beat_grace_container("e'16 f'16", voice[1:2])
    spans = abjad.TimespanList(
        [abjad.get.timespan(leaf) for leaf in abjad.select.leaves(voice)]
    )
    attack = abjad.Offset(beat.fraction, displacement=abjad.Duration(1, 8))
    _check_counts(
        spans.count_offsets(), [zero, beat, beat, after, after, attack, attack, stop]
    )


@pytest.mark.parametrize(
    "items, size",
    [
        ([], 0),
        ([abjad.Timespan()], 0),
        ([beat] * 3, 1),
        ([before, beat, after, beat], 3),
        ([abjad.Timespan(zero, beat), abjad.Timespan(beat, stop)], 3),
    ],
)
def test_counter_length_counts_distinct_finite_offsets(items, size):
    counter = abjad.OffsetCounter(items)
    assert len(counter) == size
    assert bool(counter) == bool(size)
