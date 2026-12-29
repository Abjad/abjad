"""
Write LilyPond source and render it to disk.
"""

import os
import pathlib
import re
import shutil
import tempfile

from . import contextmanagers as _contextmanagers
from . import illustrators as _illustrators
from . import io as _io
from . import lilypondfile as _lilypondfile
from . import tag as _tag


def _validate_keywords(
    function_name: str,
    argument: object,
    keywords: dict[str, object],
    illustrate_function: object = None,
) -> None:
    replacements = {}
    if function_name != "as_midi":
        replacements["tags"] = "keep_tags"
    if function_name != "as_ly":
        replacements["flags"] = "lilypond_flags"
    for old, new in replacements.items():
        if old in keywords:
            raise TypeError(
                f"{function_name}() no longer accepts {old!r}. Use {new!r}."
            )
    if isinstance(argument, _lilypondfile.LilyPondFile):
        unused = set(keywords)
        if function_name == "as_midi":
            # as_midi forwards keep_tags to as_ly when writing the score.
            unused.discard("keep_tags")
        if illustrate_function is not None:
            unused.add("illustrate_function")
        if unused:
            names = ", ".join(sorted(unused))
            raise TypeError(
                f"{function_name}() can not use illustration options with "
                f"a LilyPondFile: {names}"
            )


def _validate_path(
    name: str, value: str | os.PathLike[str] | None, *suffixes: str
) -> pathlib.Path:
    expected = " or ".join(suffixes)
    if value is None:
        raise ValueError(f"{name} requires a filename ending in {expected}.")
    text = os.fspath(value)
    if not isinstance(text, str):
        raise TypeError(f"{name} must be a text path.")
    # Check the final component before Path strips a trailing slash or "/.".
    filename = os.path.basename(text)
    if "\x00" in text or pathlib.Path(filename).suffix not in suffixes:
        raise ValueError(f"{name} must end in {expected}: {text!r}")
    return pathlib.Path(os.path.expanduser(text))


def as_ly(
    argument,
    ly_file_path,
    *,
    illustrate_function=None,
    keep_tags=False,
    **illustrate_keywords,
) -> float:
    """
    Writes LilyPond source to a ``.ly`` or ``.ily`` file.

    Supply a string or text path-like object with a lowercase extension. Each
    function expands a leading tilde and creates missing parent directories.
    An invalid path type raises ``TypeError``. A missing filename or invalid
    extension raises ``ValueError``. Filesystem errors propagate to the caller.

    Returns the formatting time in seconds. Set ``keep_tags=True`` to retain
    Abjad tags. Illustration options apply only when the argument needs
    illustration. Passing them with an existing LilyPond file raises
    ``TypeError``.

    ..  container:: example

        >>> import pathlib
        >>> import tempfile
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     path = pathlib.Path(directory) / "parts" / "music.ily"
        ...     seconds = abjad.persist.as_ly(abjad.Staff("r4"), path)
        ...     written = path.is_file()
        ...
        >>> seconds >= 0 and written
        True
    """
    _validate_keywords("as_ly", argument, illustrate_keywords, illustrate_function)
    path = _validate_path("ly_file_path", ly_file_path, ".ly", ".ily")
    if isinstance(argument, _lilypondfile.LilyPondFile):
        lilypond_file = argument
    elif illustrate_function is not None:
        lilypond_file = illustrate_function(**illustrate_keywords)
    else:
        lilypond_file = _illustrators.illustrate(argument, **illustrate_keywords)
    timer = _contextmanagers.Timer()
    with timer:
        string = lilypond_file._get_lilypond_format()
    if not keep_tags:
        string = _tag.remove_tags(string)
    abjad_formatting_time = timer.elapsed_time()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as file_pointer:
        print(string, file=file_pointer)
    return abjad_formatting_time


def as_midi(
    argument,
    midi_file_path,
    *,
    lilypond_flags: str = "",
    **illustrate_keywords,
) -> tuple[float, float, int]:
    """
    Runs LilyPond on a score with a ``.midi`` or ``.mid`` destination.

    Returns formatting time and rendering time in seconds, followed by
    LilyPond's integer exit code. Include a MIDI block in the score.
    The requested path supplies the stem. LilyPond determines the actual
    output suffix.

    See :func:`abjad.persist.as_ly` for path requirements and exceptions.
    The intermediate ``.ly`` file remains beside the requested output.
    Pass renderer options with ``lilypond_flags``. Zero means LilyPond
    reported success. Check the output separately when a file is required.

    ..  container:: example

        >>> import pathlib
        >>> import tempfile
        >>> score = abjad.Score([abjad.Staff("r1")])
        >>> block = abjad.Block("score", items=[score, abjad.Block("midi")])
        >>> file = abjad.LilyPondFile([block])
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     path = pathlib.Path(directory) / "score.midi"
        ...     formatting, rendering, code = abjad.persist.as_midi(file, path)
        ...     written = path.is_file() or path.with_suffix(".mid").is_file()
        ...
        >>> code == 0 and written
        True
    """
    _validate_keywords("as_midi", argument, illustrate_keywords)
    path = _validate_path("midi_file_path", midi_file_path, ".midi", ".mid")
    if isinstance(argument, _lilypondfile.LilyPondFile) and "score" in argument:
        lilypond_file = argument
    else:
        lilypond_file = _illustrators.illustrate(argument, **illustrate_keywords)
    assert "score" in lilypond_file, repr(lilypond_file)
    ly_file_path = str(path.with_suffix(".ly"))
    abjad_formatting_time = as_ly(argument, ly_file_path, **illustrate_keywords)
    timer = _contextmanagers.Timer()
    with timer:
        exit_code = _io.run_lilypond(ly_file_path, flags=lilypond_flags)
    lilypond_rendering_time = timer.elapsed_time()
    return abjad_formatting_time, lilypond_rendering_time, exit_code


