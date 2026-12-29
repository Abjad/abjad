"""Path contracts shared by the persistence functions."""

import pathlib

import pytest

import abjad


class _TextPath:
    def __init__(self, path):
        self.path = path

    def __fspath__(self):
        return str(self.path)


@pytest.fixture
def calls(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    events = []

    def illustrate(*args, **kwargs):
        events.append("illustrate")
        block = abjad.Block("score", items=[abjad.Score([])])
        return abjad.LilyPondFile(
            [block], lilypond_language_token=False, lilypond_version_token=False
        )

    def render(path, *, flags):
        events.append("render")
        assert pathlib.Path(path).is_file()
        return 0

    def prompt(*args):
        pytest.fail("Persistence requested interactive input.")

    monkeypatch.setattr("builtins.input", prompt)
    monkeypatch.setattr(abjad.persist._illustrators, "illustrate", illustrate)
    monkeypatch.setattr(abjad.persist._io, "run_lilypond", render)
    return events


@pytest.mark.parametrize("extension", ["ly", "pdf", "png", "midi"])
@pytest.mark.parametrize(
    "path, error",
    [
        (None, ValueError),
        ("", ValueError),
        ("score", ValueError),
        ("score.txt", ValueError),
        (pathlib.Path("nested/score.txt"), ValueError),
        (42, TypeError),
        (b"score", TypeError),
    ],
)
def test_invalid_path(extension, path, error, calls, tmp_path):
    persist = getattr(abjad.persist, f"as_{extension}")
    with pytest.raises(error):
        persist(object(), path)
    assert calls == []
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("extension", ["ly", "pdf", "png", "midi"])
def test_uppercase_suffix(extension, calls, tmp_path):
    persist = getattr(abjad.persist, f"as_{extension}")
    with pytest.raises(ValueError):
        persist(object(), f"score.{extension.upper()}")
    assert calls == []
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("suffix", ["ly", "ily", "pdf", "png", "midi", "mid"])
@pytest.mark.parametrize("path_type", [str, pathlib.Path, _TextPath])
@pytest.mark.parametrize("parent", [".", "~/scores"])
def test_compound_path(suffix, path_type, parent, calls, tmp_path):
    extension = {"ily": "ly", "mid": "midi"}.get(suffix, suffix)
    persist = getattr(abjad.persist, f"as_{extension}")
    directory = tmp_path if parent == "." else tmp_path / "scores"
    directory.mkdir(exist_ok=True)
    path = pathlib.Path(parent) / f"section.01.{suffix}"
    persist(object(), path_type(path))
    source = directory / (path.name if extension == "ly" else "section.01.ly")
    assert source.is_file()
    assert calls.count("render") == (0 if extension == "ly" else 1)


@pytest.mark.parametrize("extension", ["ly", "pdf", "png", "midi"])
def test_create_missing_parents_without_prompt(extension, calls, tmp_path):
    persist = getattr(abjad.persist, f"as_{extension}")
    directory = tmp_path / "scores" / "section"
    persist(object(), directory / f"music.{extension}")
    assert (directory / "music.ly").is_file()
    assert calls.count("render") == (0 if extension == "ly" else 1)


@pytest.mark.parametrize("extension", ["ly", "pdf", "png", "midi"])
@pytest.mark.parametrize("ending", ["/", "/."])
def test_reject_directory_spelling(extension, ending, calls, tmp_path):
    persist = getattr(abjad.persist, f"as_{extension}")
    with pytest.raises(ValueError):
        persist(object(), f"score.{extension}{ending}")
    assert calls == []
    assert not list(tmp_path.iterdir())
