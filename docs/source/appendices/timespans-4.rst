Migrating timespans from 3.31 to 4.0
====================================

Start with scores that use ``compute_logical_xor()``, assign voices by list
position or store commands in annotations. All three can produce different
music without raising an exception. Compare the generated music with a
3.31 build before accepting the new output.

The examples share this setup. Run the common blocks and the blocks
marked for your version. Each calculation starts with a fresh list
because collection operations can change their receiver.

..  code-block:: python

    import abjad

    offset = abjad.duration.offset
    passage = abjad.Timespan(offset(0), offset(5))
    first = abjad.Timespan(offset(1), offset(3))
    second = abjad.Timespan(offset(2), offset(4))
    spans = [passage, first, second]

    def bounds(regions):
        return [(s.start_offset.fraction, s.stop_offset.fraction) for s in regions]

Finding unassigned time
-----------------------

If the passage counts as one layer, unassigned time has exactly one
active layer. In 3.31, collection XOR answered that question.

..  code-block:: python

    # 3.31
    gaps = abjad.TimespanList(spans).compute_logical_xor()
    assert bounds(gaps) == [(0, 1), (4, 5)]

In 4.0, use ``compute_exclusive_regions()`` for that purpose. Keep XOR
if you want odd coverage. From beat 2 to beat 3 all three layers
are active, so XOR now includes that beat.

..  code-block:: python

    # 4.0
    gaps = abjad.TimespanList(spans).compute_exclusive_regions()
    assert bounds(gaps) == [(0, 1), (4, 5)]
    odd = abjad.TimespanList(spans).compute_logical_xor()
    assert bounds(odd) == [(0, 1), (2, 3), (4, 5)]

Exclusive regions preserve changes of source and ignore points. Check
fragment counts separately if your code assigns one command per fragment.
Even binary XOR can change segmentation when two gestures touch.

..  code-block:: python

    lead = abjad.Timespan(offset(0), offset(1))
    joined = lead ^ first

..  code-block:: python

    # 3.31
    assert bounds(joined) == [(0, 1), (1, 3)]

..  code-block:: python

    # 4.0
    assert bounds(joined) == [(0, 3)]

Use logical OR for maximal connected regions of occupied time. Keep
the original gestures separately if you need every internal boundary.

Keeping instrument assignments
------------------------------

With two individual timespans, 3.31 could carry the left operand's
annotation into the intersection. In 4.0 both sources must agree.

..  code-block:: python

    flute = abjad.Timespan(offset(0), offset(3), annotation="flute")
    common = flute & second

..  code-block:: python

    # 3.31
    assert common[0].annotation == "flute"

..  code-block:: python

    # 4.0
    assert common[0].annotation is None

If the second operand is a window, clip a list of gestures. This works
in both versions and keeps the flute assignment.

..  code-block:: python

    clipped = abjad.TimespanList([flute]) & second
    assert bounds(clipped) == [(2, 3)]
    assert clipped[0].annotation == "flute"

In 4.0 a fragment retains its source's subclass. Check that
``dataclasses.replace()`` can reconstruct custom subclasses with new
endpoints. Regions synthesized from distinct sources are plain timespans.
Subtraction can share mutable annotations with the source. Copy them
explicitly if fragments need independent state.

Choosing an order after reflection
----------------------------------

Reflection used to reverse the list. It now keeps each reflected
gesture at its original index. To reproduce the former list order,
reverse the result once in 4.0.

..  code-block:: python

    reflected = abjad.TimespanList([first, second]).reflect(offset(2))

..  code-block:: python

    # 4.0
    assert bounds(reflected) == [(1, 3), (0, 2)]
    reflected.reverse()

..  code-block:: python

    assert bounds(reflected) == [(0, 2), (1, 3)]

If the next step requires chronological order, call ``reflected.sort()``.
Reversing an arbitrary input list does not guarantee chronological order.

Handling empty inventories
--------------------------

An empty inventory still has zero duration. Its bounding timespan and
both endpoints now return ``None``. An empty offset counter now tests false.

..  code-block:: python

    empty = abjad.TimespanList()
    assert empty.duration() == abjad.Duration(0)
    counter = abjad.OffsetCounter([])

..  code-block:: python

    # 3.31
    assert empty.start_offset() == abjad.NegativeInfinity()
    assert empty.stop_offset() == abjad.Infinity()
    assert empty.timespan() == abjad.Timespan()
    assert bool(counter)

..  code-block:: python

    # 4.0
    assert empty.start_offset() is None
    assert empty.stop_offset() is None
    assert empty.timespan() is None
    assert not counter

For code that supports both versions, check the inventory before
requesting its bounds. If an empty inventory means the passage is
unrestricted, skip clipping in that case. In 3.31, intersecting a
universal timespan with a finite passage can raise ``TypeError``.

..  code-block:: python

    gestures = abjad.TimespanList([passage])
    limits = empty
    if limits:
        gestures = gestures & limits.timespan()
    assert bounds(gestures) == [(0, 5)]
    assert not counter.items

In 4.0 you can explicitly request all time when the bounds are absent.

..  code-block:: python

    # 4.0
    window = empty.timespan()
    if window is None:
        window = abjad.Timespan()
    assert bounds(window & passage) == [(0, 5)]

Other score checks
------------------

* Check dictionary keys and sets. Timespan equality requires the same
  concrete type and endpoints. Annotations play no part in hashing.
  Distinct grace displacements at one beat distinguish offset keys.
* Compare voice assignments after ``explode()``. Overlapping grace gestures
  can require separate layers even with zero metrical duration. A point
  consumes no space but contributes two events at a finite boundary.
  Infinite boundaries contribute no events.
* Supply a finite axis when reflecting an unbounded inventory. Check
  that patterns you extend have finite bounds and positive metrical
  duration. For rotation, also check chronological order, contiguity
  and matching outer displacements.

See :doc:`/overview/timespans` for the musical examples behind these rules.
