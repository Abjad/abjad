import pickle

import abjad


def test_effective_wrapper_attach_and_detach():
    staff = abjad.Staff("c'4 d'4")
    instrument = abjad.Violin()
    abjad.attach(instrument, staff[0])
    assert abjad.get.effective_indicator(staff[-1], abjad.Instrument) is instrument
    assert abjad.get.effective_wrapper(staff[-1], abjad.Clef) is None
    clef = abjad.Clef("alto")
    abjad.attach(clef, staff[0])
    assert abjad.get.effective_indicator(staff[-1], abjad.Clef) is clef
    abjad.detach(abjad.Clef, staff[0])
    assert abjad.get.effective_wrapper(staff[-1], abjad.Clef) is None


def test_effective_wrapper_order_and_filters():
    staff = abjad.Staff("c'4 d'4 e'4 f'4")
    alto, bass = abjad.Clef("alto"), abjad.Clef("bass")
    abjad.attach(abjad.bundle(bass, r"- \tweak color #red"), staff[2])
    abjad.attach(alto, staff[0])
    first = abjad.get.effective_wrapper(staff[1], abjad.Clef)
    last = abjad.get.effective_wrapper(staff[3], abjad.Clef)
    assert first.unbundle_indicator() is alto
    assert last.unbundle_indicator() is bass
    assert abjad.get.effective_wrapper(staff[3], abjad.Clef, n=-1) is first
    assert abjad.get.effective_wrapper(staff[1], abjad.Clef, n=1) is last
    assert abjad.get.effective_wrapper(staff[3], (abjad.Clef, abjad.Dynamic)) is last
    attributes = {"name": "alto"}
    assert (
        abjad.get.effective_wrapper(staff[3], abjad.Clef, attributes=attributes)
        is first
    )


def test_effective_wrapper_same_offset():
    staff = abjad.Staff("c'4 d'4")
    alto, bass = abjad.Clef("alto"), abjad.Clef("bass")
    abjad.attach(alto, staff[0])
    abjad.attach(bass, staff[0], deactivate=True, tag=abjad.Tag("TEST"))
    assert abjad.get.effective_indicator(staff[0], abjad.Clef) is alto
    assert abjad.get.effective_indicator(staff[1], abjad.Clef) is alto
    attributes = {"name": "bass"}
    assert (
        abjad.get.effective_indicator(staff[1], abjad.Clef, attributes=attributes)
        is bass
    )
    assert abjad.get.effective_indicator(staff[1], abjad.Clef) is alto


def test_effective_wrapper_replace_and_move():
    source = abjad.Staff("c'4 d'4")
    target = abjad.Staff("e'4 f'4")
    abjad.attach(abjad.Clef("alto"), source[0])
    abjad.attach(abjad.Clef("bass"), target[0])
    wrapper = abjad.get.effective_wrapper(source[1], abjad.Clef)
    assert abjad.get.effective_wrapper(target[1], abjad.Clef) is not wrapper
    abjad.mutate.replace(source[0], abjad.Note("g'4"), wrappers=True)
    assert abjad.get.effective_wrapper(source[1], abjad.Clef) is wrapper
    target.insert(1, source.pop(0))
    assert abjad.get.effective_wrapper(source[0], abjad.Clef) is None
    assert abjad.get.effective_wrapper(target[-1], abjad.Clef) is wrapper


def test_effective_wrapper_copy_and_pickle():
    class LocalIndicator:
        pass

    staff = abjad.Staff("c'4 d'4")
    abjad.attach(abjad.Clef("alto"), staff[0])
    original = abjad.get.effective_wrapper(staff[1], abjad.Clef)
    assert abjad.get.effective_wrapper(staff[1], LocalIndicator) is None
    for copy in (abjad.mutate.copy(staff), pickle.loads(pickle.dumps(staff))):
        wrapper = abjad.get.effective_wrapper(copy[1], abjad.Clef)
        assert wrapper.component() is copy[0]
        abjad.detach(abjad.Clef, copy[0])
        assert abjad.get.effective_wrapper(copy[1], abjad.Clef) is None
        assert abjad.get.effective_wrapper(staff[1], abjad.Clef) is original
