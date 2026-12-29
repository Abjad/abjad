"""Local metrical density, with a partition at every metrical boundary."""

import itertools

import pytest

import abjad

zero, one, two, three = (abjad.duration.offset(i) for i in range(4))
half = abjad.duration.offset(1, 2)
before = abjad.Offset(one.fraction, displacement=abjad.Duration(-1, 16))
after = abjad.Offset(one.fraction, displacement=abjad.Duration(1, 16))
left = abjad.NegativeInfinity()
right = abjad.Infinity()

# Each expected row gives a region and its density in chronological order.
examples = {
    "empty": ([], []),
    "point": ([(one, one)], []),
    "grace-only": ([(before, after)], []),
    "universal": ([(left, right)], [(left, right, 1)]),
    "two-universal": ([(left, right)] * 2, [(left, right, 2)]),
    "left-ray": ([(left, one)], [(left, one, 1)]),
    "right-ray": ([(one, right)], [(one, right, 1)]),
    "mixed": (
        [(left, right), (zero, two)],
        [(left, zero, 1), (zero, two, 2), (two, right, 1)],
    ),
    "separated-rays": (
        [(left, one), (two, right)],
        [(left, one, 1), (one, two, 0), (two, right, 1)],
    ),
    "overlapping-rays": (
        [(left, two), (one, right)],
        [(left, one, 1), (one, two, 2), (two, right, 1)],
    ),
    "gap": (
        [(zero, half), (two, three)],
        [(zero, half, 1), (half, two, 0), (two, three, 1)],
    ),
    "simultaneous": (
        [(zero, one)] * 2 + [(one, two)] * 2,
        [(zero, one, 2), (one, two, 2)],
    ),
    "nested": (
        [(zero, three), (half, two), (one, two)],
        [(zero, half, 1), (half, one, 2), (one, two, 3), (two, three, 1)],
    ),
    "point-in-sustain": (
        [(zero, two), (one, one)],
        [(zero, one, 1), (one, two, 1)],
    ),
    "grace-in-sustain": (
        [(zero, two), (before, after)],
        [(zero, one, 1), (one, two, 1)],
    ),
    "displaced-endpoint": ([(zero, before)], [(zero, one, 1)]),
    "grace-overlap": (
        [(zero, after), (before, two)],
        [(zero, one, 1), (one, two, 1)],
    ),
    "displaced-rays": (
        [(left, before), (after, right)],
        [(left, one, 1), (one, right, 1)],
    ),
}


@pytest.mark.parametrize("name", examples)
def test_overlap_factor_mapping(name):
    pairs, rows = examples[name]
    expected = [(abjad.Timespan(a, b), n) for a, b, n in rows]
    spans = [abjad.Timespan(a, b) for a, b in pairs]
    for order in itertools.permutations(spans):
        inventory = abjad.TimespanList(list(order))
        mapping = inventory.compute_overlap_factor_mapping()
        assert list(mapping.items()) == expected
        assert all(isinstance(n, abjad.Fraction) for n in mapping.values())
        assert list(inventory) == list(order)


@pytest.mark.parametrize("name", examples)
def test_mapping_average_matches_scalar_overlap_factor(name):
    pairs, _ = examples[name]
    inventory = abjad.TimespanList([abjad.Timespan(a, b) for a, b in pairs])
    mapping = inventory.compute_overlap_factor_mapping()
    # Include windows that cut through regions and extend beyond the inventory.
    offsets = [abjad.duration.offset(i, 2) for i in range(-1, 8)]
    for start, stop in itertools.combinations(offsets, 2):
        window = abjad.Timespan(start, stop)
        total = abjad.Fraction(0)
        for region, density in mapping.items():
            overlap = region.overlap_with_timespan(window)
            assert isinstance(overlap, abjad.Duration)
            total += density * overlap.as_fraction()
        average = total / (stop.fraction - start.fraction)
        assert average == inventory.compute_overlap_factor(window), window
