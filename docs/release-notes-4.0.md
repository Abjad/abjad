# Abjad 4.0

1 January 2027

## A note from Trevor Bača

Happy New Year and welcome to 2027!

At the end of the 1990s, Víctor Adán and I designed the code that would
eventually become Abjad 1.1, released years later, in April 2009. Following
that first release, Joséphine Wolf Oberholtzer became my principal
collaborator in the development of Abjad. Together with incredible
collaborators around the world, we brought the number of entirely
human-crafted releases of the system to 55. The last of these was Abjad 3.31,
released in October 2025. Today, we welcome the new year with Abjad 4.0. This
is the 56th public release of Abjad and it is the first made in collaboration
with AI.

The public-facing enhancements in Abjad 4.0 are relatively modest. The most
important of these concern the completion of the remaining corner cases needed
to integrate grace notes and infinity-valued offsets into Abjad's model of
musical timespans. (See the migration guide included in the release notes for
the small number of breaking changes this induced.) But the scope of the
behind-the-scenes improvements to Abjad's docs, tests, packaging, dependency
management, continuous integration and on and on is breathtaking. I worked on
all of these with GPT-6.3 Astra. As I was working, the breadth of the changes
necessary to bring Abjad's packaging infrastructure up to true Internet-level
best practices became apparent. I suspect I could have spent the next five
years continuing to improve Abjad's deployment-time architecture by myself
without ever reaching the point that the first 96 hours of collaboration with
Codex brought me to. The user experience of these changes, hopefully, will
just be that Abjad 4.0 is the most stable version of Abjad ever produced.

The point of Abjad has always been to bring composers closer to the important
structures in our music without having to worry quite as much about the
lowest-level details of music notation. That goal has been a long time coming.
But it is closer now than it has ever been.

So here's a small contribution to what may yet be an *annus mirabilis* in all
our work as artists, thinkers and technologists.

Welcome to Abjad 4.0,

Trevor Bača

## Installing 4.0

Use Python 3.14 or later. Install LilyPond 2.26.0 or later separately
to engrave scores. We test with Python 3.14 and 3.15 and LilyPond 2.26.0.

```sh
python -m pip install "abjad==4.0"
```

[rmakers](https://abjad.github.io/rmakers/) and
[Nauert](https://abjad.github.io/nauert/) are optional. If you use either
extension, upgrade it to 4.0 along with Abjad. All three projects provide
wheels and source distributions. Release tags now read `4.0` instead of
`v4.0`.

## Before rebuilding a score written with 3.31

Keep a copy of the old engraving. **Changes to timespan operations can
change the music without raising an exception.** Compare the new score
with the old one, especially if you assign instruments, voices or commands
by list position or by counting fragments.

### Timespans

- **Count the layers.** `TimespanList.compute_logical_xor()` now selects
  odd coverage. Three simultaneous layers qualify. For exactly one active
  layer, use `compute_exclusive_regions()`. If one layer spans the entire
  passage and the others are commands, this finds the unassigned time.
- **Check the order.** `reflect()` preserves list positions. Call
  `reverse()` afterwards for the former order or `sort()` for chronological
  order. Reflection and stretching carry each offset’s grace displacement
  with it. Overlapping grace gestures can occupy separate voices in
  `explode()` even when their metrical duration is zero.
- **Check boundaries and annotations.** Logical OR merges connected
  regions. Even binary XOR can join touching gestures. Two intersecting
  timespans retain an annotation only when both agree. To clip a gesture
  while retaining its annotation, use `abjad.TimespanList([gesture]) & window`.
  Single-source fragments preserve compatible subclasses.
- **Distinguish an empty list from all time.** An empty list has duration
  zero. Its `start_offset()`, `stop_offset()` and `timespan()` return `None`.
  Use `abjad.Timespan()` for all time. Supply a finite axis when reflecting
  an unbounded inventory.
- **Check counters and dictionary keys.** A point occupies no time but
  contributes two finite boundary events. `OffsetCounter` ignores infinite
  boundaries and tests false when empty. Grace displacement distinguishes
  offset keys. Timespan equality requires matching concrete types and
  endpoints. Annotations affect neither equality nor hashing.

The [timespan migration guide](https://abjad.github.io/appendices/timespans-4.html)
gives worked examples for both 3.31 and 4.0.

### Formatting and writing files

Update keyword arguments at the following call sites. Obsolete keywords
raise `TypeError`.

| Function | 3.31 | 4.0 |
| --- | --- | --- |
| `abjad.lilypond()` | `site_comments` | `keep_site_comments` |
| `abjad.lilypond()` | `tags` | `keep_tags` |
| `abjad.persist.as_ly()`, `as_pdf()`, `as_png()` | `tags` | `keep_tags` |
| `abjad.persist.as_midi()`, `as_pdf()`, `as_png()` | `flags` | `lilypond_flags` |

Keep using `flags` with `abjad.show()` and `abjad.io.run_lilypond()`.
Pass illustration options only when Abjad still needs to construct the
illustration. An existing `LilyPondFile` is already formatted for that purpose.

Supply a filename with a lowercase extension. Abjad creates missing parent
directories. If your code unpacks a returned filename, update it as follows.
All timings are in seconds.

| Function | Destination | 4.0 return value |
| --- | --- | --- |
| `as_ly()` | `.ly` or `.ily` | `format_time` |
| `as_pdf()` | `.pdf` | `format_time, render_time, exit_code` |
| `as_midi()` | `.mid` or `.midi` | `format_time, render_time, exit_code` |
| `as_png()` | `.png` | `paths, format_time, render_time, exit_code` |

For example, keep the destination in your own code and check both the
compiler result and the output when writing a new PDF.

```python
from pathlib import Path

import abjad

staff = abjad.Staff("c'4 d'4 e'4 f'4")
path = Path("music/example.pdf")
format_time, render_time, exit_code = abjad.persist.as_pdf(staff, path)
if exit_code or not path.is_file():
    raise RuntimeError(f"Could not render {path}")
```

For MIDI, include a MIDI block. LilyPond chooses the actual file extension.
For PNG, `paths` is a tuple of strings. Numbered pages appear in numerical
order and the preview comes last. A nonzero exit code leaves existing
images untouched and returns an empty tuple of paths.

### LilyPond and generated source

Abjad uses the configured `lilypond_path` for version checks and rendering.
It passes arguments directly to LilyPond, including paths containing spaces.
If you supplied shell redirection or pipelines in compiler flags, move that
work into your calling code.

For time signatures such as 5/12, Abjad no longer emits a command telling
LilyPond to expect a warning. Update tests that compare generated source
literally. Nearby commands may also appear in a different order.

### Imports and performance

Abjad’s export list now names only available objects. Use
`abjad.wrapper.Wrapper` for the wrapper class and `abjad.__version__` for
the version string. Indicator lookup, instrument range checks and
transposition now avoid repeated work during score construction.

## Acknowledgments

Thank you to Wu Shuwen ([@dajiaohuang](https://github.com/dajiaohuang))
for the original [persistence API changes](https://github.com/Abjad/abjad/pull/1832),
and to Joséphine Wolf Oberholtzer for her work on Abjad and for maintaining
Uqbar, which we use to build the documentation.
