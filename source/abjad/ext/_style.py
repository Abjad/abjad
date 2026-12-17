"""Style API signatures and examples without Uqbar's stylesheet installer."""

import pathlib

from uqbar.sphinx.style import on_doctree_read


def _add_static_path(app, config):
    config.html_static_path.append(str(pathlib.Path(__file__).with_name("static")))


def setup(app):
    app.connect("config-inited", _add_static_path)
    app.connect("doctree-read", on_doctree_read)
    app.add_css_file("abjad-style.css")
    return {"parallel_read_safe": True, "parallel_write_safe": True}
