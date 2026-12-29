Timespans
=========

Finding the gaps in a score
---------------------------

Suppose you have five beats of music to write. You have already assigned
two rhythm commands, one from beat 1 to beat 3 and another from beat 2 to
beat 4. Where do you still need to supply a command?

Measure time in beats from zero. Represent the passage and each command
with a timespan.

::

    >>> offset = abjad.duration.offset
    >>> passage = abjad.Timespan(offset(0), offset(5))
    >>> first = abjad.Timespan(offset(1), offset(3))
    >>> second = abjad.Timespan(offset(2), offset(4))
    >>> spans = [passage, first, second]

Count the passage itself as one layer. Wherever the count is exactly one,
the passage is the only layer present. Those are the gaps.

..  code-block:: text

    Beat          0     1     2     3     4     5
    Passage       |-----------------------------|
    First               |-----------|
    Second                    |-----------|
    Layers           1     2     3     2     1
    Gaps          |-----|                 |-----|

Use a small function to read the boundaries in beats. All the boundaries
in this example are whole numbers.

::

    >>> def beats(regions):
    ...     return [
    ...         (int(a.fraction), int(b.fraction))
    ...         for a, b in (region.offsets() for region in regions)
    ...     ]
    ...
    >>> gaps = abjad.TimespanList(spans)
    >>> beats(gaps.compute_exclusive_regions())
    [(0, 1), (4, 5)]

The first and last beats need commands. What happens if you use logical
XOR instead? Make a fresh list for each calculation because the methods
replace the contents of the list.

::

    >>> odd = abjad.TimespanList(spans)
    >>> beats(odd.compute_logical_xor())
    [(0, 1), (2, 3), (4, 5)]

XOR includes the middle beat because three is odd. Both commands are
already active there. To find just that overlap, intersect the commands.
To find all the time they cover together, take their union.

::

    >>> beats(first & second)
    [(2, 3)]
    >>> beats(first | second)
    [(1, 4)]
    >>> beats(abjad.TimespanList(spans).compute_logical_or())
    [(0, 5)]

Clipping a gesture
------------------

Suppose a flute gesture extends beyond the end of a rehearsal excerpt.
You want to keep the instrument assignment when you extract the part.

::

    >>> flute = abjad.Timespan(offset(1), offset(4), annotation="flute")
    >>> excerpt = abjad.Timespan(offset(0), offset(2))
    >>> gestures = abjad.TimespanList([flute])
    >>> clipped = gestures & excerpt
    >>> clipped is gestures
    True
    >>> beats(clipped), clipped[0].annotation
    ([(1, 2)], 'flute')

The excerpt supplies the boundaries. The flute gesture supplies the
annotation. If you intersect two individual timespans, both contribute
equally. Here their annotations disagree, so the intersection carries
no instrument assignment.

::

    >>> common = flute & excerpt
    >>> beats(common), common[0].annotation
    ([(1, 2)], None)

A fragment of a single gesture retains its subclass. If you define a
timespan subclass with extra fields, make sure ``dataclasses.replace()``
can reconstruct it with new boundaries. A region synthesized from
distinct gestures is an ordinary ``abjad.Timespan``.

Grace notes and points
----------------------

A grace note can precede an attack without using any of its metrical
duration. Displacement orders the two events at the same metrical
position. Compare the grace gesture with a point at the attack.

::

    >>> attack = offset(1)
    >>> before = abjad.Offset(
    ...     attack.fraction, displacement=abjad.Duration(-1, 16)
    ... )
    >>> grace = abjad.Timespan(before, attack)
    >>> point = abjad.Timespan(attack, attack)
    >>> grace.duration() == point.duration() == abjad.Duration(0)
    True
    >>> before < attack
    True
    >>> bool(grace & grace), bool(point & point)
    (True, False)

The grace gesture has temporal extent. Another gesture can overlap it.
The point marks a position and occupies no time. It still contributes
two boundary events, a start and a stop.

::

    >>> counter = abjad.TimespanList([point]).count_offsets()
    >>> counter.items[attack]
    2

Empty and unbounded time
------------------------

An empty inventory contains no gestures from which to infer boundaries.
Its duration is zero.

::

    >>> empty = abjad.TimespanList()
    >>> empty.start_offset(), empty.stop_offset(), empty.timespan()
    (None, None, None)
    >>> empty.duration() == abjad.Duration(0)
    True

Omit both boundaries when constructing an individual timespan to
represent all time. This universal timespan contains every finite
passage. It contributes no finite events to an offset counter.

::

    >>> universal = abjad.Timespan()
    >>> beats(universal & passage)
    [(0, 5)]
    >>> bool(abjad.OffsetCounter([universal]))
    False
