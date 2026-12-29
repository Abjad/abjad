"""
Classes to work with timespans.
"""

from __future__ import annotations

import collections
import dataclasses
import fractions
import typing

from . import duration as _duration
from . import enums as _enums
from . import indicators as _indicators
from . import math as _math
from . import sequence as _sequence

infinity = _math.Infinity()
negative_infinity = _math.NegativeInfinity()


@dataclasses.dataclass(slots=True)
class OffsetCounter:
    """
    Counts finite offsets and finite timespan boundaries in offset order.

    Counts both endpoints of a degenerate timespan. Distinguishes grace
    displacements at the same metrical position. Infinite endpoints contribute
    no events. The length of a counter is the number of distinct offsets.
    An empty counter is false.

    ..  container:: example

        >>> beat = abjad.duration.offset(1)
        >>> counter = abjad.OffsetCounter([abjad.Timespan(beat, beat)])
        >>> len(counter), counter.items[beat]
        (1, 2)
        >>> bool(abjad.OffsetCounter([abjad.Timespan()]))
        False

    ..  container:: example

        >>> timespans = abjad.TimespanList([
        ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
        ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
        ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
        ... ])
        >>> timespan_operand = abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10))
        >>> timespans = timespans - timespan_operand
        >>> offset_counter = abjad.OffsetCounter(timespans)
        >>> for item in offset_counter.items.items(): item
        (Offset(Fraction(-2, 1)), 1)
        (Offset(Fraction(0, 1)), 1)
        (Offset(Fraction(5, 1)), 1)
        (Offset(Fraction(6, 1)), 3)
        (Offset(Fraction(10, 1)), 2)
        (Offset(Fraction(12, 1)), 1)
        (Offset(Fraction(16, 1)), 1)

        >>> abjad.show(offset_counter, scale=0.5) # doctest: +SKIP

    """

    items: dict[_duration.Offset, int]
    sorted_offset_to_count: dict[_duration.Offset, int]

    def __init__(
        self,
        items: collections.abc.Sequence[_duration.Offset | Timespan] = (),
        sorted_offset_to_count: dict[_duration.Offset, int] | None = None,
    ) -> None:
        # Retain the former dataclass constructor's second argument for
        # compatibility. Counts have always been derived from items alone.
        counts: collections.Counter[_duration.Offset] = collections.Counter()
        for item in items:
            if isinstance(item, Timespan):
                for endpoint in item.offsets():
                    if isinstance(endpoint, _duration.Offset):
                        counts[endpoint] += 1
            else:
                assert isinstance(item, _duration.Offset), repr(item)
                counts[item] += 1
        self.sorted_offset_to_count = dict(sorted(counts.items()))
        self.items = self.sorted_offset_to_count

    def __len__(self) -> int:
        """
        Returns number of distinct finite offsets.
        """
        return len(self.sorted_offset_to_count)

    def _make_markup(
        self,
        range_: Timespan | tuple | None = None,
        scale: float = 1.0,
    ) -> _indicators.Markup:
        r"""
        Illustrates offset counter.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ... ])
            >>> timespan_operand = abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10))
            >>> timespans = timespans - timespan_operand
            >>> offset_counter = abjad.OffsetCounter(timespans)
            >>> abjad.show(offset_counter, scale=0.5) # doctest: +SKIP

            ..  docs::

                >>> markup = offset_counter._make_markup()
                >>> string = abjad.lilypond(markup)
                >>> print(string)
                \markup
                \overlay
                {
                \postscript
                #"
                0.2 setlinewidth
                [ 2 1 ] 0 setdash
                1 -1 moveto
                0 -2 rlineto
                stroke
                17.666666666666668 -1 moveto
                0 -2 rlineto
                stroke
                59.33333333333334 -1 moveto
                0 -2 rlineto
                stroke
                67.66666666666667 -1 moveto
                0 -8 rlineto
                stroke
                101.00000000000001 -1 moveto
                0 -5 rlineto
                stroke
                117.66666666666667 -1 moveto
                0 -2 rlineto
                stroke
                151 -1 moveto
                0 -2 rlineto
                stroke
                "
                \translate #'(1.0 . 1)
                \sans \fontsize #-3 \center-align \fraction -2 1
                \translate #'(17.666666666666668 . 1)
                \sans \fontsize #-3 \center-align \fraction 0 1
                \translate #'(59.33333333333334 . 1)
                \sans \fontsize #-3 \center-align \fraction 5 1
                \translate #'(67.66666666666667 . 1)
                \sans \fontsize #-3 \center-align \fraction 6 1
                \translate #'(101.00000000000001 . 1)
                \sans \fontsize #-3 \center-align \fraction 10 1
                \translate #'(117.66666666666667 . 1)
                \sans \fontsize #-3 \center-align \fraction 12 1
                \translate #'(151.0 . 1)
                \sans \fontsize #-3 \center-align \fraction 16 1
                }

        """
        if not self:
            return _indicators.Markup(r"\markup \null")
        if isinstance(range_, Timespan):
            start_offset = range_.start_offset
            assert isinstance(start_offset, _duration.Offset)
            stop_offset = range_.stop_offset
            assert isinstance(stop_offset, _duration.Offset)
            minimum = start_offset
            maximum = stop_offset
        elif range_ is not None:
            assert isinstance(range_, tuple)
            minimum, maximum = range_
        else:
            minimum = min(self.sorted_offset_to_count)
            maximum = max(self.sorted_offset_to_count)
        assert isinstance(minimum, _duration.Offset), repr(minimum)
        assert isinstance(maximum, _duration.Offset), repr(maximum)
        minimum_float = float(minimum.fraction)
        maximum_float = float(maximum.fraction)
        assert isinstance(scale, float), repr(scale)
        assert 0 < scale
        postscript_scale = 150.0 / (maximum_float - minimum_float)
        postscript_scale *= float(scale)
        postscript_x_offset = (minimum_float * postscript_scale) - 1
        postscript_strings = [
            "0.2 setlinewidth",
            "[ 2 1 ] 0 setdash",
        ]
        for offset, count in sorted(self.sorted_offset_to_count.items()):
            offset_float = float(offset.fraction) * postscript_scale
            offset_float -= postscript_x_offset
            postscript_strings.extend(
                [
                    f"{_fpa(offset_float)} -1 moveto",
                    f"0 {_fpa((float(count) * -3) + 1)} rlineto",
                    "stroke",
                ]
            )
        strings = [
            r"\markup",
            r"\overlay",
            "{",
            r"\postscript",
            '#"',
            *postscript_strings,
            '"',
        ]
        for offset in sorted(self.sorted_offset_to_count):
            assert isinstance(offset, _duration.Offset), repr(offset)
            n, d = offset.fraction.numerator, offset.fraction.denominator
            x_translation = float(offset.fraction) * postscript_scale
            x_translation -= postscript_x_offset
            string = rf"\translate #'({x_translation} . 1)"
            strings.append(string)
            string = rf"\sans \fontsize #-3 \center-align \fraction {n} {d}"
            strings.append(string)
        strings.append("}")
        string = "\n".join(strings)
        markup = _indicators.Markup(string)
        return markup


