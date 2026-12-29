"""PNG persistence with real temporary files and simulated LilyPond output."""

import pathlib

import pytest

import abjad


@pytest.fixture
def render(monkeypatch, tmp_path):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.setattr(abjad.persist.tempfile, "tempdir", str(scratch))
    original_listdir = abjad.persist.os.listdir

    def persist(names, *, preview=False, exit_code=0, failure=None):
        def run_lilypond(ly_path, *, flags):
            path = pathlib.Path(ly_path)
            assert path.parent.parent == scratch
            assert path.is_file()
            assert ("-dpreview" in flags) == preview
            for name in names:
                (path.parent / name).write_bytes(b"new")
            if failure == "render":
                raise OSError("render failed")
            return exit_code

        def listdir(directory):
            # Force a known enumeration order regardless of the filesystem.
            if (
                not isinstance(directory, int)
                and pathlib.Path(directory).parent == scratch
            ):
                if failure == "list":
                    raise OSError("list failed")
                return [*names, "section.01.ly"]
            return original_listdir(directory)

        def fail(*args, **kwargs):
            raise OSError(f"{failure} failed")

        monkeypatch.setattr(abjad.persist._io, "run_lilypond", run_lilypond)
        monkeypatch.setattr(abjad.persist.os, "listdir", listdir)
        if failure in ("copy", "move"):
            monkeypatch.setattr(abjad.persist.shutil, failure, fail)
        file = abjad.LilyPondFile(
            [abjad.Block("score", items=[abjad.Score([])])],
            lilypond_language_token=False,
            lilypond_version_token=False,
        )
        return abjad.persist.as_png(file, tmp_path / "section.01.png", preview=preview)

    return persist


@pytest.mark.parametrize(
    "suffixes, preview",
    [
        ([".png"], False),
        (["-page1.png", "-page2.png", "-page10.png"], False),
        ([".png", ".preview.png"], True),
        (["-page1.png", "-page2.png", "-page10.png", ".preview.png"], True),
        (["-page2.png", "-page10.png", "-alpha.png", "-beta.png"], False),
    ],
    ids=["single", "pages", "preview", "pages-preview", "other-pngs"],
)
def test_png_output_order(suffixes, preview, render, tmp_path):
    names = ["section.01" + suffix for suffix in suffixes]
    paths, _, _, code = render([*reversed(names), "notes.txt"], preview=preview)
    assert code == 0
    assert paths == tuple(str(tmp_path / name) for name in names)
    for name in names:
        assert (tmp_path / name).read_bytes() == b"new"
    assert not (tmp_path / "notes.txt").exists()
    assert not list((tmp_path / "scratch").iterdir())


@pytest.mark.parametrize("failure", ["copy", "render", "list", "move"])
def test_png_cleanup_after_exception(failure, render, tmp_path):
    with pytest.raises(OSError, match=f"{failure} failed"):
        render(["section.01.png"], failure=failure)
    assert (tmp_path / "section.01.ly").is_file()
    assert not list((tmp_path / "scratch").iterdir())


@pytest.mark.parametrize("partial", [False, True])
def test_png_failure_returns_no_paths(partial, render, tmp_path):
    names = ["section.01.png"] if partial else []
    paths, formatting, rendering, code = render(names, exit_code=17)
    assert code == 17
    assert isinstance(formatting, float)
    assert isinstance(rendering, float)
    assert paths == ()
    assert not (tmp_path / "section.01.png").exists()
    assert (tmp_path / "section.01.ly").is_file()
    assert not list((tmp_path / "scratch").iterdir())


def test_png_failure_preserves_destination(render, tmp_path):
    existing = tmp_path / "section.01-page1.png"
    existing.write_bytes(b"previous")
    other = tmp_path / "section.01-page2.png"
    render([existing.name, other.name], exit_code=17)
    assert existing.read_bytes() == b"previous"
    assert not other.exists()
