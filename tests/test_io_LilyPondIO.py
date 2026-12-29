"""Exercise LilyPondIO with real files and a simulated renderer."""

import pathlib
import subprocess
from unittest.mock import Mock

import pytest

import abjad


@pytest.fixture
def scratch(tmp_path, monkeypatch):
    directory = tmp_path / "temporary files"
    directory.mkdir()
    monkeypatch.setattr(abjad.io.tempfile, "tempdir", str(directory))
    monkeypatch.setattr(abjad.io.LilyPondIO, "lilypond_path", lambda self: "lilypond")
    return directory


@pytest.fixture
def renderer(scratch, monkeypatch):
    def render(command, **kwargs):
        (directory,) = scratch.iterdir()
        (source,) = directory.glob("*.ly")
        assert source.read_text() == "sample"
        source.with_suffix(".pdf").write_bytes(b"pdf")
        source.with_suffix(".midi").write_bytes(b"midi")
        source.with_suffix(".svg").write_bytes(b"svg")
        (directory / "unrelated.txt").write_text("unrelated")
        return subprocess.CompletedProcess(command, 0, stdout=b"rendered")

    mock = Mock(side_effect=render)
    monkeypatch.setattr(subprocess, "run", mock)
    return mock


def _job(output, cls=abjad.io.LilyPondIO, **kwargs):
    return cls(
        None,
        string="sample",
        output_directory=output,
        render_prefix="example",
        should_open=False,
        **kwargs,
    )


@pytest.mark.parametrize(
    "flags, expected",
    [
        (None, []),
        ('-dcrop --include="My Styles"', ["-dcrop", "--include=My Styles"]),
        (["-dcrop", "-dbackend=svg"], ["-dcrop", "-dbackend=svg"]),
        (("-I", "Bača's Styles"), ["-I", "Bača's Styles"]),
    ],
)
def test_render_arguments(flags, expected):
    job = abjad.io.LilyPondIO(None, flags=flags)
    path = pathlib.Path("Mráz/Composer's proofs/section 01.ly")
    command = job.render_command(path, "My Tools/lilypond")
    assert list(command) == [
        "My Tools/lilypond",
        *expected,
        "-dno-point-and-click",
        "-o",
        str(path.with_suffix("")),
        str(path),
    ]


def test_direct_execution(tmp_path, renderer):
    _job(tmp_path)()
    renderer.assert_called_once()
    assert not renderer.call_args.kwargs.get("shell", False)
    assert not isinstance(renderer.call_args.args[0], str)
    assert renderer.call_args.kwargs["stdout"] == subprocess.PIPE
    assert renderer.call_args.kwargs["stderr"] == subprocess.STDOUT


@pytest.mark.parametrize(
    "cls", [abjad.io.LilyPondIO, abjad.io.Illustrator, abjad.io.Player]
)
def test_timings(cls, tmp_path, renderer):
    _, formatting, rendering, _, _ = _job(tmp_path, cls)()
    assert isinstance(formatting, float) and formatting >= 0
    assert isinstance(rendering, float) and rendering >= 0


def test_show_timings(tmp_path, renderer):
    times = abjad.show(
        None,
        string="sample",
        return_timing=True,
        should_open=False,
        output_directory=tmp_path,
        render_prefix="example",
    )
    assert len(times) == 2
    assert all(isinstance(value, float) and value >= 0 for value in times)


@pytest.mark.parametrize(
    "cls, suffixes",
    [
        (abjad.io.LilyPondIO, {".pdf", ".midi", ".svg"}),
        (abjad.io.Illustrator, {".pdf"}),
        (abjad.io.Player, {".midi"}),
    ],
)
def test_assets(cls, suffixes, tmp_path, renderer):
    paths, _, _, success, log = _job(tmp_path, cls)()
    assert success is True
    assert log == "rendered"
    assert set(paths) == {tmp_path / f"example{suffix}" for suffix in suffixes}
    for suffix in ["pdf", "midi", "svg"]:
        assert (tmp_path / f"example.{suffix}").read_bytes() == suffix.encode()
    assert (tmp_path / "example.ly").read_text() == "sample"
    assert (tmp_path / "example.log").read_text() == log
    assert not (tmp_path / "unrelated.txt").exists()


def test_sphinx_render(tmp_path, renderer):
    job = _job(tmp_path, flags=["-dcrop", "-dbackend=svg"], should_persist_log=False)
    paths, _, _, success, log = job()
    assert success is True and log == "rendered"
    assert tmp_path / "example.svg" in paths
    assert not (tmp_path / "example.log").exists()


@pytest.mark.parametrize("code", [0, 7])
def test_diagnostics(code, tmp_path, renderer):
    renderer.side_effect = None
    renderer.return_value = subprocess.CompletedProcess(
        [], code, stdout="Mráz".encode()
    )
    _, _, _, success, log = _job(tmp_path)()
    assert success is (code == 0)
    assert log == "Mráz"
    assert (tmp_path / "example.log").read_text() == log


def test_malformed_diagnostic(tmp_path, renderer):
    renderer.side_effect = None
    renderer.return_value = subprocess.CompletedProcess([], 1, stdout=b"one\xfftwo")
    _, _, _, success, log = _job(tmp_path)()
    assert success is False
    assert log == "one\ufffdtwo"