@dataclasses.dataclass(frozen=True, slots=True, unsafe_hash=True)
class Timespan:
    """
    Interval between two offsets. Both boundaries default to infinity,
    negative on the left and positive on the right.

    For timespans ``a`` and ``b``, each of the following expressions returns
    a new timespan list, possibly empty.

    * ``a & b`` gives the intersection.
    * ``a | b`` gives the union.
    * ``a - b`` gives the parts of ``a`` outside ``b``.
    * ``a ^ b`` gives the parts occupied by exactly one operand.

    A shared boundary alone contributes no intersection. Membership
    (``offset in a``) includes both boundaries. Chronological comparisons
    use the start and then the stop offset. Equality also requires the same
    concrete type. Annotations affect neither equality nor hashing.

    Fragments with a single source preserve its subclass. Subclasses used
    in fragment-producing operations must support ``dataclasses.replace()``.
    Regions synthesized from distinct sources are plain timespans, even
    when the sources have the same type and annotation. The result keeps
    a common annotation when contributors agree and otherwise carries
    ``None``. See :doc:`/overview/timespans` for clipping examples.

    ..  container:: example

        >>> timespan_1 = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10))
        >>> timespan_2 = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12))
        >>> timespan_3 = abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2))
        >>> timespan_4 = abjad.Timespan(abjad.duration.offset(10), abjad.duration.offset(20))

    ..  container:: example

        Annotations work like this:

        >>> annotated_timespan = abjad.Timespan(
        ...     abjad.duration.offset(1, 4),
        ...     abjad.duration.offset(7, 8),
        ...     annotation=["a", "b", "c", "foo"],
        ... )
        >>> annotated_timespan.annotation
        ['a', 'b', 'c', 'foo']

    """

    start_offset: _duration.Offset | _math.NegativeInfinity = _math.NegativeInfinity()
    stop_offset: _duration.Offset | _math.Infinity = _math.Infinity()
    annotation: typing.Any = dataclasses.field(default=None, compare=False, hash=False)

    def __post_init__(self):
        if self.start_offset != negative_infinity:
            assert isinstance(self.start_offset, _duration.Offset), repr(
                self.start_offset
            )
        if self.stop_offset != infinity:
            assert isinstance(self.stop_offset, _duration.Offset), repr(
                self.stop_offset
            )
        assert self.start_offset <= self.stop_offset, repr(
            (self.start_offset, self.stop_offset)
        )

    def __and__(self, argument) -> TimespanList:
        """
        Logical AND of two timespans. Keeps an annotation only when both agree.

        Points occupy no time. Grace displacement counts towards temporal extent.

        ..  container:: example

            >>> timespan_1 = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10))
            >>> timespan_2 = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12))
            >>> timespan_3 = abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2))
            >>> timespan_4 = abjad.Timespan(abjad.duration.offset(10), abjad.duration.offset(20))

            >>> timespan_1 & timespan_2
            TimespanList([Timespan(Offset(Fraction(5, 1)), Offset(Fraction(10, 1)))])

            >>> timespan_1 & timespan_3
            TimespanList([Timespan(Offset(Fraction(0, 1)), Offset(Fraction(2, 1)))])

            >>> timespan_1 & timespan_4
            TimespanList([])

            >>> timespan_2 & timespan_3
            TimespanList([])

            >>> timespan_2 & timespan_4
            TimespanList([Timespan(Offset(Fraction(10, 1)), Offset(Fraction(12, 1)))])

            >>> timespan_3 & timespan_4
            TimespanList([])

        """
        sources = (self, argument)
        offsets = _intersection_offsets(sources)
        if offsets is None:
            return TimespanList()
        return TimespanList([_make_region(*offsets, sources)])

    def __contains__(self, argument: _duration.Offset | Timespan) -> bool:
        """
        Is true when timespan contains ``argument``, including both endpoints.

        ..  container:: example

            Works with offsets:

            >>> timespan = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(1, 4))

            >>> abjad.duration.offset(-1) in timespan
            False

            >>> abjad.duration.offset(0) in timespan
            True

            >>> abjad.duration.offset(1, 8) in timespan
            True

            >>> abjad.duration.offset(1, 4) in timespan
            True

            >>> abjad.duration.offset(1, 2) in timespan
            False

        ..  container:: example

            Works with timespans:

            >>> timespan = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(1, 4))

            >>> abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(1, 4)) in timespan
            True

            >>> abjad.Timespan(abjad.duration.offset(1, 16), abjad.duration.offset(2, 16)) in timespan
            True

            >>> abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(1, 2)) in timespan
            False

        """
        assert isinstance(argument, _duration.Offset | Timespan), repr(argument)
        if isinstance(argument, _duration.Offset):
            return self.start_offset <= argument <= self.stop_offset
        return (
            self.start_offset <= argument.start_offset
            and argument.stop_offset <= self.stop_offset
        )

    def __eq__(self, argument: object) -> bool:
        """
        Equals another timespan of the same concrete type with the same endpoints.

        ..  container:: example

            >>> timespan_1 = abjad.Timespan(abjad.duration.offset(1), abjad.duration.offset(3))
            >>> timespan_2 = abjad.Timespan(abjad.duration.offset(2), abjad.duration.offset(3))

            >>> timespan_1 == timespan_1
            True

            >>> timespan_1 == timespan_2
            False

        """
        if type(self) is not type(argument):
            return NotImplemented
        return self.offsets() == argument.offsets()

    def __ge__(self, argument: object) -> bool:
        """
        Follows or ties the other timespan in chronological order.
        Compares starts first and breaks ties by stop offset, across subclasses.

        ..  container:: example

            >>> timespan_1 = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10))
            >>> timespan_2 = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12))
            >>> timespan_3 = abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2))

            >>> timespan_2 >= timespan_3
            True

            >>> timespan_1 >= timespan_2
            False

        """
        if not isinstance(argument, Timespan):
            return NotImplemented
        return self.offsets() >= argument.offsets()

    def __gt__(self, argument: object) -> bool:
        """
        Follows the other timespan in chronological order.
        Compares starts first and breaks ties by stop offset, across subclasses.

        ..  container:: example

            >>> timespan_1 = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10))
            >>> timespan_2 = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12))
            >>> timespan_3 = abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2))

            >>> timespan_2 > timespan_3
            True

            >>> timespan_1 > timespan_2
            False

        """
        if not isinstance(argument, Timespan):
            return NotImplemented
        return self.offsets() > argument.offsets()

    def __le__(self, argument: object) -> bool:
        """
        Precedes or ties the other timespan in chronological order.
        Compares starts first and breaks ties by stop offset, across subclasses.

        ..  container:: example

            >>> timespan_1 = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10))
            >>> timespan_2 = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12))
            >>> timespan_3 = abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2))

            >>> timespan_2 <= timespan_3
            False

            >>> timespan_1 <= timespan_2
            True

        """
        if not isinstance(argument, Timespan):
            return NotImplemented
        return self.offsets() <= argument.offsets()

    def __len__(self) -> int:
        """
        Defined equal to ``1`` for all timespans.

        ..  container:: example

            >>> timespan = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10))
            >>> len(timespan)
            1

        """
        return 1

    def __lt__(self, argument: object) -> bool:
        r"""
        Precedes the other timespan in chronological order.
        Compares starts first and breaks ties by stop offset, across subclasses.

        ..  container:: example

            >>> timespan_1 = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10))
            >>> timespan_2 = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12))
            >>> timespan_3 = abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2))

            >>> timespan_1 < timespan_2
            True

            >>> timespan_2 < timespan_3
            False

        """
        if not isinstance(argument, Timespan):
            return NotImplemented
        return self.offsets() < argument.offsets()

    def __or__(self, argument) -> TimespanList:
        """
        Logical OR of two timespans.

        ..  container:: example

            >>> timespan_1 = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10))
            >>> timespan_2 = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12))
            >>> timespan_3 = abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2))
            >>> timespan_4 = abjad.Timespan(abjad.duration.offset(10), abjad.duration.offset(20))

            >>> timespans = timespan_1 | timespan_2
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(12, 1)))

            >>> timespans = timespan_1 | timespan_3
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(10, 1)))

            >>> timespans = timespan_1 | timespan_4
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(20, 1)))

            >>> timespans = timespan_2 | timespan_3
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(2, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(12, 1)))

            >>> timespans = timespan_2 | timespan_4
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(20, 1)))

            >>> timespans = timespan_3 | timespan_4
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(2, 1)))
            Timespan(Offset(Fraction(10, 1)), Offset(Fraction(20, 1)))

        """
        return TimespanList([self, argument]).compute_logical_or()

    def __repr__(self) -> str:
        """
        Gets interpreter representation of timespan.
        """
        string = f"{self.start_offset!r}, {self.stop_offset!r}"
        if self.annotation is not None:
            string = string + f", annotation={self.annotation!r}"
        string = f"{type(self).__name__}({string})"
        return string

    def __sub__(self, argument) -> TimespanList:
        """
        Subtract ``argument`` from timespan.

        Points occupy no time. Grace displacement counts towards temporal extent.

        ..  container:: example

            >>> timespan_1 = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10))
            >>> timespan_2 = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12))
            >>> timespan_3 = abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2))
            >>> timespan_4 = abjad.Timespan(abjad.duration.offset(10), abjad.duration.offset(20))

            >>> timespan_1 - timespan_1
            TimespanList([])

            >>> timespan_1 - timespan_2
            TimespanList([Timespan(Offset(Fraction(0, 1)), Offset(Fraction(5, 1)))])

            >>> timespan_1 - timespan_3
            TimespanList([Timespan(Offset(Fraction(2, 1)), Offset(Fraction(10, 1)))])

            >>> timespan_1 - timespan_4
            TimespanList([Timespan(Offset(Fraction(0, 1)), Offset(Fraction(10, 1)))])

            >>> timespan_2 - timespan_1
            TimespanList([Timespan(Offset(Fraction(10, 1)), Offset(Fraction(12, 1)))])

            >>> timespan_2 - timespan_2
            TimespanList([])

            >>> timespan_2 - timespan_3
            TimespanList([Timespan(Offset(Fraction(5, 1)), Offset(Fraction(12, 1)))])

            >>> timespan_2 - timespan_4
            TimespanList([Timespan(Offset(Fraction(5, 1)), Offset(Fraction(10, 1)))])

            >>> timespan_3 - timespan_3
            TimespanList([])

            >>> timespan_3 - timespan_1
            TimespanList([Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(0, 1)))])

            >>> timespan_3 - timespan_2
            TimespanList([Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(2, 1)))])

            >>> timespan_3 - timespan_4
            TimespanList([Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(2, 1)))])

            >>> timespan_4 - timespan_4
            TimespanList([])

            >>> timespan_4 - timespan_1
            TimespanList([Timespan(Offset(Fraction(10, 1)), Offset(Fraction(20, 1)))])

            >>> timespan_4 - timespan_2
            TimespanList([Timespan(Offset(Fraction(12, 1)), Offset(Fraction(20, 1)))])

            >>> timespan_4 - timespan_3
            TimespanList([Timespan(Offset(Fraction(10, 1)), Offset(Fraction(20, 1)))])

        Returns timespan list.
        """
        timespans = TimespanList()
        if not self.is_wellformed():
            return timespans
        if _intersection_offsets((self, argument)) is None:
            timespans.append(dataclasses.replace(self))
            return timespans
        if self.start_offset < argument.start_offset:
            assert isinstance(argument.start_offset, _duration.Offset)
            timespans.append(
                dataclasses.replace(self, stop_offset=argument.start_offset)
            )
        if argument.stop_offset < self.stop_offset:
            assert isinstance(argument.stop_offset, _duration.Offset)
            timespans.append(
                dataclasses.replace(self, start_offset=argument.stop_offset)
            )
        return timespans

    def __xor__(self, argument) -> TimespanList:
        """
        Logical XOR of two timespans.

        Points occupy no time. Grace displacement counts towards temporal extent.

        ..  container:: example

            >>> timespan_1 = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10))
            >>> timespan_2 = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12))
            >>> timespan_3 = abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2))
            >>> timespan_4 = abjad.Timespan(abjad.duration.offset(10), abjad.duration.offset(20))

            >>> timespans = timespan_1 ^ timespan_2
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(5, 1)))
            Timespan(Offset(Fraction(10, 1)), Offset(Fraction(12, 1)))

            >>> timespans = timespan_1 ^ timespan_3
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(0, 1)))
            Timespan(Offset(Fraction(2, 1)), Offset(Fraction(10, 1)))

            Adjacent spans form a single region of uninterrupted odd coverage:

            >>> timespans = timespan_1 ^ timespan_4
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(20, 1)))

            >>> timespans = timespan_2 ^ timespan_3
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(2, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(12, 1)))

            >>> timespans = timespan_2 ^ timespan_4
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(10, 1)))
            Timespan(Offset(Fraction(12, 1)), Offset(Fraction(20, 1)))

            >>> timespans = timespan_3 ^ timespan_4
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(2, 1)))
            Timespan(Offset(Fraction(10, 1)), Offset(Fraction(20, 1)))

        """
        return TimespanList([self, argument]).compute_logical_xor()

    def _as_postscript(
        self, postscript_x_offset, postscript_y_offset, postscript_scale
    ):
        start = float(self.start_offset.fraction) * postscript_scale
        start -= postscript_x_offset
        stop = float(self.stop_offset.fraction) * postscript_scale
        stop -= postscript_x_offset
        strings = [
            f"{_fpa(start)} {_fpa(postscript_y_offset)} moveto",
            f"{_fpa(stop)} {_fpa(postscript_y_offset)} lineto",
            "stroke",
            f"{_fpa(start)} {_fpa(postscript_y_offset + 0.75)} moveto",
            f"{_fpa(start)} {_fpa(postscript_y_offset - 0.75)} lineto",
            "stroke",
            f"{_fpa(stop)} {_fpa(postscript_y_offset + 0.75)} moveto",
            f"{_fpa(stop)} {_fpa(postscript_y_offset - 0.75)} lineto",
            "stroke",
        ]
        return strings

    def _clip(self, window: Timespan) -> Timespan | None:
        """Returns the occupied intersection with the source annotation intact."""
        offsets = _intersection_offsets((self, window))
        if offsets is None:
            return None
        return dataclasses.replace(
            self, start_offset=offsets[0], stop_offset=offsets[1]
        )

    def _set_duration(self, duration: _duration.Duration, anchor) -> Timespan:
        if duration.numerator < 0:
            raise ValueError("Timespan duration must be nonnegative.")
        start, stop = self.offsets()
        fixed, moved = (start, stop) if anchor is _enums.LEFT else (stop, start)
        if not isinstance(fixed, _duration.Offset):
            raise ValueError("Setting a duration requires a finite anchored endpoint.")
        displacement = (
            moved.displacement if isinstance(moved, _duration.Offset) else None
        )
        if anchor is _enums.LEFT:
            stop = _duration.Offset(
                fixed.fraction + duration.as_fraction(), displacement
            )
        else:
            start = _duration.Offset(
                fixed.fraction - duration.as_fraction(), displacement
            )
        if stop < start:
            raise ValueError("Zero duration would reverse the displaced endpoints.")
        return dataclasses.replace(self, start_offset=start, stop_offset=stop)

    def _transform_offsets(
        self, multiplier: fractions.Fraction, anchor: _duration.Offset
    ) -> Timespan:
        """Transform metrical positions while preserving each grace displacement."""

        def transform(
            offset: _duration.Offset | _math.Infinity,
        ) -> _duration.Offset | _math.Infinity:
            if isinstance(offset, _math.Infinity):
                if 0 < multiplier:
                    return offset
                return (
                    infinity
                    if isinstance(offset, _math.NegativeInfinity)
                    else negative_infinity
                )
            fraction = anchor.fraction + multiplier * (
                offset.fraction - anchor.fraction
            )
            return dataclasses.replace(offset, fraction=fraction)

        start = transform(self.start_offset)
        stop = transform(self.stop_offset)
        # Reflection preserves local order when both endpoints share a beat.
        if stop < start:
            start, stop = stop, start
        assert isinstance(start, _duration.Offset | _math.NegativeInfinity)
        return dataclasses.replace(self, start_offset=start, stop_offset=stop)

    def axis(self) -> _duration.Offset:
        """
        Gets arithmetic mean of timespan start- and stop-offsets.

        ..  container:: example

            >>> abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)).axis()
            Offset(Fraction(5, 1))

        """
        start_offset, stop_offset = self.start_offset, self.stop_offset
        if not isinstance(start_offset, _duration.Offset) or not isinstance(
            stop_offset, _duration.Offset
        ):
            raise ValueError("An unbounded timespan has no midpoint.")
        fraction = (start_offset.fraction + stop_offset.fraction) / 2
        return _duration.Offset(fraction)

    def divide_by_proportion(self, proportion: tuple[int, ...]) -> tuple[Timespan, ...]:
        """
        Divides timespan by ``proportion``.

        ..  container:: example

            >>> timespan = abjad.Timespan(abjad.duration.offset(1, 2), abjad.duration.offset(3, 2))
            >>> for x in timespan.divide_by_proportion((1, 2, 1)):
            ...     x
            Timespan(Offset(Fraction(1, 2)), Offset(Fraction(3, 4)))
            Timespan(Offset(Fraction(3, 4)), Offset(Fraction(5, 4)))
            Timespan(Offset(Fraction(5, 4)), Offset(Fraction(3, 2)))

        """
        assert isinstance(proportion, tuple), repr(proportion)
        assert all(isinstance(_, int) for _ in proportion), repr(proportion)
        duration = self.duration()
        if isinstance(duration, _math.Infinity):
            raise ValueError("Can not divide an unbounded timespan by proportion.")
        unit_duration = duration / sum(proportion)
        part_durations = [numerator * unit_duration for numerator in proportion]
        start_offsets = _math.cumulative_sums(
            [self.start_offset] + part_durations, start=None
        )
        offset_pairs = _sequence.nwise(start_offsets)
        result = [Timespan(*offset_pair) for offset_pair in offset_pairs]
        return tuple(result)

    def duration(self) -> _duration.Duration | _math.Infinity:
        """
        Gets duration of timespan.

        ..  container:: example

            >>> abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)).duration()
            Duration(numerator=10, denominator=1)

        """
        return _duration_between(*self.offsets())

    def offsets(
        self,
    ) -> tuple[
        _duration.Offset | _math.NegativeInfinity, _duration.Offset | _math.Infinity
    ]:
        """
        Gets offsets.

        ..  container:: example

            >>> abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)).offsets()
            (Offset(Fraction(0, 1)), Offset(Fraction(10, 1)))

        """
        return self.start_offset, self.stop_offset

    def overlap_with_timespan(
        self, timespan: Timespan
    ) -> _duration.Duration | _math.Infinity:
        """
        Gets duration of overlap with ``timespan``.

        ..  container:: example

            >>> timespan_1 = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(15))
            >>> timespan_2 = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(10))
            >>> timespan_3 = abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(6))
            >>> timespan_4 = abjad.Timespan(abjad.duration.offset(12), abjad.duration.offset(22))

            >>> timespan_1.overlap_with_timespan(timespan_1)
            Duration(numerator=15, denominator=1)

            >>> timespan_1.overlap_with_timespan(timespan_2)
            Duration(numerator=5, denominator=1)

            >>> timespan_1.overlap_with_timespan(timespan_3)
            Duration(numerator=0, denominator=1)

            >>> timespan_1.overlap_with_timespan(timespan_4)
            Duration(numerator=3, denominator=1)

            >>> timespan_2.overlap_with_timespan(timespan_2)
            Duration(numerator=5, denominator=1)

            >>> timespan_2.overlap_with_timespan(timespan_3)
            Duration(numerator=0, denominator=1)

            >>> timespan_2.overlap_with_timespan(timespan_4)
            Duration(numerator=0, denominator=1)

            >>> timespan_3.overlap_with_timespan(timespan_3)
            Duration(numerator=0, denominator=1)

            >>> timespan_3.overlap_with_timespan(timespan_4)
            Duration(numerator=0, denominator=1)

            >>> timespan_4.overlap_with_timespan(timespan_4)
            Duration(numerator=10, denominator=1)

        """
        assert isinstance(timespan, Timespan), repr(timespan)
        offsets = _intersection_offsets((self, timespan))
        if offsets is None:
            return _duration.Duration(0)
        return _duration_between(*offsets)

    def is_wellformed(self) -> bool:
        """
        Is true when timespan start offset precedes timespan stop offset.

        ..  container:: example

            >>> abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)).is_wellformed()
            True

        """
        return self.start_offset < self.stop_offset

    def reflect(self, axis: _duration.Offset | None = None) -> Timespan:
        """
        Reflects timespan about ``axis``.

        Each endpoint keeps its grace displacement. Grace notes at the same
        metrical position retain their order.

        ..  container:: example

            Reverse timespan about timespan axis:

            >>> abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)).reflect()
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))

        ..  container:: example

            Reverse timespan about arbitrary axis:

            >>> timespan = abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6))
            >>> timespan.reflect(axis=abjad.duration.offset(10))
            Timespan(Offset(Fraction(14, 1)), Offset(Fraction(17, 1)))

        """
        if axis is None:
            axis = self.axis()
        assert isinstance(axis, _duration.Offset), repr(axis)
        return self._transform_offsets(fractions.Fraction(-1), axis)

    def round_offsets(
        self, multiplier, anchor=_enums.LEFT, must_be_wellformed=True
    ) -> Timespan:
        """
        Rounds finite metrical positions to multiples of ``multiplier``.

        Preserves infinite endpoints and grace displacements. Endpoints at the
        same metrical position remain wellformed when their displacements
        are strictly increasing.

        If rounding makes the endpoints equal or reverses their order, moves
        the unanchored endpoint one grid step outward. When
        ``must_be_wellformed`` is false, allows equal endpoints and raises
        ValueError for reversed endpoints instead.

        ..  container:: example

            >>> timespan = abjad.Timespan(abjad.duration.offset(1, 5), abjad.duration.offset(4, 5))

            >>> timespan.round_offsets(1)
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(1, 1)))

            >>> timespan.round_offsets(2)
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(2, 1)))

            >>> timespan.round_offsets(2, anchor=abjad.RIGHT)
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(0, 1)))

            >>> timespan.round_offsets(
            ...     2, anchor=abjad.RIGHT, must_be_wellformed=False
            ... )
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(0, 1)))

        """
        multiplier = abs(fractions.Fraction(multiplier))
        assert 0 < multiplier

        def round_offset(offset: _duration.Offset) -> _duration.Offset:
            fraction = round(offset.fraction / multiplier) * multiplier
            return dataclasses.replace(offset, fraction=fraction)

        start, stop = self.offsets()
        if isinstance(start, _duration.Offset):
            start = round_offset(start)
        if isinstance(stop, _duration.Offset):
            stop = round_offset(stop)
        if stop <= start:
            if must_be_wellformed:
                if anchor is _enums.LEFT:
                    assert isinstance(stop, _duration.Offset)
                    stop += multiplier
                else:
                    assert isinstance(start, _duration.Offset)
                    start += -multiplier
            elif stop < start:
                raise ValueError("Rounding would reverse the order of the endpoints.")
        return dataclasses.replace(self, start_offset=start, stop_offset=stop)

    def scale(self, multiplier: fractions.Fraction, anchor=_enums.LEFT) -> Timespan:
        """
        Scales timespan by ``multiplier``.

        The anchored endpoint must be finite. Both displacements are preserved.

        ..  container:: example

            >>> timespan = abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6))

        ..  container:: example

            Scale timespan relative to timespan start offset:

            >>> timespan.scale(abjad.Fraction(2))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(9, 1)))

        ..  container:: example

            Scale timespan relative to timespan stop offset:

            >>> timespan.scale(abjad.Fraction(2), anchor=abjad.RIGHT)
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(6, 1)))

        """
        assert anchor in (_enums.LEFT, _enums.RIGHT)
        fixed = self.start_offset if anchor == _enums.LEFT else self.stop_offset
        if not isinstance(fixed, _duration.Offset):
            raise ValueError("Scaling requires a finite anchor.")
        return self.stretch(multiplier, anchor=fixed)

    def set_duration(self, duration: _duration.Duration) -> Timespan:
        """
        Sets metrical duration while keeping the finite start offset fixed.

        Preserves the stopping displacement. A new finite stop replacing
        infinity has no displacement. Raises ValueError for a negative duration
        or when the resulting endpoints would be reversed.

        ..  container:: example

            >>> timespan = abjad.Timespan(abjad.duration.offset(1, 2), abjad.duration.offset(3, 2))
            >>> timespan.set_duration(abjad.Duration(3, 5))
            Timespan(Offset(Fraction(1, 2)), Offset(Fraction(11, 10)))

        """
        assert isinstance(duration, _duration.Duration), repr(duration)
        return self._set_duration(duration, _enums.LEFT)

    def set_offsets(
        self,
        start_offset: _duration.Offset | None = None,
        stop_offset: _duration.Offset | None = None,
    ) -> Timespan:
        """
        Sets timespan start offset to ``start_offset`` and stop offset to
        ``stop_offset``.

        ..  container:: example

            >>> timespan = abjad.Timespan(abjad.duration.offset(1, 2), abjad.duration.offset(3, 2))

            >>> timespan.set_offsets(stop_offset=abjad.duration.offset(7, 8))
            Timespan(Offset(Fraction(1, 2)), Offset(Fraction(7, 8)))

        ..  container:: example

            Subtracts negative ``start_offset`` from existing stop offset:

            >>> timespan.set_offsets(start_offset=abjad.duration.offset(-1, 2))
            Timespan(Offset(Fraction(1, 1)), Offset(Fraction(3, 2)))

        ..  container:: example

            Subtracts negative ``stop_offset`` from existing stop offset:

            >>> timespan.set_offsets(stop_offset=abjad.duration.offset(-1, 2))
            Timespan(Offset(Fraction(1, 2)), Offset(Fraction(1, 1)))

        """
        if start_offset is not None:
            assert isinstance(start_offset, _duration.Offset), repr(start_offset)
        if stop_offset is not None:
            assert isinstance(stop_offset, _duration.Offset), repr(stop_offset)
        self_start_offset = self.start_offset
        self_stop_offset = self.stop_offset
        assert isinstance(self_start_offset, _duration.Offset)
        assert isinstance(self_stop_offset, _duration.Offset)
        if start_offset is not None and 0 <= start_offset.fraction:
            new_start_offset = start_offset
        elif start_offset is not None and start_offset.fraction < 0:
            new_start_offset = self_stop_offset + start_offset.fraction
        else:
            new_start_offset = self_start_offset
        if stop_offset is not None and 0 <= stop_offset.fraction:
            new_stop_offset = stop_offset
        elif stop_offset is not None and stop_offset.fraction < 0:
            new_stop_offset = self_stop_offset + stop_offset.fraction
        else:
            new_stop_offset = self_stop_offset
        result = dataclasses.replace(
            self,
            start_offset=new_start_offset,
            stop_offset=new_stop_offset,
        )
        return result

    def split_at_offset(self, offset: _duration.Offset) -> TimespanList:
        """
        Split into two parts when ``offset`` happens during timespan.

        ..  container:: example

            >>> timespan = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(5))

            >>> offset = abjad.Offset(abjad.Fraction(2, 1))
            >>> left, right = timespan.split_at_offset(offset)

            >>> left
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(2, 1)))

            >>> right
            Timespan(Offset(Fraction(2, 1)), Offset(Fraction(5, 1)))

            Otherwise return a copy of timespan:

            >>> offset = abjad.Offset(abjad.Fraction(12, 1))
            >>> timespan.split_at_offset(offset)[0]
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(5, 1)))

        """
        assert isinstance(offset, _duration.Offset), repr(offset)
        result = TimespanList()
        if self.start_offset < offset < self.stop_offset:
            left = dataclasses.replace(self, stop_offset=offset)
            right = dataclasses.replace(self, start_offset=offset)
            result.append(left)
            result.append(right)
        else:
            result.append(dataclasses.replace(self))
        return result

    def split_at_offsets(self, offsets: list[_duration.Offset]) -> TimespanList:
        """
        Split into one or more parts when ``offsets`` happens during timespan.

        ..  container:: example

            >>> timespan = abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10))

            >>> fractions_ = [abjad.Fraction(_) for _ in [1, 3, 7]]
            >>> offsets = [abjad.Offset(_) for _ in fractions_]
            >>> timespans = timespan.split_at_offsets(offsets)
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(1, 1)))
            Timespan(Offset(Fraction(1, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(7, 1)))
            Timespan(Offset(Fraction(7, 1)), Offset(Fraction(10, 1)))

            Otherwise return a timespan list containing a copy of timespan:

            >>> offset = abjad.Offset(abjad.Fraction(-100))
            >>> timespans = timespan.split_at_offsets([offset])
            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(10, 1)))

        """
        assert all(isinstance(_, _duration.Offset) for _ in offsets), repr(offsets)
        offsets = [
            offset
            for offset in offsets
            if self.start_offset < offset < self.stop_offset
        ]
        offsets = sorted(set(offsets))
        result = TimespanList()
        right = dataclasses.replace(self)
        for offset in offsets:
            left, right = right.split_at_offset(offset)
            result.append(left)
        result.append(right)
        return result

    def stretch(
        self,
        multiplier: fractions.Fraction,
        anchor: _duration.Offset | None = None,
    ) -> Timespan:
        """
        Stretches timespan by ``multiplier`` relative to ``anchor``.

        Uses the start offset by default. Requires a finite anchor and preserves
        grace displacements.

        .. container:: example

            Stretch relative to timespan start offset:

            >>> timespan = abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(10))
            >>> timespan.stretch(abjad.Fraction(2))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(17, 1)))

        .. container:: example

            Stretch relative to timespan stop offset:

            >>> timespan.stretch(abjad.Fraction(2), abjad.duration.offset(10))
            Timespan(Offset(Fraction(-4, 1)), Offset(Fraction(10, 1)))

        .. container:: example

            Stretch relative to offset prior to timespan:

            >>> timespan.stretch(abjad.Fraction(2), abjad.duration.offset(0, 1))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(20, 1)))

        .. container:: example

            Stretch relative to offset after timespan:

            >>> timespan.stretch(abjad.Fraction(3), abjad.duration.offset(12))
            Timespan(Offset(Fraction(-15, 1)), Offset(Fraction(6, 1)))

        .. container:: example

            Stretch relative to offset that happens during timespan:

            >>> timespan.stretch(abjad.Fraction(2), abjad.duration.offset(4))
            Timespan(Offset(Fraction(2, 1)), Offset(Fraction(16, 1)))

        """
        assert isinstance(multiplier, fractions.Fraction), repr(multiplier)
        assert 0 < multiplier
        if anchor is None:
            if not isinstance(self.start_offset, _duration.Offset):
                raise ValueError("Stretching requires a finite anchor.")
            anchor = self.start_offset
        assert isinstance(anchor, _duration.Offset), repr(anchor)
        return self._transform_offsets(multiplier, anchor)

    def translate(
        self, duration: _duration.Duration = _duration.Duration(0)
    ) -> Timespan:
        """
        Translates timespan by ``duration``.

        ..  container:: example

            >>> timespan = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(10))
            >>> duration = abjad.Duration(2)
            >>> timespan.translate(duration)
            Timespan(Offset(Fraction(7, 1)), Offset(Fraction(12, 1)))

        """
        assert isinstance(duration, _duration.Duration), repr(duration)
        return self.translate_offsets(duration, duration)

    def translate_offsets(
        self,
        start_offset_translation: _duration.Duration = _duration.Duration(0),
        stop_offset_translation: _duration.Duration = _duration.Duration(0),
    ) -> Timespan:
        """
        Translates timespan start offset by ``start_offset_translation`` and
        stop offset by ``stop_offset_translation``.

        ..  container:: example

            >>> timespan = abjad.Timespan(abjad.duration.offset(1, 2), abjad.duration.offset(3, 2))
            >>> duration = abjad.Duration(-1, 8)
            >>> timespan.translate_offsets(start_offset_translation=duration)
            Timespan(Offset(Fraction(3, 8)), Offset(Fraction(3, 2)))

        """
        assert isinstance(start_offset_translation, _duration.Duration), repr(
            start_offset_translation
        )
        assert isinstance(stop_offset_translation, _duration.Duration), repr(
            stop_offset_translation
        )
        new_start_offset, new_stop_offset = self.offsets()
        if isinstance(new_start_offset, _duration.Offset):
            new_start_offset += start_offset_translation
        if isinstance(new_stop_offset, _duration.Offset):
            new_stop_offset += stop_offset_translation
        return dataclasses.replace(
            self,
            start_offset=new_start_offset,
            stop_offset=new_stop_offset,
        )


