"""Exercise the renderer boundary without launching LilyPond."""

import datetime
import os
import pathlib
import shlex
import subprocess
from unittest.mock import MagicMock

import pytest

import abjad


@pytest.fixture
def renderer(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    cls = abjad.configuration.Configuration
    config = cls.__new__(cls)
    config._settings = {"lilypond_path": "lilypond"}
    monkeypatch.setattr(
        cls, "lilypond_log_file_path", lambda self: tmp_path / "default.log"
    )
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr(abjad.io, "configuration", config)
    popen = MagicMock()
    child = popen.return_value
    child.__enter__.return_value = child

    def reap(*args):
        child.wait()

    child.__exit__.side_effect = reap
    child.wait.return_value = 0
    child.returncode = 0
    child.poll.return_value = 0
    child.communicate.return_value = (b"renderer output", None)
    monkeypatch.setattr(subprocess, "Popen", popen)
    return popen


@pytest.mark.parametrize(
    "executable, source, flags, expected",
    [
        ("lilypond", "score.ly", "", []),
        ("lilypond", "Las milagros vuelven/section 01.ly", "", []),
        ("lilypond", "composer's score.ly", "", []),
        ("lilypond", "Mráz/étude.01.ly", "", []),
        ("My Tools/lilypond", "score.ly", "", []),
        ("lilypond", "score.ly", "-dcrop -dbackend=svg", ["-dcrop", "-dbackend=svg"]),
        ("lilypond", "score.ly", '--include="My Styles"', ["--include=My Styles"]),
        (
            "lilypond",
            "score.ly",
            "--include=abjad/scm  --include=baca/scm",
            ["--include=abjad/scm", "--include=baca/scm"],
        ),
        (
            "lilypond",
            "score.ly",
            ["--include=My Styles", "--include=Bača's Styles"],
            ["--include=My Styles", "--include=Bača's Styles"],
        ),
        ("lilypond", "score.ly", ("-I", "My Styles"), ["-I", "My Styles"]),
    ],
    ids=[
        "plain",
        "spaces",
        "apostrophe",
        "unicode-compound",
        "executable",
        "string",
        "quoted",
        "baca",
        "list",
        "tuple",
    ],
)
def test_argument_boundaries(renderer, executable, source, flags, expected):
    abjad.io.configuration._settings["lilypond_path"] = executable
    abjad.io.run_lilypond(source, flags=flags)
    renderer.assert_called_once()
    command = renderer.call_args.args[0]
    assert not isinstance(command, str)
    assert not renderer.call_args.kwargs.get("shell", False)
    assert list(map(os.fspath, command)) == [
        executable,
        *expected,
        "-dno-point-and-click",
        f"--output={pathlib.Path(source).with_suffix('')}",
        source,
    ]


def test_direct_execution(renderer):
    abjad.io.run_lilypond("score.ly")
    assert not renderer.call_args.kwargs.get("shell", False)


@pytest.mark.parametrize("found", [True, False])
def test_executable_lookup(renderer, monkeypatch, tmp_path, found):
    abjad.io.configuration._settings["lilypond_path"] = ""
    path = str(tmp_path / "My Tools/lilypond") if found else None
    monkeypatch.setattr("shutil.which", lambda name: path)
    abjad.io.run_lilypond("score.ly")
    command = renderer.call_args.args[0]
    executable = shlex.split(command)[0] if isinstance(command, str) else command[0]
    assert os.fspath(executable) == (path or "lilypond")


@pytest.mark.parametrize("code", [0, 7, 124])
@pytest.mark.parametrize("custom", [False, True])
def test_status_and_diagnostics(renderer, tmp_path, code, custom):
    child = renderer.return_value
    child.returncode = child.poll.return_value = code
    child.communicate.return_value = ("Mráz\nsecond line".encode(), None)
    default = tmp_path / "default.log"
    log = tmp_path / "raw log.txt" if custom else default
    log.write_text("stale")
    result = abjad.io.run_lilypond(
        "score.ly", lilypond_log_file_path=log if custom else None
    )
    assert type(result) is int and result == code
    assert renderer.call_args.kwargs["stdout"] == subprocess.PIPE
    assert renderer.call_args.kwargs["stderr"] == subprocess.STDOUT
    timestamp, *lines = log.read_text().splitlines()
    datetime.datetime.strptime(timestamp, "%c")
    assert lines == ["Mráz", "second line"]
    if custom:
        assert not default.exists()


@pytest.mark.parametrize("code", [0, 17])
def test_preserve_existing_postscript(renderer, tmp_path, code):
    child = renderer.return_value
    child.returncode = child.poll.return_value = code
    path = tmp_path / "score.01.ps"
    path.write_bytes(b"existing document")
    abjad.io.run_lilypond("score.01.ly")
    assert path.read_bytes() == b"existing document"


def test_interrupted_renderer(renderer, tmp_path):
    class Alarm(Exception):
        pass

    child = renderer.return_value
    child.returncode = child.poll.return_value = None
    alarm = Alarm("render timed out")
    child.communicate.side_effect = alarm
    log = tmp_path / "raw.log"
    with pytest.raises(Alarm) as exc:
        abjad.io.run_lilypond("score.ly", lilypond_log_file_path=log)
    assert exc.value is alarm
    assert not log.exists()
    assert child.kill.called or child.terminate.called
    assert child.wait.called or child.communicate.call_count > 1


@pytest.mark.parametrize("flags", [None, b"--png", ["--png", 12]])
def test_invalid_flags(renderer, flags):
    with pytest.raises(TypeError):
        abjad.io.run_lilypond("score.ly", flags=flags)
    renderer.assert_not_called()


def test_invalid_diagnostic_bytes(renderer, tmp_path):
    renderer.return_value.communicate.return_value = (b"before\xffafter", None)
    abjad.io.run_lilypond("score.ly")
    assert "before\ufffdafter" in (tmp_path / "default.log").read_text(encoding="utf-8")
