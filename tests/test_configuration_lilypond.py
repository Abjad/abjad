"""Exercise LilyPond selection with isolated, executable stand-ins."""

import os
import subprocess
import sys

import pytest

import abjad

pytestmark = pytest.mark.skipif(
    os.name != "posix", reason="requires executable scripts"
)


@pytest.fixture
def installations(tmp_path, monkeypatch):
    # Avoid reading or writing the user's configuration during these probes.
    monkeypatch.setattr(abjad.configuration.Configuration, "_lilypond_versions", {})
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.chdir(tmp_path)

    def install(directory, banner="GNU LilyPond 2.26.0 (running Guile 3.0)", code=0):
        path = tmp_path / directory / "lilypond"
        path.parent.mkdir(exist_ok=True)
        path.write_text(
            f"#!{sys.executable}\n"
            "import pathlib, sys\n"
            "path = pathlib.Path(__file__)\n"
            "with path.with_suffix('.calls').open('a') as stream:\n"
            "    print(sys.argv[1:], file=stream)\n"
            "if sys.argv[1:] == ['--version']:\n"
            f"    print({banner!r})\n"
            f"    sys.exit({code})\n"
        )
        path.chmod(0o755)
        return path

    return install


def _config(path=None):
    cls = abjad.configuration.Configuration
    config = cls.__new__(cls)
    config._settings = {"lilypond_path": str(path) if path else None}
    return config


@pytest.mark.parametrize("override", [False, True])
def test_renderers_agree(installations, monkeypatch, tmp_path, override):
    default = installations(".")
    other = installations("Composer's Tools")
    executable = other if override else default
    config = _config(other if override else None)
    monkeypatch.setattr(abjad.io, "configuration", config)
    source = tmp_path / "score.ly"
    source.write_text("r1")
    assert abjad.io.run_lilypond(source, lilypond_log_file_path=tmp_path / "log") == 0
    job = abjad.io.LilyPondIO(
        None, string="r1", output_directory=tmp_path, should_open=False
    )
    assert job()[3] is True
    assert len(executable.with_suffix(".calls").read_text().splitlines()) == 2


def test_version_override_without_path_installation(installations):
    path = installations("Mráz & O'Brien")
    assert _config(path).lilypond_version_string() == "2.26.0"


def test_missing_override_does_not_fall_back(installations, tmp_path):
    installations(".")
    with pytest.raises(FileNotFoundError):
        _config(tmp_path / "missing").lilypond_version_string()


def test_generated_version_follows_override(installations, monkeypatch):
    installations(".")
    other = installations("development", "GNU LilyPond 2.27.1")
    monkeypatch.setattr(abjad.lilypondfile, "configuration", _config(other))
    result = abjad.lilypond(abjad.LilyPondFile(items=["{ r1 }"]))
    assert result.splitlines()[0] == r'\version "2.27.1"'


def test_repeated_version_query_is_cached(installations):
    path = installations(".")
    for _ in range(2):
        assert _config().lilypond_version_string() == "2.26.0"
    assert path.with_suffix(".calls").read_text().splitlines() == ["['--version']"]


def test_cache_distinguishes_overrides(installations):
    first = installations(".")
    second = installations("development", "GNU LilyPond 2.27.1")
    assert _config(first).lilypond_version_string() == "2.26.0"
    assert _config(second).lilypond_version_string() == "2.27.1"


def test_cache_follows_path(installations, monkeypatch):
    installations(".")
    second = installations("development", "GNU LilyPond 2.27.1")
    config = _config()
    assert config.lilypond_version_string() == "2.26.0"
    monkeypatch.setenv("PATH", str(second.parent))
    assert config.lilypond_version_string() == "2.27.1"


def test_failed_version_query_is_not_cached(installations):
    installations(".", code=7)
    config = _config()
    with pytest.raises(subprocess.CalledProcessError) as error:
        config.lilypond_version_string()
    assert error.value.returncode == 7
    installations(".", "GNU LilyPond 2.27.1")
    assert config.lilypond_version_string() == "2.27.1"


@pytest.mark.parametrize(
    "banner", ["", "GNU LilyPond", "GNU LilyPond unknown", "Other Tool 2.26.0"]
)
def test_invalid_version_banner(installations, banner):
    installations(".", banner)
    with pytest.raises(RuntimeError, match="LilyPond"):
        _config().lilypond_version_string()