@dataclasses.dataclass(slots=True)
class TimespanList(list):
    """
    Ordered collection of timespans. An empty list has zero duration
    and no bounding timespan.

    Both ``spans & window`` and ``spans - window`` modify and return
    ``spans``. They keep the portions inside and outside the window,
    respectively, preserving each gesture's annotation and sorting the
    fragments chronologically. Use ``abjad.TimespanList(spans)`` to work
    on a separate list.

    The logical operations also work in place. Use
    ``compute_logical_and()`` for common time, ``compute_logical_or()``
    for all occupied time, ``compute_logical_xor()`` for odd coverage
    and ``compute_exclusive_regions()`` for exactly one active gesture.
    See :doc:`/overview/timespans` for a comparison.

    ..  container:: example

        Contiguous timespan list:

        >>> timespans = abjad.TimespanList([
        ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
        ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
        ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
        ... ])
        >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

        >>> for _ in timespans: _
        Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
        Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))
        Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))

    ..  container:: example

        Overlapping timespan list:

        >>> timespans = abjad.TimespanList([
        ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
        ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
        ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
        ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
        ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
        ... ])
        >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

        >>> for _ in timespans: _
        Timespan(Offset(Fraction(0, 1)), Offset(Fraction(16, 1)))
        Timespan(Offset(Fraction(5, 1)), Offset(Fraction(12, 1)))
        Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(8, 1)))
        Timespan(Offset(Fraction(15, 1)), Offset(Fraction(20, 1)))
        Timespan(Offset(Fraction(24, 1)), Offset(Fraction(30, 1)))

    ..  container:: example

        Empty timespan list:

        >>> abjad.TimespanList()
        TimespanList([])

    Operations on timespan lists work in place.
    """

    def __init__(self, argument=()):
        timespans = argument
        list.__init__(self, timespans)

    def __setitem__(self, i, argument):
        """
        Coerces ``argument`` and sets at ``i``.
        """
        if isinstance(i, int):
            item = argument
            list.__setitem__(self, i, item)
        elif isinstance(i, slice):
            items = argument
            list.__setitem__(self, i, items)

    def append(self, item):
        """
        Coerces ``item`` and appends.
        """
        list.append(self, item)

    def extend(self, items):
        """
        Coerces ``items`` and extends.
        """
        list.extend(self, items)

    def remove(self, item):
        """
        Coerces ``item`` and removes.
        """
        list.remove(self, item)

    def __and__(self, timespan) -> TimespanList:
        """
        Clips each gesture to ``timespan``, preserving its source annotation.

        ..  container:: example

            Keeps material that intersects timespan:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ... ])
            >>> abjad.show(timespans, range_=(-2, 12), scale=0.5) # doctest: +SKIP

            >>> timespan = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(10))
            >>> timespans = timespans & timespan
            >>> abjad.show(timespans, range_=(-2, 12), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(8, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(10, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(10, 1)))

        """
        new_timespans: list[Timespan] = []
        for current_timespan in self[:]:
            result = current_timespan._clip(timespan)
            if result is not None:
                new_timespans.append(result)
        self[:] = sorted(new_timespans)
        return self

    def __repr__(self) -> str:
        """
        Gets interpret representation of timespan list.
        """
        return f"{type(self).__name__}({list(self)})"

    def _compute_regions(
        self, mode: typing.Literal["union", "parity", "exclusive"]
    ) -> TimespanList:
        # Track occurrences by position. Equal spans can represent different
        # gestures, and a single gesture can occur more than once.
        events: dict[_duration.Offset | _math.Infinity, list[int]] = {}
        for i, span in enumerate(self):
            if span.is_wellformed():
                events.setdefault(span.start_offset, []).append(i)
                events.setdefault(span.stop_offset, []).append(i)

        active: dict[int, Timespan] = {}
        regions: list[Timespan] = []
        start: _duration.Offset | _math.NegativeInfinity | None = None
        contributors: list[Timespan] = []
        for offset in sorted(events):
            entering = []
            for i in events[offset]:
                if i in active:
                    del active[i]
                else:
                    active[i] = self[i]
                    entering.append(self[i])
            depth = len(active)
            selected = (
                (mode == "union" and depth > 0)
                or (mode == "parity" and depth % 2 == 1)
                or (mode == "exclusive" and depth == 1)
            )
            # Delay construction until all contributors to the region are known.
            if start is not None and (not selected or mode == "exclusive"):
                assert not isinstance(offset, _math.NegativeInfinity)
                regions.append(_make_region(start, offset, contributors))
                start = None
            if selected:
                if start is None:
                    assert isinstance(offset, _duration.Offset | _math.NegativeInfinity)
                    start = offset
                    contributors = list(active.values())
                else:
                    contributors.extend(entering)
        self[:] = regions
        return self

    def _make_markup(
        self,
        key=None,
        range_=None,
        sort_callable=None,
        sortkey=None,
        scale=None,
    ) -> _indicators.Markup:
        r"""
        Makes markup.

        ..  container:: example

            Illustrates timespans:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespan_operand = abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10))
            >>> timespans = timespans - timespan_operand
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            ..  docs::

                >>> lilypond_file = abjad.illustrate(timespans)
                >>> markup = lilypond_file.items[-1]
                >>> string = abjad.lilypond(markup)
                >>> print(string)
                \markup \column {
                \overlay {
                \translate #'(1.0 . 1)
                \sans \fontsize #-3 \center-align \fraction -2 1
                \translate #'(17.666666666666668 . 1)
                \sans \fontsize #-3 \center-align \fraction 0 1
                \translate #'(59.33333333333334 . 1)
                \sans \fontsize #-3 \center-align \fraction 5 1
                \translate #'(67.66666666666667 . 1)
                \sans \fontsize #-3 \center-align \fraction 6 1
                \translate #'(101.00000000000001 . 1)
                \sans \fontsize #-3 \center-align \fraction 10 1
                \translate #'(117.66666666666667 . 1)
                \sans \fontsize #-3 \center-align \fraction 12 1
                \translate #'(151.0 . 1)
                \sans \fontsize #-3 \center-align \fraction 16 1
                }
                \pad-to-box #'(0 . 82.33333333333333) #'(0 . 8.5)
                \postscript #"
                0.2 setlinewidth
                1 6.5 moveto
                67.66666666666667 6.5 lineto
                stroke
                1 7.25 moveto
                1 5.75 lineto
                stroke
                67.66666666666667 7.25 moveto
                67.66666666666667 5.75 lineto
                stroke
                17.666666666666668 3.5 moveto
                67.66666666666667 3.5 lineto
                stroke
                17.666666666666668 4.25 moveto
                17.666666666666668 2.75 lineto
                stroke
                67.66666666666667 4.25 moveto
                67.66666666666667 2.75 lineto
                stroke
                101.00000000000001 3.5 moveto
                151 3.5 lineto
                stroke
                101.00000000000001 4.25 moveto
                101.00000000000001 2.75 lineto
                stroke
                151 4.25 moveto
                151 2.75 lineto
                stroke
                59.33333333333334 0.5 moveto
                67.66666666666667 0.5 lineto
                stroke
                59.33333333333334 1.25 moveto
                59.33333333333334 -0.25 lineto
                stroke
                67.66666666666667 1.25 moveto
                67.66666666666667 -0.25 lineto
                stroke
                101.00000000000001 0.5 moveto
                117.66666666666667 0.5 lineto
                stroke
                101.00000000000001 1.25 moveto
                101.00000000000001 -0.25 lineto
                stroke
                117.66666666666667 1.25 moveto
                117.66666666666667 -0.25 lineto
                stroke
                0.1 setlinewidth
                [ 0.1 0.2 ] 0 setdash
                1 8.5 moveto
                1 7 lineto
                stroke
                17.666666666666668 8.5 moveto
                17.666666666666668 4 lineto
                stroke
                59.33333333333334 8.5 moveto
                59.33333333333334 1 lineto
                stroke
                67.66666666666667 8.5 moveto
                67.66666666666667 1 lineto
                stroke
                101.00000000000001 8.5 moveto
                101.00000000000001 1 lineto
                stroke
                117.66666666666667 8.5 moveto
                117.66666666666667 1 lineto
                stroke
                151 8.5 moveto
                151 4 lineto
                stroke
                0 0 moveto
                0.99 setgray
                0 0.01 rlineto
                stroke"
                }

        ..  container:: example

            Set ``key`` and ``sort_callable`` together like this to customize timespan
            sorting:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(
            ...         abjad.duration.offset(0), abjad.duration.offset(1, 4), annotation="voice 1"),
            ...     abjad.Timespan(
            ...         abjad.duration.offset(0), abjad.duration.offset(1, 4), annotation="voice 2"),
            ...     abjad.Timespan(
            ...         abjad.duration.offset(0), abjad.duration.offset(1, 4), annotation="voice 10"),
            ... ])

            >>> def to_digit(string):
            ...     return int(string) if string.isdigit() else string

            >>> def human_sorted_keys(pair):
            ...     key, timespan = pair
            ...     values = [to_digit(_) for _ in key.split()]
            ...     hashable_key = tuple(values)
            ...     return hashable_key

            >>> abjad.show(
            ...     timespans,
            ...     key="annotation",
            ...     sort_callable=human_sorted_keys,
            ...     scale=0.5,
            ... ) # doctest: +SKIP

            ..  docs::

                >>> lilypond_file = abjad.illustrate(
                ...     timespans,
                ...     key="annotation",
                ...     sort_callable=human_sorted_keys,
                ... )
                >>> markup = lilypond_file.items[-1]
                >>> string = abjad.lilypond(markup)
                >>> print(string)
                \markup
                \left-column {
                \fontsize #-1 \sans \line { "voice 1:" }
                \vspace #0.5
                \column {
                \overlay {
                \translate #'(1.0 . 1)
                \sans \fontsize #-3 \center-align \fraction 0 1
                \translate #'(151.0 . 1)
                \sans \fontsize #-3 \center-align \fraction 1 4
                }
                \pad-to-box #'(0 . 149.0) #'(0 . 2.5)
                \postscript #"
                0.2 setlinewidth
                1 0.5 moveto
                151 0.5 lineto
                stroke
                1 1.25 moveto
                1 -0.25 lineto
                stroke
                151 1.25 moveto
                151 -0.25 lineto
                stroke
                0.1 setlinewidth
                [ 0.1 0.2 ] 0 setdash
                1 2.5 moveto
                1 1 lineto
                stroke
                151 2.5 moveto
                151 1 lineto
                stroke
                0 0 moveto
                0.99 setgray
                0 0.01 rlineto
                stroke"
                }
                \vspace #0.5
                \fontsize #-1 \sans \line { "voice 2:" }
                \vspace #0.5
                \column {
                \overlay {
                \translate #'(1.0 . 1)
                \sans \fontsize #-3 \center-align \fraction 0 1
                \translate #'(151.0 . 1)
                \sans \fontsize #-3 \center-align \fraction 1 4
                }
                \pad-to-box #'(0 . 149.0) #'(0 . 2.5)
                \postscript #"
                0.2 setlinewidth
                1 0.5 moveto
                151 0.5 lineto
                stroke
                1 1.25 moveto
                1 -0.25 lineto
                stroke
                151 1.25 moveto
                151 -0.25 lineto
                stroke
                0.1 setlinewidth
                [ 0.1 0.2 ] 0 setdash
                1 2.5 moveto
                1 1 lineto
                stroke
                151 2.5 moveto
                151 1 lineto
                stroke
                0 0 moveto
                0.99 setgray
                0 0.01 rlineto
                stroke"
                }
                \vspace #0.5
                \fontsize #-1 \sans \line { "voice 10:" }
                \vspace #0.5
                \column {
                \overlay {
                \translate #'(1.0 . 1)
                \sans \fontsize #-3 \center-align \fraction 0 1
                \translate #'(151.0 . 1)
                \sans \fontsize #-3 \center-align \fraction 1 4
                }
                \pad-to-box #'(0 . 149.0) #'(0 . 2.5)
                \postscript #"
                0.2 setlinewidth
                1 0.5 moveto
                151 0.5 lineto
                stroke
                1 1.25 moveto
                1 -0.25 lineto
                stroke
                151 1.25 moveto
                151 -0.25 lineto
                stroke
                0.1 setlinewidth
                [ 0.1 0.2 ] 0 setdash
                1 2.5 moveto
                1 1 lineto
                stroke
                151 2.5 moveto
                151 1 lineto
                stroke
                0 0 moveto
                0.99 setgray
                0 0.01 rlineto
                stroke"
                }
                }

        """
        if not self:
            return _indicators.Markup(r"\markup \null")
        maximum: _duration.Offset
        minimum: _duration.Offset
        if isinstance(range_, Timespan):
            start_offset = range_.start_offset
            assert isinstance(start_offset, _duration.Offset)
            stop_offset = range_.stop_offset
            assert isinstance(stop_offset, _duration.Offset)
            minimum = start_offset
            maximum = stop_offset
        elif range_ is not None:
            minimum, maximum = range_
        else:
            self_start_offset = self.start_offset()
            assert isinstance(self_start_offset, _duration.Offset)
            self_stop_offset = self.stop_offset()
            assert isinstance(self_stop_offset, _duration.Offset)
            minimum, maximum = self_start_offset, self_stop_offset
        if scale is None:
            scale = 1.0
        assert 0 < scale
        minimum_float = float(minimum.fraction)
        maximum_float = float(maximum.fraction)
        postscript_scale = 150.0 / (maximum_float - minimum_float)
        postscript_scale *= float(scale)
        postscript_x_offset = (minimum_float * postscript_scale) - 1
        if key is None:
            string = _make_timespan_list_markup(
                self,
                postscript_x_offset,
                postscript_scale,
                sortkey=sortkey,
            )
            markup = _indicators.Markup(rf"\markup {string}")
        else:
            timespan_lists = {}
            for timespan in self:
                value = getattr(timespan, key)
                if value not in timespan_lists:
                    timespan_lists[value] = type(self)()
                timespan_lists[value].append(timespan)
            strings = []
            generator = sorted(timespan_lists.items(), key=sort_callable)
            for i, item in enumerate(generator):
                value, timespans = item
                timespans.sort()
                if 0 < i:
                    string = r"\vspace #0.5"
                    strings.append(string)
                string = rf'\fontsize #-1 \sans \line {{ "{value}:" }}'
                strings.append(string)
                string = r"\vspace #0.5"
                strings.append(string)
                string = _make_timespan_list_markup(
                    timespans,
                    postscript_x_offset,
                    postscript_scale,
                    sortkey=sortkey,
                )
                strings.append(string)
            string = "\n".join(strings)
            markup = _indicators.Markup(f"\\markup\n\\left-column {{\n{string}\n}}")
        return markup

    def __invert__(self) -> TimespanList:
        """
        Returns gaps within the bounding timespan, or an empty list when empty.

        ..  container:: example

            Inverts timespans:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> abjad.show(~timespans, range_=(-2, 30), scale=0.5) # doctest: +SKIP

            >>> for _ in ~timespans: _
            Timespan(Offset(Fraction(8, 1)), Offset(Fraction(15, 1)))
            Timespan(Offset(Fraction(20, 1)), Offset(Fraction(24, 1)))

        ..  container:: example

            Inverts contiguous timespans:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> ~timespans
            TimespanList([])

        """
        result = type(self)()
        bounding_timespan = self.timespan()
        if bounding_timespan is None:
            return result
        result.append(bounding_timespan)
        for timespan in self:
            result = result - timespan
        return result

    def __sub__(self, timespan) -> TimespanList:
        """
        Deletes material that intersects ``timespan``.

        ..  container:: example

            Deletes material that intersects timespan:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespan = abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(10))
            >>> timespans = timespans - timespan

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(5, 1)))
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(5, 1)))
            Timespan(Offset(Fraction(10, 1)), Offset(Fraction(12, 1)))
            Timespan(Offset(Fraction(10, 1)), Offset(Fraction(16, 1)))


            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

        """
        new_timespans: list[Timespan] = []
        for current_timespan in self[:]:
            result = current_timespan - timespan
            new_timespans.extend(result)
        self[:] = sorted(new_timespans)
        return self

    def all_are_contiguous(self) -> bool:
        """
        Is true when all timespans are contiguous.

        ..  container:: example

            Is true when all timespans are contiguous:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.all_are_contiguous()
            True

        ..  container:: example

            Is false when timespans not contiguous:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.all_are_contiguous()
            False

        ..  container:: example

            Is true when timespan list is empty:

            >>> abjad.TimespanList().all_are_contiguous()
            True

        """
        if len(self) <= 1:
            return True
        timespans = sorted(self[:])
        last_stop_offset = timespans[0].stop_offset
        for timespan in timespans[1:]:
            if timespan.start_offset != last_stop_offset:
                return False
            last_stop_offset = timespan.stop_offset
        return True

    def all_are_nonoverlapping(self) -> bool:
        """
        Is true when all timespans are nonoverlapping.

        Points occupy no time. Distinct grace displacements can enclose
        occupied time even when metrical duration is zero.

        ..  container:: example

            Is true when all timespans are nonoverlapping:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.all_are_nonoverlapping()
            True

        ..  container:: example

            Is false when timespans are overlapping:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.all_are_nonoverlapping()
            False

        ..  container:: example

            Is true when timespan list is empty:

            >>> abjad.TimespanList().all_are_nonoverlapping()
            True

            >>> zero, one, two = map(abjad.duration.offset, range(3))
            >>> spans = [abjad.Timespan(zero, two), abjad.Timespan(one, one)]
            >>> abjad.TimespanList(spans).all_are_nonoverlapping()
            True

        """
        timespans = sorted(span for span in self if span.is_wellformed())
        if len(timespans) <= 1:
            return True
        last_stop_offset = timespans[0].stop_offset
        for timespan in timespans[1:]:
            if timespan.start_offset < last_stop_offset:
                return False
            if last_stop_offset < timespan.stop_offset:
                last_stop_offset = timespan.stop_offset
        return True

    def all_are_wellformed(self) -> bool:
        """
        Is true when all timespans are wellformed.

        Is false when timespans are not all wellformed.

        ..  container:: example

            Is true when all timespans are wellformed:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.all_are_wellformed()
            True

        ..  container:: example

            Is true when all timespans are wellformed:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.all_are_wellformed()
            True

        ..  container:: example

            Is true when timespan list is empty:

            >>> abjad.TimespanList().all_are_wellformed()
            True

        """
        return all(timespan.is_wellformed() for timespan in self)

    def axis(self) -> _duration.Offset | None:
        """
        Gets midpoint of finite bounds. Returns None for empty or unbounded lists.

        ..  container:: example

            Gets axis:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.axis()
            Offset(Fraction(5, 1))

        ..  container:: example

            Gets axis:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.axis()
            Offset(Fraction(14, 1))

        ..  container:: example

            Gets none when timespan list is empty:

            >>> abjad.TimespanList().axis() is None
            True

        """
        start_offset = self.start_offset()
        stop_offset = self.stop_offset()
        if isinstance(start_offset, _duration.Offset) and isinstance(
            stop_offset, _duration.Offset
        ):
            fraction = (start_offset.fraction + stop_offset.fraction) / 2
            return _duration.Offset(fraction)
        return None

    def duration(self) -> _duration.Duration | _math.Infinity:
        """
        Gets bounding duration, including gaps. Returns zero for an empty list.

        ..  container:: example

            Gets duration:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.duration()
            Duration(numerator=10, denominator=1)

        ..  container:: example

            Gets duration:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.duration()
            Duration(numerator=32, denominator=1)

        ..  container:: example

            Gets zero when timespan list is empty:

            >>> abjad.TimespanList().duration()
            Duration(numerator=0, denominator=1)

        """
        timespan = self.timespan()
        if timespan is None:
            return _duration.Duration(0)
        return timespan.duration()

    def is_sorted(self) -> bool:
        """
        Is true when timespans are in time order.

        ..  container:: example

            Is true when timespans are sorted:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.is_sorted()
            True

        ..  container:: example

            Is false when timespans are not sorted:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.is_sorted()
            False

        """
        if len(self) < 2:
            return True
        pairs = _sequence.nwise(self)
        for left_timespan, right_timespan in pairs:
            if right_timespan.start_offset < left_timespan.start_offset:
                return False
            if left_timespan.start_offset == right_timespan.start_offset:
                if right_timespan.stop_offset < left_timespan.stop_offset:
                    return False
        return True

    def start_offset(self) -> _duration.Offset | _math.NegativeInfinity | None:
        """
        Gets start offset.

        Defined equal to earliest start offset of any timespan in list.

        ..  container:: example

            Gets start offset:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.start_offset()
            Offset(Fraction(0, 1))

        ..  container:: example

            Gets start offset:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.start_offset()
            Offset(Fraction(-2, 1))

        ..  container:: example

            Gets None when timespan list is empty:

            >>> abjad.TimespanList().start_offset() is None
            True

        """
        return min((timespan.start_offset for timespan in self), default=None)

    def stop_offset(self) -> _duration.Offset | _math.Infinity | None:
        """
        Gets stop offset.

        Defined equal to latest stop offset of any timespan.

        ..  container:: example

            Gets stop offset:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.stop_offset()
            Offset(Fraction(10, 1))

        ..  container:: example

            Gets stop offset:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans.stop_offset()
            Offset(Fraction(30, 1))

        ..  container:: example

            Gets None when timespan list is empty:

            >>> abjad.TimespanList().stop_offset() is None
            True

        """
        return max((timespan.stop_offset for timespan in self), default=None)

    def timespan(self) -> Timespan | None:
        """
        Gets timespan of timespan list.

        ..  container:: example

            Gets timespan:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> abjad.show(timespans.timespan(), range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> timespans.timespan()
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            Gets timespan:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> abjad.show(timespans.timespan(), range_=(0, 30), scale=0.5) # doctest: +SKIP

            >>> timespans.timespan()
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(30, 1)))

        ..  container:: example

            Gets None when list is empty:

            >>> abjad.TimespanList().timespan() is None
            True

        """
        start_offset = self.start_offset()
        stop_offset = self.stop_offset()
        if start_offset is None or stop_offset is None:
            return None
        return Timespan(start_offset, stop_offset)

    ### PUBLIC METHODS ###

    def clip_timespan_durations(
        self,
        minimum: int | fractions.Fraction | _duration.Duration | None = None,
        maximum: int | fractions.Fraction | _duration.Duration | None = None,
        anchor=_enums.LEFT,
    ) -> TimespanList:
        """
        Returns a new list with durations clipped to the given nonnegative limits.

        Keeps each selected endpoint fixed and preserves finite endpoint
        displacements. Only timespans that change require a finite anchor.
        Raises ValueError for inconsistent limits or reversed endpoints.

        ..  container:: example

            Clips timespan durations:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(1)),
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.clip_timespan_durations(minimum=5)
            >>> abjad.show(timespans, range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(5, 1)))
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            Clips timespan durations:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(1)),
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.clip_timespan_durations(maximum=5)
            >>> abjad.show(timespans, range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(1, 1)))
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(5, 1)))

        ..  container:: example

            Clips timespan durations:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(1)),
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.clip_timespan_durations(
            ...     minimum=3,
            ...     maximum=7,
            ... )
            >>> abjad.show(timespans, range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(7, 1)))

        ..  container:: example

            Clips timespan durations:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(1)),
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, range_=(-2, 10), scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.clip_timespan_durations(
            ...     minimum=3,
            ...     maximum=7,
            ...     anchor=abjad.RIGHT,
            ... )
            >>> abjad.show(timespans, range_=(-2, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(1, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(10, 1)))


        """
        assert anchor in (_enums.LEFT, _enums.RIGHT)

        def normalize(
            limit: int | fractions.Fraction | _duration.Duration | None,
        ) -> _duration.Duration | None:
            if limit is None:
                return None
            if isinstance(limit, int | fractions.Fraction):
                limit = _duration.Duration(*limit.as_integer_ratio())
            if not isinstance(limit, _duration.Duration):
                raise TypeError(f"Expected an integer, fraction or duration: {limit!r}")
            if limit.numerator < 0:
                raise ValueError("Duration limits must be nonnegative.")
            return limit

        lower, upper = normalize(minimum), normalize(maximum)
        if lower is not None and upper is not None and upper < lower:
            raise ValueError("Minimum duration exceeds maximum duration.")
        timespans = type(self)()
        for timespan in self:
            duration = timespan.duration()
            if lower is not None and duration < lower:
                timespan = timespan._set_duration(lower, anchor)
            elif upper is not None and upper < duration:
                timespan = timespan._set_duration(upper, anchor)
            timespans.append(timespan)
        return timespans

    def compute_logical_and(self) -> TimespanList:
        """
        Computes logical AND of timespans. Keeps a common annotation when all agree.

        Same as setwise intersection. Any point makes the intersection empty.

        Operates in place and returns timespan list.

        ..  container:: example

            Computes logical AND:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_and()
            >>> abjad.show(timespans, range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            Computes logical AND:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_and()
            >>> abjad.show(timespans, range_=(0, 12), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            Computes logical AND:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ... ])
            >>> abjad.show(timespans, range_=(-2, 12), scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_and()
            >>> abjad.show(timespans, range_=(-2, 12), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(8, 1)))

        """
        if not self:
            return self
        offsets = _intersection_offsets(self)
        if offsets is None:
            self.clear()
        elif 1 < len(self):
            self[:] = [_make_region(*offsets, self)]
        return self

    def compute_logical_or(self) -> TimespanList:
        """
        Computes the maximal connected regions occupied by one or more gestures.

        Ignores points. Keeps a common annotation when all contributors agree
        and otherwise clears it.

        Operates in place and returns timespan list.

        ..  container:: example

            >>> timespans = abjad.TimespanList()
            >>> timespans = timespans.compute_logical_or()

            >>> timespans
            TimespanList([])

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_or()
            >>> abjad.show(timespans, range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_or()
            >>> abjad.show(timespans, range_=(0, 12), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(12, 1)))

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2)),
            ... ])
            >>> abjad.show(timespans, range_=(-2, 12), scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_or()
            >>> abjad.show(timespans, range_=(-2, 12), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(12, 1)))

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2)),
            ...     abjad.Timespan(abjad.duration.offset(10), abjad.duration.offset(20)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_or()
            >>> abjad.show(timespans, range_=(-2, 20), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(2, 1)))
            Timespan(Offset(Fraction(10, 1)), Offset(Fraction(20, 1)))

        """
        return self._compute_regions("union")

    def compute_logical_xor(self) -> TimespanList:
        """
        Computes the maximal connected regions occupied by an odd number of gestures.

        Ignores points. Keeps a common annotation when all contributors agree
        and otherwise clears it. Use ``compute_exclusive_regions()`` for the
        former exactly-one behavior.

        Operates in place and returns timespan list.

        ..  container:: example

            >>> timespans = abjad.TimespanList()
            >>> timespans = timespans.compute_logical_xor()

            >>> timespans
            TimespanList([])

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_xor()
            >>> abjad.show(timespans, range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ... ])
            >>> abjad.show(timespans, range_=(0, 12), scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_xor()
            >>> abjad.show(timespans, range_=(0, 12), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(5, 1)))
            Timespan(Offset(Fraction(10, 1)), Offset(Fraction(12, 1)))

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2)),
            ... ])
            >>> abjad.show(timespans, range_=(0, 12), scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_xor()
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(0, 1)))
            Timespan(Offset(Fraction(2, 1)), Offset(Fraction(5, 1)))
            Timespan(Offset(Fraction(10, 1)), Offset(Fraction(12, 1)))

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(2)),
            ...     abjad.Timespan(abjad.duration.offset(10), abjad.duration.offset(20)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_xor()
            >>> abjad.show(timespans, range_=(-2, 20), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(2, 1)))
            Timespan(Offset(Fraction(10, 1)), Offset(Fraction(20, 1)))

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(4), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(2), abjad.duration.offset(6)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_xor()
            >>> abjad.show(timespans, range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(2, 1)))
            Timespan(Offset(Fraction(4, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(8, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.compute_logical_xor()

            >>> timespans
            TimespanList([])

        """
        return self._compute_regions("parity")

    def compute_exclusive_regions(self) -> TimespanList:
        """
        Keeps regions occupied by exactly one gesture, in place.

        Preserves the contributing gesture's annotation and separates adjacent
        gestures even when their annotations agree. Ignores points.

        ..  container:: example

            >>> offset = abjad.duration.offset
            >>> spans = abjad.TimespanList([
            ...     abjad.Timespan(offset(0), offset(10)),
            ...     abjad.Timespan(offset(4), offset(8)),
            ...     abjad.Timespan(offset(2), offset(6)),
            ... ])
            >>> for span in spans.compute_exclusive_regions(): span
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(2, 1)))
            Timespan(Offset(Fraction(8, 1)), Offset(Fraction(10, 1)))

        """
        return self._compute_regions("exclusive")

    def compute_overlap_factor(
        self, timespan: Timespan | None = None
    ) -> fractions.Fraction:
        """
        Computes overlap factor in the given timespan or the bounding timespan.

        Raises ValueError when the window is absent, unbounded or of zero duration.

        ..  container:: example

            Example timespan list:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(15)),
            ...     abjad.Timespan(abjad.duration.offset(20), abjad.duration.offset(25)),
            ...     abjad.Timespan(abjad.duration.offset(20), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

        ..  container:: example

            Computes overlap factor across the entire list:

            >>> timespans.compute_overlap_factor()
            Fraction(7, 6)

        ..  container:: example

            Computes overlap factor within a specific timespan:

            >>> timespans.compute_overlap_factor(
            ...     timespan=abjad.Timespan(abjad.duration.offset(-15), abjad.duration.offset(0))
            ... )
            Fraction(0, 1)

        ..  container:: example

            Computes overlap factor:

            >>> timespans.compute_overlap_factor(
            ...     timespan=abjad.Timespan(abjad.duration.offset(-10), abjad.duration.offset(5))
            ... )
            Fraction(1, 3)

        ..  container:: example

            Computes overlap factor:

            >>> timespans.compute_overlap_factor(
            ...     timespan=abjad.Timespan(abjad.duration.offset(-5), abjad.duration.offset(10))
            ... )
            Fraction(1, 1)

        ..  container:: example

            Computes overlap factor:

            >>> timespans.compute_overlap_factor(
            ...     timespan=abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(15))
            ... )
            Fraction(4, 3)

        ..  container:: example

            Computes overlap factor:

            >>> timespans.compute_overlap_factor(
            ...     timespan=abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(20))
            ... )
            Fraction(1, 1)

        ..  container:: example

            Computes overlap factor:

            >>> timespans.compute_overlap_factor(
            ...     timespan=abjad.Timespan(abjad.duration.offset(10), abjad.duration.offset(25))
            ... )
            Fraction(1, 1)

        ..  container:: example

            Computes overlap factor:

            >>> timespans.compute_overlap_factor(
            ...     timespan=abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(30))
            ... )
            Fraction(1, 1)

        """
        if timespan is None:
            timespan = self.timespan()
        if timespan is None:
            raise ValueError("An empty list requires an explicit reference timespan.")
        duration = timespan.duration()
        if isinstance(duration, _math.Infinity) or duration <= _duration.Duration(0):
            raise ValueError("Reference timespan must have finite, positive duration.")
        total_overlap = _duration.Duration(0)
        for item in self:
            overlap = item.overlap_with_timespan(timespan)
            assert isinstance(overlap, _duration.Duration)
            total_overlap += overlap
        return total_overlap / duration

    def compute_overlap_factor_mapping(self) -> dict[Timespan, fractions.Fraction]:
        """
        Maps each region between consecutive metrical boundaries to its density.

        Counts active timespans with multiplicity, including on unbounded
        regions. Ignores grace displacement and retains boundaries even when
        density does not change. Gaps have density zero.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(15)),
            ...     abjad.Timespan(abjad.duration.offset(20), abjad.duration.offset(25)),
            ...     abjad.Timespan(abjad.duration.offset(20), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> mapping = timespans.compute_overlap_factor_mapping()
            >>> for timespan, overlap_factor in mapping.items():
            ...     timespan.start_offset, timespan.stop_offset, overlap_factor
            ...
            (Offset(Fraction(0, 1)), Offset(Fraction(5, 1)), Fraction(1, 1))
            (Offset(Fraction(5, 1)), Offset(Fraction(10, 1)), Fraction(2, 1))
            (Offset(Fraction(10, 1)), Offset(Fraction(15, 1)), Fraction(1, 1))
            (Offset(Fraction(15, 1)), Offset(Fraction(20, 1)), Fraction(0, 1))
            (Offset(Fraction(20, 1)), Offset(Fraction(25, 1)), Fraction(2, 1))
            (Offset(Fraction(25, 1)), Offset(Fraction(30, 1)), Fraction(1, 1))

        """
        changes: collections.Counter[_duration.Offset | _math.Infinity] = (
            collections.Counter()
        )
        for timespan in self:
            start, stop = timespan.offsets()
            if isinstance(start, _duration.Offset):
                start = _duration.Offset(start.fraction)
            if isinstance(stop, _duration.Offset):
                stop = _duration.Offset(stop.fraction)
            # Keep zero counts so simultaneous starts and stops still partition time.
            changes[start] += 1
            changes[stop] -= 1
        mapping = {}
        density = 0
        for start_offset, stop_offset in _sequence.nwise(sorted(changes)):
            density += changes[start_offset]
            region = Timespan(start_offset, stop_offset)
            mapping[region] = fractions.Fraction(density)
        return mapping

    def count_offsets(self) -> OffsetCounter:
        """
        Counts finite starts and stops, including both events at each point.

        ..  container:: example

            Counts offsets:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))

            >>> offset_counter = timespans.count_offsets()
            >>> abjad.show(offset_counter, range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> for offset, count in sorted(
            ...     timespans.count_offsets().items.items()):
            ...     offset, count
            ...
            (Offset(Fraction(0, 1)), 1)
            (Offset(Fraction(3, 1)), 2)
            (Offset(Fraction(6, 1)), 2)
            (Offset(Fraction(10, 1)), 1)

        ..  container:: example

            Counts offsets:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(16, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(12, 1)))
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(8, 1)))
            Timespan(Offset(Fraction(15, 1)), Offset(Fraction(20, 1)))
            Timespan(Offset(Fraction(24, 1)), Offset(Fraction(30, 1)))

            >>> offset_counter = timespans.count_offsets()
            >>> abjad.show(offset_counter, range_=(0, 30), scale=0.5) # doctest: +SKIP

            >>> for offset, count in sorted(
            ...     timespans.count_offsets().items.items()):
            ...     offset, count
            ...
            (Offset(Fraction(-2, 1)), 1)
            (Offset(Fraction(0, 1)), 1)
            (Offset(Fraction(5, 1)), 1)
            (Offset(Fraction(8, 1)), 1)
            (Offset(Fraction(12, 1)), 1)
            (Offset(Fraction(15, 1)), 1)
            (Offset(Fraction(16, 1)), 1)
            (Offset(Fraction(20, 1)), 1)
            (Offset(Fraction(24, 1)), 1)
            (Offset(Fraction(30, 1)), 1)

        ..  container:: example

            Counts offsets:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(9)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> offset_counter = timespans.count_offsets()
            >>> abjad.show(offset_counter, range_=(0, 9), scale=0.5) # doctest: +SKIP

            >>> for offset, count in sorted(
            ...     timespans.count_offsets().items.items()):
            ...     offset, count
            ...
            (Offset(Fraction(0, 1)), 3)
            (Offset(Fraction(3, 1)), 1)
            (Offset(Fraction(6, 1)), 1)
            (Offset(Fraction(9, 1)), 1)

        """
        return OffsetCounter(self)

    def explode(self, inventory_count=None) -> tuple[TimespanList, ...]:
        """
        Explodes timespans into timespan lists, avoiding overlap, and
        distributing density as evenly as possible.

        Uses the minimum number of layers unless inventory_count is given.
        Preserves the allocation in list order unless it uses extra layers
        or creates avoidable overlap. In that case, retries in start order
        and restores the original relative order within each layer.

        Grace displacement counts for temporal conflict. Points occupy no time.
        Balances layers by number of unbounded spans and then by total finite
        duration.

        ..  container:: example

            Example timespan list:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(13)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(8), abjad.duration.offset(9)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(23)),
            ...     abjad.Timespan(abjad.duration.offset(16), abjad.duration.offset(21)),
            ...     abjad.Timespan(abjad.duration.offset(17), abjad.duration.offset(19)),
            ...     abjad.Timespan(abjad.duration.offset(19), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(25), abjad.duration.offset(30)),
            ...     abjad.Timespan(abjad.duration.offset(26), abjad.duration.offset(29)),
            ...     abjad.Timespan(abjad.duration.offset(32), abjad.duration.offset(34)),
            ...     abjad.Timespan(abjad.duration.offset(34), abjad.duration.offset(37)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

        ..  container:: example

            Explodes these timespans into three nonoverlapping lists:

            >>> for exploded_timespan_list in timespans.explode():
            ...     for _ in exploded_timespan_list: _
            ...     "---"
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(13, 1)))
            Timespan(Offset(Fraction(17, 1)), Offset(Fraction(19, 1)))
            Timespan(Offset(Fraction(19, 1)), Offset(Fraction(20, 1)))
            Timespan(Offset(Fraction(34, 1)), Offset(Fraction(37, 1)))
            '---'
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))
            Timespan(Offset(Fraction(16, 1)), Offset(Fraction(21, 1)))
            Timespan(Offset(Fraction(25, 1)), Offset(Fraction(30, 1)))
            '---'
            Timespan(Offset(Fraction(8, 1)), Offset(Fraction(9, 1)))
            Timespan(Offset(Fraction(15, 1)), Offset(Fraction(23, 1)))
            Timespan(Offset(Fraction(26, 1)), Offset(Fraction(29, 1)))
            Timespan(Offset(Fraction(32, 1)), Offset(Fraction(34, 1)))
            '---'

        ..  container:: example

            Explodes the same timespans into six lists:

            >>> for exploded_timespan_list in timespans.explode(inventory_count=6):
            ...     for _ in exploded_timespan_list: _
            ...     "---"
            Timespan(Offset(Fraction(16, 1)), Offset(Fraction(21, 1)))
            Timespan(Offset(Fraction(34, 1)), Offset(Fraction(37, 1)))
            '---'
            Timespan(Offset(Fraction(15, 1)), Offset(Fraction(23, 1)))
            '---'
            Timespan(Offset(Fraction(8, 1)), Offset(Fraction(9, 1)))
            Timespan(Offset(Fraction(17, 1)), Offset(Fraction(19, 1)))
            Timespan(Offset(Fraction(19, 1)), Offset(Fraction(20, 1)))
            Timespan(Offset(Fraction(26, 1)), Offset(Fraction(29, 1)))
            '---'
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))
            Timespan(Offset(Fraction(32, 1)), Offset(Fraction(34, 1)))
            '---'
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(13, 1)))
            '---'
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(25, 1)), Offset(Fraction(30, 1)))
            '---'

        """
        assert isinstance(inventory_count, type(None) | int)
        if isinstance(inventory_count, int):
            assert 0 < inventory_count

        def overlap(
            layer: list[int], span: Timespan
        ) -> tuple[int, _duration.Duration, int]:
            unbounded = grace = 0
            duration = _duration.Duration(0)
            for position in layer:
                other = self[position]
                offsets = _intersection_offsets((span, other))
                if offsets is None:
                    continue
                start, stop = offsets
                if not isinstance(start, _duration.Offset) or not isinstance(
                    stop, _duration.Offset
                ):
                    unbounded += 1
                elif start.fraction == stop.fraction:
                    grace += 1
                else:
                    duration += stop - start
            return unbounded, duration, grace

        def allocate(order: list[int]) -> tuple[list[list[int]], bool]:
            # Seed fixed layers from the last to the first, as in the original allocator.
            layers: list[list[int]] = [[] for _ in range(inventory_count or 0)]
            no_overlap = (0, _duration.Duration(0), 0)
            has_conflict = False
            loads = [(0, _duration.Duration(0)) for _ in layers]
            for index, position in enumerate(order):
                span = self[position]
                if index < len(layers) and inventory_count is not None:
                    i = len(layers) - index - 1
                else:
                    candidates = (
                        (overlap(layer, span), loads[i], i)
                        for i, layer in enumerate(layers)
                    )
                    best = min(candidates, default=None)
                    if best is not None and (
                        inventory_count is not None or best[0] == no_overlap
                    ):
                        has_conflict |= best[0] != no_overlap
                        i = best[2]
                    else:
                        i = len(layers)
                        layers.append([])
                        loads.append((0, _duration.Duration(0)))
                layers[i].append(position)
                unbounded, finite = loads[i]
                duration = span.duration()
                if isinstance(duration, _math.Infinity):
                    unbounded += 1
                else:
                    finite += duration
                loads[i] = unbounded, finite
            return layers, has_conflict

        # Count simultaneous gestures at complete offsets, including grace
        # displacement. Net changes cancel at shared endpoints and points.
        changes: collections.Counter[_duration.Offset | _math.Infinity] = (
            collections.Counter()
        )
        for span in self:
            changes[span.start_offset] += 1
            changes[span.stop_offset] -= 1
        minimum = 1 if self else 0
        active = 0
        for offset in sorted(changes):
            active += changes[offset]
            minimum = max(minimum, active)

        order = list(range(len(self)))
        groups, has_conflict = allocate(order)
        if inventory_count is None:
            retry = len(groups) > minimum
        else:
            retry = inventory_count >= minimum and has_conflict
        if retry:
            order.sort(key=lambda i: self[i].start_offset)
            groups, _ = allocate(order)
            for group in groups:
                group.sort()
        return tuple(type(self)([self[i] for i in group]) for group in groups)

    def timespan_that_satisfies_time_relation(self, time_relation):
        """
        Gets timespan that satisifies ``time_relation``.

        Returns timespan when timespan list contains exactly one timespan that
        satisfies ``time_relation``.

        Raises exception when timespan list contains no timespan that satisfies
        ``time_relation``.

        Raises exception when timespan list contains more than one timespan
        that satisfies ``time_relation``.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespan = abjad.Timespan(abjad.duration.offset(2), abjad.duration.offset(5))
            >>> time_relation = lambda _: timespan.start_offset < _.start_offset < timespan.stop_offset
            >>> timespan = timespans.timespan_that_satisfies_time_relation(
            ...     time_relation
            ... )
            >>> abjad.show(timespan, range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> timespan
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))

        """
        timespans = self.timespans_that_satisfy_time_relation(time_relation)
        if len(timespans) == 1:
            return timespans[0]
        elif 1 < len(timespans):
            raise Exception("extra timespan.")
        else:
            raise Exception("missing timespan.")

    def timespans_that_satisfy_time_relation(self, time_relation) -> TimespanList:
        """
        Gets timespans that satisfy ``time_relation``.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespan = abjad.Timespan(abjad.duration.offset(2), abjad.duration.offset(8))
            >>> time_relation = lambda _: timespan.start_offset < _.start_offset < timespan.stop_offset
            >>> timespans = timespans.timespans_that_satisfy_time_relation(
            ...     time_relation
            ... )
            >>> abjad.show(timespans, range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))

        """
        result = []
        for timespan in self:
            if time_relation(timespan):
                result.append(timespan)
        return type(self)(result)

    def has_timespan_that_satisfies_time_relation(self, time_relation) -> bool:
        """
        Is true when list has matching timespan.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespan = abjad.Timespan(abjad.duration.offset(2), abjad.duration.offset(8))
            >>> time_relation = lambda _: timespan.start_offset < _.start_offset < timespan.stop_offset
            >>> timespans.has_timespan_that_satisfies_time_relation(time_relation)
            True

            Is false when list does not have matching timespan:

            >>> timespan = abjad.Timespan(abjad.duration.offset(10), abjad.duration.offset(20))
            >>> timespans.has_timespan_that_satisfies_time_relation(time_relation)
            False

        """
        return bool(self.timespans_that_satisfy_time_relation(time_relation))

    def partition(self, include_tangent_timespans=False) -> tuple[TimespanList, ...]:
        """
        Partitions timespans into groups connected by temporal overlap.

        Each point forms its own group unless tangencies are included.
        In that case a point joins spans sharing its endpoint, including
        coincident points.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))

            >>> for timespan_list in timespans.partition():
            ...     for _ in timespan_list: _
            ...     "---"
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            '---'
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))
            '---'
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))
            '---'

        ..  container:: example

            Partitions timespans:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(16)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(12)),
            ...     abjad.Timespan(abjad.duration.offset(-2), abjad.duration.offset(8)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ...     abjad.Timespan(abjad.duration.offset(24), abjad.duration.offset(30)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(16, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(12, 1)))
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(8, 1)))
            Timespan(Offset(Fraction(15, 1)), Offset(Fraction(20, 1)))
            Timespan(Offset(Fraction(24, 1)), Offset(Fraction(30, 1)))

            >>> for timespan_list in timespans.partition():
            ...     for _ in timespan_list: _
            ...     "---"
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(8, 1)))
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(16, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(12, 1)))
            Timespan(Offset(Fraction(15, 1)), Offset(Fraction(20, 1)))
            '---'
            Timespan(Offset(Fraction(24, 1)), Offset(Fraction(30, 1)))
            '---'

        ..  container:: example

            Treats tangent timespans as part of the same group when
            ``include_tangent_timespans`` is true:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for timespan_list in timespans.partition(
            ...     include_tangent_timespans=True,
            ... ):
            ...     for _ in timespan_list: _
            ...     "---"
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))
            '---'

        """
        groups: list[TimespanList] = []
        endpoints: dict[_duration.Offset | _math.Infinity, TimespanList] = {}
        points = []
        latest_stop = None
        for span in sorted(self):
            if not span.is_wellformed():
                points.append(span)
                continue
            start, stop = span.offsets()
            if (
                latest_stop is None
                or latest_stop < start
                or (latest_stop == start and not include_tangent_timespans)
            ):
                groups.append(type(self)())
            groups[-1].append(span)
            if latest_stop is None or latest_stop < stop:
                latest_stop = stop
            if include_tangent_timespans:
                endpoints[start] = endpoints[stop] = groups[-1]

        # A point can touch an interior endpoint of an overlap chain.
        # It must never interrupt that chain or extend its occupied region.
        for point in points:
            offset = point.start_offset
            if offset in endpoints:
                endpoints[offset].append(point)
            else:
                group = type(self)([point])
                groups.append(group)
                if include_tangent_timespans:
                    endpoints[offset] = group
        if points:
            for group in groups:
                group.sort()
            groups.sort(key=lambda group: group[0])
        return tuple(groups)

    def reflect(self, axis: _duration.Offset | None = None) -> TimespanList:
        """
        Reflects each timespan in place without changing its list position.

        Uses the midpoint of the list's bounds by default. An unbounded list
        requires an explicit finite axis. Call ``sort()`` after reflection
        when chronological order is wanted.

        ..  container:: example

            Reflects timespans about timespan list axis:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.reflect()
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(7, 1)), Offset(Fraction(10, 1)))
            Timespan(Offset(Fraction(4, 1)), Offset(Fraction(7, 1)))
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(4, 1)))

        ..  container:: example

            Reflects timespans about arbitrary axis:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, range_=(0, 30), scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.reflect(axis=abjad.duration.offset(15))
            >>> abjad.show(timespans, range_=(0, 30), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(27, 1)), Offset(Fraction(30, 1)))
            Timespan(Offset(Fraction(24, 1)), Offset(Fraction(27, 1)))
            Timespan(Offset(Fraction(20, 1)), Offset(Fraction(24, 1)))

        """
        if not self:
            return self
        if axis is None:
            axis = self.axis()
            if axis is None:
                raise ValueError("Reflecting an unbounded list requires a finite axis.")
        assert isinstance(axis, _duration.Offset), repr(axis)
        self[:] = [timespan.reflect(axis=axis) for timespan in self]
        return self

    def remove_degenerate_timespans(self) -> TimespanList:
        """
        Removes degenerate timespans.

        Operates in place.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(5)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(5), abjad.duration.offset(25)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.remove_degenerate_timespans()
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(10, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(25, 1)))

        """
        timespans = [x for x in self if x.is_wellformed()]
        self[:] = timespans
        return self

    def repeat_to_stop_offset(self, stop_offset: _duration.Offset) -> TimespanList:
        """
        Repeats the entire pattern in place up to absolute ``stop_offset``.

        Translates each cycle by the original bounding duration, preserving
        gaps, overlaps and list order. Truncates all copies crossing the
        target. The last event may end earlier if the target falls in a gap.

        Empty lists and lists already ending at the target remain unchanged.
        Raises ValueError for an earlier target or when extension requires
        repeating a pattern without a finite, positive metrical duration.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, range_=(0, 15), scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.repeat_to_stop_offset(abjad.duration.offset(15))
            >>> abjad.show(timespans, range_=(0, 15), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))
            Timespan(Offset(Fraction(10, 1)), Offset(Fraction(13, 1)))
            Timespan(Offset(Fraction(13, 1)), Offset(Fraction(15, 1)))

        """
        assert isinstance(stop_offset, _duration.Offset), repr(stop_offset)
        bounds = self.timespan()
        if bounds is None or bounds.stop_offset == stop_offset:
            return self
        if stop_offset < bounds.stop_offset:
            raise ValueError("Repetition can not shorten the original pattern.")
        start, stop = bounds.offsets()
        if not isinstance(start, _duration.Offset) or not isinstance(
            stop, _duration.Offset
        ):
            raise ValueError("Repetition requires finite bounds.")
        period = stop - start
        if period <= _duration.Duration(0):
            raise ValueError("Repetition requires a positive metrical duration.")

        additions = []
        translation = period
        while start + translation < stop_offset:
            for timespan in self:
                repeated = timespan.translate(translation)
                if stop_offset <= repeated.start_offset:
                    continue
                if stop_offset < repeated.stop_offset:
                    repeated = dataclasses.replace(repeated, stop_offset=stop_offset)
                additions.append(repeated)
            translation += period
        self.extend(additions)
        return self

    def rotate(self, count) -> TimespanList:
        """
        Rotates timespans in place, to the right for positive ``count``.

        Empty lists and whole cycles leave the list unchanged. Otherwise
        requires chronologically ordered, contiguous timespans spanning a
        finite, positive metrical duration. The outer displacements must
        match because the original end and beginning meet after rotation.
        Raises ValueError if these conditions fail.

        Preserves metrical bounds. The displacement at the cut becomes the
        displacement at both outer boundaries.

        ..  container:: example

            Rotates by one timespan to the left:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(4)),
            ...     abjad.Timespan(abjad.duration.offset(4), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.rotate(-1)
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(1, 1)))
            Timespan(Offset(Fraction(1, 1)), Offset(Fraction(7, 1)))
            Timespan(Offset(Fraction(7, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            Rotates by one timespan to the right:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(4)),
            ...     abjad.Timespan(abjad.duration.offset(4), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.rotate(1)
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(9, 1)))
            Timespan(Offset(Fraction(9, 1)), Offset(Fraction(10, 1)))

        """
        assert isinstance(count, int)
        if not self:
            return self
        elements_to_move = count % len(self)
        if elements_to_move == 0:
            return self
        if not self.is_sorted():
            raise ValueError("Rotation requires chronological order.")
        if not self.all_are_contiguous():
            raise ValueError("Rotation requires contiguous timespans.")
        start = self[0].start_offset
        stop = self[-1].stop_offset
        if not isinstance(start, _duration.Offset) or not isinstance(
            stop, _duration.Offset
        ):
            raise ValueError("Rotation requires finite bounds.")
        if start.fraction == stop.fraction:
            raise ValueError("Rotation requires a positive metrical duration.")
        if start.displacement != stop.displacement:
            raise ValueError("Rotation requires matching outer displacements.")

        left = self[:-elements_to_move]
        right = self[-elements_to_move:]
        split = right[0].start_offset
        to_left = start - split
        to_right = stop - split
        rotated = [timespan.translate(to_left) for timespan in right]
        rotated.extend(timespan.translate(to_right) for timespan in left)
        self[:] = rotated
        return self

    def round_offsets(
        self, multiplier, anchor=_enums.LEFT, must_be_wellformed=True
    ) -> TimespanList:
        """
        Rounds offsets of timespans in list to multiples of ``multiplier``.

        Operates in place.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(2)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> rounded_timespans = timespans.round_offsets(3)
            >>> abjad.show(rounded_timespans, range_=(0, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in rounded_timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(9, 1)))

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(2)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> rounded_timespans = timespans.round_offsets(5)
            >>> abjad.show(rounded_timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in rounded_timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(5, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(10, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(2)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, range_=(-5, 10), scale=0.5) # doctest: +SKIP

            >>> rounded_timespans = timespans.round_offsets(
            ...     5,
            ...     anchor=abjad.RIGHT,
            ... )
            >>> abjad.show(rounded_timespans, range_=(-5, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in rounded_timespans: _
            Timespan(Offset(Fraction(-5, 1)), Offset(Fraction(0, 1)))
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(5, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(2)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> rounded_timespans = timespans.round_offsets(
            ...     5,
            ...     anchor=abjad.RIGHT,
            ...     must_be_wellformed=False,
            ... )

            >>> for _ in rounded_timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(0, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(5, 1)))
            Timespan(Offset(Fraction(5, 1)), Offset(Fraction(10, 1)))

        """
        timespans = []
        for timespan in self:
            timespan = timespan.round_offsets(
                multiplier,
                anchor=anchor,
                must_be_wellformed=must_be_wellformed,
            )
            timespans.append(timespan)
        self[:] = timespans
        return self

    def scale(self, multiplier: fractions.Fraction, anchor=_enums.LEFT) -> TimespanList:
        """
        Scales each timespan by ``multiplier`` about its own anchored endpoint.

        Operates in place.

        ..  container:: example

            Scales each timespan relative to its own start offset:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, range_=(0, 14), scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.scale(abjad.Fraction(2))
            >>> abjad.show(timespans, range_=(0, 14), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(9, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(14, 1)))

        ..  container:: example

            Scales each timespan relative to its own stop offset:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, range_=(-3, 10), scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.scale(abjad.Fraction(2), anchor=abjad.RIGHT)
            >>> abjad.show(timespans, range_=(-3, 10), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-3, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(2, 1)), Offset(Fraction(10, 1)))

        """
        assert isinstance(multiplier, fractions.Fraction), repr(multiplier)
        timespans = []
        for timespan in self:
            timespan = timespan.scale(multiplier, anchor=anchor)
            timespans.append(timespan)
        self[:] = timespans
        return self

    def split_at_offset(
        self, offset: _duration.Offset
    ) -> tuple[TimespanList, TimespanList]:
        """
        Splits timespans at ``offset``.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> offset = abjad.Offset(abjad.Fraction(4))
            >>> left, right = timespans.split_at_offset(offset)

            >>> abjad.show(left, range_=(0, 10), scale=0.5) # doctest: +SKIP
            >>> for _ in left: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(4, 1)))

            >>> abjad.show(right, range_=(0, 10), scale=0.5) # doctest: +SKIP
            >>> for _ in right: _
            Timespan(Offset(Fraction(4, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            Splits at offset:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> offset = abjad.Offset(abjad.Fraction(6))
            >>> left, right = timespans.split_at_offset(offset)

            >>> abjad.show(left, range_=(0, 10), scale=0.5) # doctest: +SKIP
            >>> for _ in left: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))

            >>> abjad.show(right, range_=(0, 10), scale=0.5) # doctest: +SKIP
            >>> for _ in right: _
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))

        ..  container:: example

            Splits at offset:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> offset = abjad.Offset(abjad.Fraction(-1))
            >>> left, right = timespans.split_at_offset(offset)

            >>> left
            TimespanList([])

            >>> abjad.show(right, range_=(0, 10), scale=0.5) # doctest: +SKIP
            >>> for _ in right: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(3, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(10, 1)))

        """
        assert isinstance(offset, _duration.Offset), repr(offset)
        before_list = type(self)()
        during_list = type(self)()
        after_list = type(self)()
        for timespan in self:
            if timespan.stop_offset <= offset:
                before_list.append(timespan)
            elif offset <= timespan.start_offset:
                after_list.append(timespan)
            else:
                during_list.append(timespan)
        for timespan in during_list:
            before_timespan, after_timespan = timespan.split_at_offset(offset)
            before_list.append(before_timespan)
            after_list.append(after_timespan)
        before_list.sort()
        after_list.sort()
        return before_list, after_list

    def split_at_offsets(self, offsets: list[_duration.Offset]) -> list[TimespanList]:
        """
        Splits timespans at ``offsets``.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(4)),
            ...     abjad.Timespan(abjad.duration.offset(4), abjad.duration.offset(10)),
            ...     abjad.Timespan(abjad.duration.offset(15), abjad.duration.offset(20)),
            ... ])
            >>> abjad.show(timespans, range_=(0, 20), scale=0.5) # doctest: +SKIP

            >>> numbers = [-1, 3, 6, 12, 13]
            >>> fractions_ = [abjad.Fraction(_) for _ in numbers]
            >>> offsets = [abjad.Offset(_) for _ in fractions_]
            >>> for timespan_list in timespans.split_at_offsets(offsets):
            ...     abjad.show(timespan_list, range_=(0, 20), scale=0.5) # doctest: +SKIP
            ...     for _ in timespan_list: _
            ...     "---"
            ...

        ..  container:: example

            Splits empty list:

            >>> timespans = abjad.TimespanList([])
            >>> timespans.split_at_offsets(offsets)
            [TimespanList([])]

        """
        assert all(isinstance(_, _duration.Offset) for _ in offsets), repr(offsets)
        timespan_lists = [self]
        if not self:
            return timespan_lists
        offsets = [x for x in offsets if self.start_offset() < x < self.stop_offset()]
        for offset in offsets:
            shards = [x for x in timespan_lists[-1].split_at_offset(offset) if x]
            if shards:
                timespan_lists[-1:] = shards
        return timespan_lists

    def stretch(
        self,
        multiplier: fractions.Fraction,
        anchor: _duration.Offset | None = None,
    ) -> TimespanList:
        """
        Stretches all timespans by ``multiplier`` about a common finite anchor.

        Defaults to the earliest start offset. Supply ``anchor`` explicitly
        when the list has no finite lower bound.

        Operates in place.

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, range_=(0, 20), scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.stretch(abjad.Fraction(2))
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(6, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(12, 1)))
            Timespan(Offset(Fraction(12, 1)), Offset(Fraction(20, 1)))

        ..  container:: example

            Stretches timespans relative to arbitrary anchor:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, range_=(-8, 12), scale=0.5) # doctest: +SKIP

            >>> timespans = timespans.stretch(abjad.Fraction(2), anchor=abjad.duration.offset(8))
            >>> abjad.show(timespans, scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(-8, 1)), Offset(Fraction(-2, 1)))
            Timespan(Offset(Fraction(-2, 1)), Offset(Fraction(4, 1)))
            Timespan(Offset(Fraction(4, 1)), Offset(Fraction(12, 1)))

        """
        assert isinstance(multiplier, fractions.Fraction), repr(multiplier)
        if not self:
            return self
        if anchor is None:
            start = self.start_offset()
            if not isinstance(start, _duration.Offset):
                raise ValueError("Stretching requires a finite anchor.")
            anchor = start
        assert isinstance(anchor, _duration.Offset), repr(anchor)
        self[:] = [timespan.stretch(multiplier, anchor) for timespan in self]
        return self

    def translate(
        self, translation: _duration.Duration = _duration.Duration(0)
    ) -> TimespanList:
        """
        Translates timespans by ``translation``.

        Operates in place.

        ..  container:: example

            Translates timespan by offset ``50``:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, range_=(0, 60), scale=0.5) # doctest: +SKIP

            >>> duration = abjad.Duration(50)
            >>> timespans = timespans.translate(duration)
            >>> abjad.show(timespans, range_=(0, 60), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(50, 1)), Offset(Fraction(53, 1)))
            Timespan(Offset(Fraction(53, 1)), Offset(Fraction(56, 1)))
            Timespan(Offset(Fraction(56, 1)), Offset(Fraction(60, 1)))

        """
        return self.translate_offsets(translation, translation)

    def translate_offsets(
        self,
        start_offset_translation: _duration.Duration = _duration.Duration(0),
        stop_offset_translation: _duration.Duration = _duration.Duration(0),
    ) -> TimespanList:
        """
        Translates timespans by ``start_offset_translation`` and
        ``stop_offset_translation``.

        Operates in place.

        ..  container:: example

            Translates timespan start- and stop-offsets equally:

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, range_=(0, 60), scale=0.5) # doctest: +SKIP

            >>> duration = abjad.Duration(50)
            >>> timespans = timespans.translate_offsets(duration, duration)
            >>> abjad.show(timespans, range_=(0, 60), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(50, 1)), Offset(Fraction(53, 1)))
            Timespan(Offset(Fraction(53, 1)), Offset(Fraction(56, 1)))
            Timespan(Offset(Fraction(56, 1)), Offset(Fraction(60, 1)))

        Translates timespan stop-offsets only:

        ..  container:: example

            >>> timespans = abjad.TimespanList([
            ...     abjad.Timespan(abjad.duration.offset(0), abjad.duration.offset(3)),
            ...     abjad.Timespan(abjad.duration.offset(3), abjad.duration.offset(6)),
            ...     abjad.Timespan(abjad.duration.offset(6), abjad.duration.offset(10)),
            ... ])
            >>> abjad.show(timespans, range_=(0, 30), scale=0.5) # doctest: +SKIP

            >>> duration = abjad.Duration(20)
            >>> timespans = timespans.translate_offsets(stop_offset_translation=duration)
            >>> abjad.show(timespans, range_=(0, 30), scale=0.5) # doctest: +SKIP

            >>> for _ in timespans: _
            Timespan(Offset(Fraction(0, 1)), Offset(Fraction(23, 1)))
            Timespan(Offset(Fraction(3, 1)), Offset(Fraction(26, 1)))
            Timespan(Offset(Fraction(6, 1)), Offset(Fraction(30, 1)))

        """
        timespans = []
        for timespan in self:
            timespan = timespan.translate_offsets(
                start_offset_translation, stop_offset_translation
            )
            timespans.append(timespan)
        self[:] = timespans
        return self