@pytest.mark.parametrize("code", [0, 7])
def test_cleanup_after_completion(code, scratch, tmp_path, renderer):
    renderer.side_effect = None
    renderer.return_value = subprocess.CompletedProcess([], code, stdout=b"log")
    _job(tmp_path)()
    assert not list(scratch.iterdir())


@pytest.mark.parametrize(
    "stage",
    [
        "persist_string",
        "copy_stylesheets",
        "run_command",
        "persist_log",
        "migrate_assets",
    ],
)
def test_cleanup_after_exception(stage, scratch, tmp_path, renderer, monkeypatch):
    job = _job(tmp_path, should_copy_stylesheets=stage == "copy_stylesheets")
    error = OSError(stage)
    monkeypatch.setattr(job, stage, Mock(side_effect=error))
    with pytest.raises(OSError) as exc:
        job()
    assert exc.value is error
    assert not list(scratch.iterdir())


@pytest.mark.parametrize("flags", ['--include="My Styles"', ["--include=My Styles"]])
def test_show_preserves_flags(tmp_path, renderer, flags):
    abjad.show(
        None,
        flags=flags,
        string="sample",
        output_directory=tmp_path,
        render_prefix="example",
        should_open=False,
    )
    command = renderer.call_args.args[0]
    assert not isinstance(command, str)
    assert command[1] == "--include=My Styles"


def test_cleanup_after_opener_exception(scratch, tmp_path, renderer, monkeypatch):
    job = _job(tmp_path, abjad.io.Illustrator)
    job.should_open = True
    monkeypatch.setattr(job, "open_output_path", Mock(side_effect=OSError("open")))
    with pytest.raises(OSError, match="open"):
        job()
    assert (tmp_path / "example.pdf").read_bytes() == b"pdf"
    assert not list(scratch.iterdir())


@pytest.mark.parametrize(
    "prefix",
    [
        "section",
        "section.01",
        "section.01.revised",
        "part.ly",
        ".hidden",
        "Mráz & O'Brien",
    ],
)
def test_literal_render_prefix(prefix, scratch, tmp_path, renderer):
    job = _job(tmp_path)
    job.render_prefix = prefix
    paths, _, _, success, _ = job()
    assert success
    assert {p.name for p in paths} == {
        prefix + ext for ext in (".pdf", ".midi", ".svg")
    }
    assert (tmp_path / (prefix + ".ly")).read_text() == "sample"
    assert (tmp_path / (prefix + ".log")).read_text() == "rendered"
    command = renderer.call_args.args[0]
    assert pathlib.Path(command[-1]).name == prefix + ".ly"
    assert pathlib.Path(command[command.index("-o") + 1]).name == prefix
    assert not list(scratch.iterdir())


def test_automatic_render_prefix(tmp_path, renderer):
    job = _job(tmp_path, abjad.io.Illustrator)
    job.render_prefix = None
    paths, _, _, success, _ = job()
    assert success
    (pdf,) = paths
    assert pdf.stem and pdf.suffix == ".pdf"
    assert pdf.with_suffix(".ly").read_text() == "sample"
    assert pdf.with_suffix(".log").read_text() == "rendered"


@pytest.mark.parametrize(
    "prefix",
    [
        "",
        ".",
        "..",
        "part.",
        "dir/part",
        "C:part",
        "dir/",
        "../part",
        r"dir\part",
        "a\x00b",
    ],
)
def test_invalid_render_prefix_before_write(prefix, scratch, tmp_path, monkeypatch):
    _check_invalid_prefix(prefix, ValueError, scratch, tmp_path, monkeypatch)


def test_absolute_render_prefix_before_write(scratch, tmp_path, monkeypatch):
    _check_invalid_prefix(
        str(tmp_path / "part"), ValueError, scratch, tmp_path, monkeypatch
    )


@pytest.mark.parametrize("prefix", [42, b"part", pathlib.Path("part")])
def test_render_prefix_requires_text(prefix, scratch, tmp_path, monkeypatch):
    _check_invalid_prefix(prefix, TypeError, scratch, tmp_path, monkeypatch)


def _check_invalid_prefix(prefix, error, scratch, tmp_path, monkeypatch):
    write = Mock()
    render = Mock(return_value=("", True))
    monkeypatch.setattr(abjad.io.LilyPondIO, "persist_string", write)
    monkeypatch.setattr(abjad.io.LilyPondIO, "run_command", render)
    with pytest.raises(error, match="render_prefix"):
        abjad.io.LilyPondIO(
            None,
            string="sample",
            output_directory=tmp_path,
            render_prefix=prefix,
            should_open=False,
            should_persist_log=False,
        )()
    write.assert_not_called()
    render.assert_not_called()
    assert not list(scratch.iterdir())


def test_render_prefix_does_not_export_stylesheets(tmp_path, renderer, monkeypatch):
    styles = tmp_path / "styles"
    styles.mkdir()
    (styles / "example.ly").write_text("stylesheet")
    (styles / "example.ily").write_text("stylesheet")
    (styles / "example-extra.ily").write_text("stylesheet")
    job = _job(tmp_path, should_copy_stylesheets=True)
    monkeypatch.setattr(job, "stylesheets_directories", lambda: [styles])
    assert job()[3]
    assert not list(tmp_path.glob("*.ily"))
    assert (tmp_path / "example.pdf").read_bytes() == b"pdf"
