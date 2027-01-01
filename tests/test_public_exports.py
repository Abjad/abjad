import abjad


def test_public_exports_exist():
    missing = [name for name in abjad.__all__ if not hasattr(abjad, name)]
    assert not missing, missing


def test_public_exports_are_unique():
    names = abjad.__all__
    assert len(names) == len(set(names))


def test_wildcard_import():
    namespace = {}
    exec("from abjad import *", {}, namespace)
    assert set(namespace) == set(abjad.__all__)
    for name in abjad.__all__:
        assert namespace[name] is getattr(abjad, name)
