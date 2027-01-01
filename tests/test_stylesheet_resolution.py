"""Resolve LilyPond stylesheets independently of the developer's abjad.cfg."""

import pathlib
import shutil

import pytest

import abjad

_BUILTIN = pathlib.Path(abjad.__file__).parent / "scm"


@pytest.fixture
def personal(tmp_path, monkeypatch):
    directory = tmp_path / "personal"
    directory.mkdir()
    monkeypatch.setitem(
        abjad.io.configuration._settings, "sphinx_stylesheets_directory", str(directory)
    )
    return directory


def _job(**kwargs):
    return abjad.io.LilyPondIO(None, should_copy_stylesheets=True, **kwargs)


@pytest.mark.parametrize("options", [{}, {"stylesheet_directories": None}])
def test_personal_fallback(personal, options):
    assert _job(**options).stylesheets_directories() == [_BUILTIN, personal]


def test_empty_list_disables_personal_stylesheets(personal):
    job = _job(stylesheet_directories=[])
    assert job.stylesheets_directories() == [_BUILTIN]


def test_project_directories_replace_personal_in_order(tmp_path, personal):
    first = tmp_path / "first directory"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    job = _job(stylesheet_directories=[first, str(second), first])
    assert job.stylesheets_directories() == [_BUILTIN, first, second]
    assert _job().stylesheets_directories() == [_BUILTIN, personal]


def test_copy_project_stylesheets(tmp_path, personal):
    project = tmp_path / "project styles"
    project.mkdir()
    (personal / "private.ily").write_text("private")
    (project / "extra.ily").write_text("project")
    output = tmp_path / "render"
    output.mkdir()
    _job(stylesheet_directories=[project]).copy_stylesheets(output)
    assert (output / "abjad.ily").is_file()
    assert (output / "extra.ily").is_file()
    assert (output / "extra.ily").read_text() == "project"
    assert not (output / "private.ily").exists()


def test_missing_project_directory(tmp_path, personal):
    missing = tmp_path / "missing-styles"
    with pytest.raises((ValueError, FileNotFoundError), match="missing-styles"):
        _job(stylesheet_directories=[missing]).stylesheets_directories()


@pytest.mark.parametrize(
    "mode, success",
    [
        ("personal", True),
        ("missing", False),
        ("project", True),
        ("relative", True),
        ("empty", False),
    ],
)
def test_sphinx_stylesheet_resolution(mode, success, personal, tmp_path, make_app):
    source = tmp_path / "source"
    root = pathlib.Path(__file__).parent / "roots" / "test-ext-sphinx"
    shutil.copytree(root, source)
    project = tmp_path / "project styles"
    project.mkdir()
    if mode != "missing":
        directory = project if mode in ("project", "relative") else personal
        (directory / "lilypond-fixture.ily").write_text("fixtureMusic = { c'4 }\n")
    if mode in ("project", "relative", "empty"):
        paths = [str(project)] if mode == "project" else []
        if mode == "relative":
            paths = ["../project styles"]
        with (source / "conf.py").open("a") as file:
            file.write(f"\nabjad_stylesheet_directories = {paths!r}\n")
    (source / "index.rst").write_text(r"""Stylesheets
===========

::

    >>> include = r'\include "lilypond-fixture.ily"'
    >>> music = r'\score { \fixtureMusic }'
    >>> abjad.show(abjad.LilyPondFile(items=[include, music]))
""")
    app = make_app(srcdir=source, buildername="html")
    app.build()
    warnings = app.warning.getvalue()
    images = pathlib.Path(app.outdir) / "_images"
    if success:
        assert not warnings, warnings
        assert list(images.glob("*.cropped.svg"))
        assert not list(images.glob("*.ily"))
    else:
        assert "LilyPond render failed" in warnings
        assert "lilypond-fixture.ily" in warnings


def test_stylesheet_option_stays_out_of_illustration_keywords(personal):
    job = _job(stylesheet_directories=None)
    assert "stylesheet_directories" not in job.keywords


@pytest.mark.parametrize("invalid", ["styles", b"styles", 1, [None], [b"styles"], {}])
def test_invalid_directory_types(invalid):
    with pytest.raises(TypeError):
        _job(stylesheet_directories=invalid).stylesheets_directories()


def test_empty_directory_name():
    with pytest.raises(ValueError, match="Empty"):
        _job(stylesheet_directories=[""]).stylesheets_directories()


def test_file_instead_of_directory(tmp_path):
    file = tmp_path / "file.ily"
    file.touch()
    with pytest.raises(NotADirectoryError, match="file.ily"):
        _job(stylesheet_directories=[file]).stylesheets_directories()


def test_later_directory_wins_filename_collision(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    output = tmp_path / "render"
    output.mkdir()
    for directory in [first, second]:
        directory.mkdir()
        (directory / "shared.ily").write_text(directory.name)
    job = _job(stylesheet_directories=[first, second, first])
    job.copy_stylesheets(output)
    assert (output / "shared.ily").read_text() == "second"


def test_builtin_directory_is_not_copied_twice():
    job = _job(stylesheet_directories=[_BUILTIN, _BUILTIN])
    assert job.stylesheets_directories() == [_BUILTIN]


def test_sphinx_rejects_missing_directory(tmp_path, make_app):
    source = tmp_path / "source"
    root = pathlib.Path(__file__).parent / "roots" / "test-ext-sphinx"
    shutil.copytree(root, source)
    with (source / "conf.py").open("a") as file:
        file.write("\nabjad_stylesheet_directories = ['missing-styles']\n")
    from sphinx.errors import ExtensionError

    with pytest.raises(ExtensionError, match="missing-styles"):
        make_app(srcdir=source, buildername="html")