def _annotations_agree(a: typing.Any, b: typing.Any) -> bool:
    if a is b:
        return True
    if a is None or b is None:
        return False
    try:
        return (a == b) is True and (b == a) is True
    except Exception:
        # User annotations need not support comparison.
        return False


def _duration_between(
    start: _duration.Offset | _math.NegativeInfinity,
    stop: _duration.Offset | _math.Infinity,
) -> _duration.Duration | _math.Infinity:
    if isinstance(start, _math.NegativeInfinity) or isinstance(stop, _math.Infinity):
        return infinity
    return stop - start


def _intersection_offsets(
    spans: collections.abc.Sequence[Timespan],
) -> (
    tuple[_duration.Offset | _math.NegativeInfinity, _duration.Offset | _math.Infinity]
    | None
):
    """Returns the occupied intersection of a nonempty sequence."""
    start = max(span.start_offset for span in spans)
    stop = min(span.stop_offset for span in spans)
    if start < stop:
        return start, stop
    return None


def _make_region(
    start: _duration.Offset | _math.NegativeInfinity,
    stop: _duration.Offset | _math.Infinity,
    sources: collections.abc.Sequence[Timespan],
) -> Timespan:
    first = sources[0]
    if all(span is first for span in sources):
        return dataclasses.replace(first, start_offset=start, stop_offset=stop)
    annotation = first.annotation
    if not all(_annotations_agree(annotation, span.annotation) for span in sources):
        annotation = None
    return Timespan(start, stop, annotation=annotation)


