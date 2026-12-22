import abjad


def test_Component__sibling_01():
    """
    Returns component when index is in range.
    """

    staff = abjad.Staff("c' d' e' f'")
    assert staff[1]._sibling(1) is staff[2]
    assert staff[1]._sibling(-1) is staff[0]


def test_Component__sibling_02():
    """
    Returns none when component has no parent.
    """

    staff = abjad.Staff("c' d' e' f'")
    assert staff._sibling(1) is None


def test_Component__sibling_03():
    staff = abjad.Staff(r"c'4 \tuplet 3/2 { d'8 e'8 f'8 } g'2")

    assert abjad.lilypond(staff) == abjad.string.normalize(r"""
        \new Staff
        {
            c'4
            \tuplet 3/2
            {
                d'8
                e'8
                f'8
            }
            g'2
        }
        """)

    leaves = abjad.select.leaves(staff)
    tuplet = staff[1]

    assert leaves[0]._sibling(-1) is None
    assert leaves[0]._sibling(1) is tuplet

    assert tuplet._sibling(-1) is leaves[0]
    assert tuplet._sibling(1) is leaves[4]

    assert leaves[1]._sibling(-1) is leaves[0]
    assert leaves[1]._sibling(1) is leaves[2]


def test_Component__get_wrappers_empty_and_annotated():
    note = abjad.Note("c'4")
    assert abjad.get.wrappers(note) == []
    abjad.annotate(note, "dynamic", abjad.Dynamic("f"))
    assert abjad.get.wrappers(note) == []
    assert abjad.get.wrappers(note, abjad.Dynamic) == []
    abjad.attach(abjad.Clef("alto"), note)
    wrappers = abjad.get.wrappers(note)
    assert len(wrappers) == 1
    clef = wrappers.pop()
    assert abjad.get.wrappers(note)[0] is clef
    assert abjad.get.wrappers(note, ()) == []


def test_Component__get_wrappers_mixed_prototypes():
    note = abjad.Note("c'4")
    clef = abjad.Clef("alto")
    dynamic = abjad.Dynamic("p")
    bundle = abjad.bundle(dynamic, r"- \tweak color #red")
    abjad.attach(clef, note)
    abjad.attach(bundle, note)
    first, second = abjad.get.wrappers(note)
    prototypes = (dynamic, abjad.Clef, clef, bundle, abjad.Dynamic)
    a, b = abjad.get.wrappers(note, prototypes)
    assert a is first
    assert b is second
    for prototype in (bundle, dynamic, abjad.Dynamic, second):
        (match,) = abjad.get.wrappers(note, prototype)
        assert match is second
    a, b = abjad.get.wrappers(note, abjad.wrapper.Wrapper)
    assert a is first
    assert b is second


def test_Component__get_wrappers_attributes():
    note = abjad.Note("c'4")
    abjad.attach(abjad.Clef("alto"), note)
    bundle = abjad.bundle(abjad.Dynamic("p"), r"- \tweak color #red")
    abjad.attach(bundle, note)
    dynamic = abjad.get.wrapper(note, abjad.Dynamic)
    for prototype in (None, bundle, abjad.Dynamic, (abjad.Clef, abjad.Dynamic)):
        (match,) = abjad.get.wrappers(note, prototype, attributes={"name": "p"})
        assert match is dynamic
        assert abjad.get.wrappers(note, prototype, attributes={"name": "f"}) == []


def test_Component__get_wrappers_comparison_order():
    comparisons = []

    class Probe:
        def __eq__(self, other):
            comparisons.append(other)
            return False

    note = abjad.Note("c'4")
    clef = abjad.Clef("alto")
    bundle = abjad.bundle(clef, r"- \tweak color #red")
    abjad.attach(bundle, note)
    assert abjad.get.wrappers(note, Probe()) == []
    assert comparisons == [bundle, clef]
    comparisons.clear()
    assert len(abjad.get.wrappers(note, (Probe(), abjad.Clef))) == 1
    assert comparisons == []
