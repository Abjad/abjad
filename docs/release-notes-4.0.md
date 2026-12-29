## Timespans in Abjad 4.0

**Check scores that use `TimespanList.compute_logical_xor()` before rebuilding.**
XOR now selects odd coverage, including passages with three simultaneous
layers. If you used XOR to find the gaps between commands laid over a passage,
switch to `compute_exclusive_regions()` for exactly one active layer.

- Empty inventories have zero duration and return `None` for both endpoints
  and the bounding timespan. Use `abjad.Timespan()` for all time.
- Reflection preserves list positions. Call `reverse()` afterwards for the
  previous order or `sort()` for chronological order.
- Intersections retain a common annotation when sources agree. To keep a
  gesture's annotation while clipping, use `abjad.TimespanList([gesture]) & window`.
  Single-source fragments retain compatible subclasses.
- Connected regions can merge across former fragment boundaries. Review
  code that assigns material by fragment count or layer number.
- Grace gestures can overlap at zero metrical duration. Points occupy no
  time. Offset counters count finite boundaries and test false when empty.

See the [3.31 to 4.0 timespan migration guide](https://abjad.github.io/appendices/timespans-4.html)
for examples and score checks.