def _format_postscript_argument(argument):
    if isinstance(argument, str):
        if argument.startswith("/"):
            return argument
        return f"({argument})"
    elif isinstance(argument, collections.abc.Sequence):
        if not argument:
            return "[ ]"
        string = " ".join(_format_postscript_argument(_) for _ in argument)
        return f"[ {string} ]"
    elif isinstance(argument, bool):
        return str(argument).lower()
    elif isinstance(argument, int | float):
        argument = _math.integer_equivalent_number_to_integer(argument)
        return str(argument)
    return str(argument)


_fpa = _format_postscript_argument


def _make_timespan_list_markup(
    timespans,
    postscript_x_offset,
    postscript_scale,
    draw_offsets=True,
    sortkey=None,
):
    exploded_timespan_lists = []
    if not sortkey:
        exploded_timespan_lists.extend(timespans.explode())
    else:
        sorted_timespan_lists = {}
        for timespan in timespans:
            value = getattr(timespan, sortkey)
            if value not in sorted_timespan_lists:
                sorted_timespan_lists[value] = TimespanList()
            sorted_timespan_lists[value].append(timespan)
        for key, timespans in sorted(sorted_timespan_lists.items()):
            exploded_timespan_lists.extend(timespans.explode())
    postscript_strings = ["0.2 setlinewidth"]
    offset_mapping = {}
    height = ((len(exploded_timespan_lists) - 1) * 3) + 1
    for level, timespans in enumerate(exploded_timespan_lists, 0):
        postscript_y_offset = height - (level * 3) - 0.5
        for timespan in timespans:
            offset_mapping[timespan.start_offset] = level
            offset_mapping[timespan.stop_offset] = level
            strings = timespan._as_postscript(
                postscript_x_offset, postscript_y_offset, postscript_scale
            )
            postscript_strings.extend(strings)
    if not draw_offsets:
        strings = [
            r"\postscript",
            '#"',
            *postscript_strings,
            '"',
        ]
        string = "\n".join(strings)
        markup = _indicators.Markup(string)
        return markup
    postscript_strings.extend(
        [
            "0.1 setlinewidth",
            "[ 0.1 0.2 ] 0 setdash",
        ]
    )
    for offset in sorted(offset_mapping):
        level = offset_mapping[offset]
        x_offset = float(offset.fraction) * postscript_scale
        x_offset -= postscript_x_offset
        postscript_strings.extend(
            [
                f"{_fpa(x_offset)} {_fpa(height + 1.5)} moveto",
                f"{_fpa(x_offset)} {_fpa(height - (level * 3))} lineto",
                "stroke",
            ]
        )
    postscript_strings.extend(
        [
            "0 0 moveto",
            "0.99 setgray",
            "0 0.01 rlineto",
            "stroke",
        ]
    )
    string = "\n".join(postscript_strings)
    postscript = string
    x_extent = float(timespans.stop_offset().fraction)
    x_extent *= postscript_scale
    x_extent += postscript_x_offset
    y_extent = height + 1.5
    lines_string = rf"\pad-to-box #'(0 . {x_extent}) #'(0 . {y_extent})"
    lines_string += f'\n\\postscript #"\n{postscript}"'
    fraction_strings = []
    for offset in sorted(offset_mapping):
        assert isinstance(offset, _duration.Offset), repr(offset)
        numerator, denominator = offset.fraction.numerator, offset.fraction.denominator
        x_translation = float(offset.fraction) * postscript_scale
        x_translation -= postscript_x_offset
        string = rf"\translate #'({x_translation} . 1)"
        fraction_strings.append(string)
        string = r"\sans \fontsize #-3 \center-align"
        string += rf" \fraction {numerator} {denominator}"
        fraction_strings.append(string)
    fraction_string = "\n".join(fraction_strings)
    fraction_string = f"\\overlay {{\n{fraction_string}\n}}"
    string = f"\\column {{\n{fraction_string}\n{lines_string}\n}}"
    return string
