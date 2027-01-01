import pathlib
import re
import shutil
import subprocess
import sys

import pytest
from uqbar.strings import normalize

from abjad.ext.sphinx import AbjadModuleDocumenter


@pytest.fixture
def rm_dirs(app):
    path = pathlib.Path(app.doctreedir)
    shutil.rmtree(path)
    yield


def _assert_no_unexpected_warnings(warning_output: str):
    for line in warning_output.splitlines():
        assert False, f"Unexpected warning: {line}"


@pytest.mark.sphinx("html", testroot="ext-sphinx")
def test_ext_sphinx_01(app, status, warning, rm_dirs):
    app.build()
    _assert_no_unexpected_warnings(warning.getvalue().strip())
    images_path = pathlib.Path(app.outdir) / "_images"
    assert sorted(path.name for path in images_path.iterdir()) == [
        "lilypond-2065254c213caa1da7f276b113c411fe735780505cfebb626eb6af1832248d37.cropped.svg",
        "lilypond-2065254c213caa1da7f276b113c411fe735780505cfebb626eb6af1832248d37.ly",
        "lilypond-2065254c213caa1da7f276b113c411fe735780505cfebb626eb6af1832248d37.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-1.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-2.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-3.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-4.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef.cropped.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef.ly",
    ]

    index_path = pathlib.Path(app.srcdir) / "_build" / "html" / "index.html"
    index_source = index_path.read_text()
    assert "ga.js" not in index_source
    assert re.findall(r"lilypond-\w{64}(?:-\d+|.cropped)?\.svg", index_source) == [
        "lilypond-2065254c213caa1da7f276b113c411fe735780505cfebb626eb6af1832248d37.cropped.svg",
        "lilypond-2065254c213caa1da7f276b113c411fe735780505cfebb626eb6af1832248d37.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef.cropped.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-1.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-2.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-3.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-4.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-2.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-3.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-1.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-1.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-1.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-2.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-2.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-3.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-3.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-4.svg",
        "lilypond-2e1d3707c4c266f8abec146c8af80dd191b7ab568a99eb82417c2bed8a8872ef-4.svg",
    ]


@pytest.mark.sphinx("text", testroot="ext-sphinx")
def test_ext_sphinx_02(app, status, warning, rm_dirs):
    app.build()
    _assert_no_unexpected_warnings(warning.getvalue().strip())
    index_path = pathlib.Path(app.srcdir) / "_build" / "text" / "index.txt"
    assert normalize(index_path.read_text()) == normalize(r"""
        Fake Docs
        *********

        This will show the cropped version of the staff:

           >>> staff = abjad.Staff("c' d' e' f'")
           >>> abjad.show(staff)

           \version "2.19.83"
           \language "english"
           \score
           {
               \new Staff
               {
                   c'4
                   d'4
                   e'4
                   f'4
               }
           }

        This will show the uncropped version of the staff:

           >>> abjad.show(staff)

           \version "2.19.83"
           \language "english"
           \score
           {
               \new Staff
               {
                   c'4
                   d'4
                   e'4
                   f'4
               }
           }

        This will show the single-SVG cropped version of the 4-page staff:

           >>> multipage_staff = abjad.Staff("c'1 d'1 e'1 f'1")
           >>> for note in multipage_staff:
           ...     page_break = abjad.LilyPondLiteral(r"\pageBreak", site="after")
           ...     abjad.attach(page_break, note)
           ...
           >>> abjad.show(multipage_staff)

           \version "2.19.83"
           \language "english"
           \score
           {
               \new Staff
               {
                   c'1
                   \pageBreak
                   d'1
                   \pageBreak
                   e'1
                   \pageBreak
                   f'1
                   \pageBreak
               }
           }

        This will show four individual pages, because there is no single SVG
        for uncropped output for the 4-page staff:

           >>> abjad.show(multipage_staff)

           \version "2.19.83"
           \language "english"
           \score
           {
               \new Staff
               {
                   c'1
                   \pageBreak
                   d'1
                   \pageBreak
                   e'1
                   \pageBreak
                   f'1
                   \pageBreak
               }
           }

        This will show pages 2, 3 and 1 of the 4-page staff:

           >>> abjad.show(multipage_staff)

           \version "2.19.83"
           \language "english"
           \score
           {
               \new Staff
               {
                   c'1
                   \pageBreak
                   d'1
                   \pageBreak
                   e'1
                   \pageBreak
                   f'1
                   \pageBreak
               }
           }

        This will show all four pages, in a 2x2 grid:

           >>> abjad.show(multipage_staff)

           \version "2.19.83"
           \language "english"
           \score
           {
               \new Staff
               {
                   c'1
                   \pageBreak
                   d'1
                   \pageBreak
                   e'1
                   \pageBreak
                   f'1
                   \pageBreak
               }
           }
        """)


def test_module_index_and_legacy_anchors(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    output = tmp_path / "html"
    (source / "conf.py").write_text('extensions = ["sphinx.ext.autosummary"]')
    (source / "index.rst").write_text(
        "API\n===\n\n.. toctree::\n\n   root\n   bind\n   base\n"
    )
    modules = [
        ("root", "abjad", "abjad-abjad"),
        ("bind", "abjad.bind", "abjad-bind"),
        ("base", "abjad.parsers.base", "abjad-base"),
    ]
    for page, module, _ in modules:
        documenter = AbjadModuleDocumenter(module)
        text = "\n".join(documenter._build_preamble())
        if module == "abjad.bind":
            text += "\n\n.. autosummary::\n\n   abjad.bind.attach\n"
        (source / f"{page}.rst").write_text(text + "\n")
    subprocess.run(
        [sys.executable, "-m", "sphinx", "-W", "-q", "-b", "html", source, output],
        check=True,
    )
    index = (output / "py-modindex.html").read_text()
    for page, module, legacy in modules:
        html = (output / f"{page}.html").read_text()
        assert f"{page}.html#module-{module}" in index
        assert f'id="module-{module}"' in html
        assert f'id="{legacy}"' in html
        assert f"<h1>{module}<" in html


@pytest.mark.parametrize(
    "path, expected",
    [
        ("/tmp/build/source/abjad/score.py", "abjad/score.py"),
        ("/Users/author/.venv/site-packages/roman/__init__.py", "roman/__init__.py"),
        (r"C:\My Projects\source\abjad\ext\sphinx.py", "abjad/ext/sphinx.py"),
        (r"C:\Lib\site-packages\nauert\qtargets.py", "nauert/qtargets.py"),
        ("<stdin>", "<stdin>"),
        ("abjad/score.py", "abjad/score.py"),
        ("/other/example.py", "/other/example.py"),
    ],
)
def test_portable_tracebacks(path, expected):
    from docutils import nodes

    from abjad.ext import sphinx

    frame = f'  File "{path}", line 23, in example'
    text = f">>> example()\nTraceback (most recent call last):\n{frame}\nValueError: {path}"
    block = nodes.literal_block(text, text)
    ordinary = nodes.literal_block(frame, frame)
    tree = nodes.section("", block, ordinary)
    sphinx._portable_tracebacks(None, tree)
    assert block.astext() == block.rawsource == text.replace(path, expected, 1)
    assert ordinary.astext() == ordinary.rawsource == frame