def as_pdf(
    argument,
    pdf_file_path,
    *,
    lilypond_flags: str = "",
    illustrate_function=None,
    keep_tags=False,
    **illustrate_keywords,
) -> tuple[float, float, int]:
    """
    Renders a PDF with an explicit ``.pdf`` destination.

    Returns formatting time and rendering time in seconds, followed by
    LilyPond's integer exit code. Set ``keep_tags=True`` to retain Abjad
    tags in the intermediate source.

    See :func:`abjad.persist.as_ly` for path requirements and exceptions.
    The intermediate ``.ly`` file remains beside the requested output.
    Pass renderer options with ``lilypond_flags``. Zero means LilyPond
    reported success. Check the output separately when a file is required.

    ..  container:: example

        >>> import pathlib
        >>> import tempfile
        >>> staff = abjad.Staff("r1")
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     path = pathlib.Path(directory) / "score.pdf"
        ...     formatting, rendering, code = abjad.persist.as_pdf(staff, path)
        ...     written = path.is_file()
        ...
        >>> code == 0 and written
        True
        >>> formatting >= 0 and rendering >= 0
        True
    """
    _validate_keywords("as_pdf", argument, illustrate_keywords, illustrate_function)
    path = _validate_path("pdf_file_path", pdf_file_path, ".pdf")
    ly_file_path = str(path.with_suffix(".ly"))
    abjad_formatting_time = as_ly(
        argument,
        ly_file_path,
        illustrate_function=illustrate_function,
        keep_tags=keep_tags,
        **illustrate_keywords,
    )
    timer = _contextmanagers.Timer()
    with timer:
        exit_code = _io.run_lilypond(ly_file_path, flags=lilypond_flags)
    lilypond_rendering_time = timer.elapsed_time()
    return abjad_formatting_time, lilypond_rendering_time, exit_code


def as_png(
    argument,
    png_file_path,
    *,
    lilypond_flags: str = "--png",
    illustrate_function=None,
    preview: bool = False,
    resolution=False,
    keep_tags: bool = False,
    **illustrate_keywords,
) -> tuple[tuple[str, ...], float, float, int]:
    """
    Renders one or more images with an explicit ``.png`` destination.

    Returns a tuple of path strings, formatting time and rendering time
    in seconds, and LilyPond's integer exit code. The principal image
    comes first when present, then numbered pages in numerical order,
    other images in filename order and the preview last. A nonzero exit
    code leaves destination images unchanged and returns empty paths.

    See :func:`abjad.persist.as_ly` for path requirements and exceptions.
    The intermediate ``.ly`` file remains beside the requested output.
    Pass renderer options with ``lilypond_flags``. Zero means LilyPond
    reported success. Check the output separately when a file is required.

    ..  container:: example

        >>> import pathlib
        >>> import tempfile
        >>> staff = abjad.Staff("r1")
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     path = pathlib.Path(directory) / "score.png"
        ...     result = abjad.persist.as_png(staff, path)
        ...     paths, formatting, rendering, code = result
        ...     written = [pathlib.Path(name).is_file() for name in paths]
        ...
        >>> code == 0 and paths == (str(path),) and written == [True]
        True
    """
    _validate_keywords("as_png", argument, illustrate_keywords, illustrate_function)
    path = _validate_path("png_file_path", png_file_path, ".png")
    assert isinstance(lilypond_flags, str), repr(lilypond_flags)
    ly_file_path = str(path.with_suffix(".ly"))
    abjad_formatting_time = as_ly(
        argument,
        ly_file_path,
        illustrate_function=illustrate_function,
        keep_tags=keep_tags,
        **illustrate_keywords,
    )
    if preview:
        lilypond_flags += " -dpreview"
    if resolution and isinstance(resolution, int):
        lilypond_flags += f" -dresolution={resolution}"

    def sort_key(name: str) -> tuple[int, int, str]:
        if name == path.name:
            return (0, 0, name)
        if name == f"{path.stem}.preview.png":
            return (3, 0, name)
        match = re.search(r"-page([0-9]+)\.png\Z", name)
        if match:
            return (1, int(match[1]), name)
        return (2, 0, name)

    png_file_paths = []
    with tempfile.TemporaryDirectory() as directory:
        temporary_ly_file_path = os.path.join(directory, path.with_suffix(".ly").name)
        shutil.copy(ly_file_path, temporary_ly_file_path)
        timer = _contextmanagers.Timer()
        with timer:
            exit_code = _io.run_lilypond(temporary_ly_file_path, flags=lilypond_flags)
        lilypond_rendering_time = timer.elapsed_time()
        if exit_code == 0:
            names = (name for name in os.listdir(directory) if name.endswith(".png"))
            for name in sorted(names, key=sort_key):
                target = str(path.parent / name)
                shutil.move(os.path.join(directory, name), target)
                png_file_paths.append(target)
    return (
        tuple(png_file_paths),
        abjad_formatting_time,
        lilypond_rendering_time,
        exit_code,
    )
