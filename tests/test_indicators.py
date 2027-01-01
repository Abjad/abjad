import pytest

import abjad


def test_indicators_01():
    """
    Conditions:
        * indicator_1, indicator_2 attach to same leaf
        * class(indicator_1) is class(indicator_2)
        * indicator_1 == indicator_2
        * indicator_1 is not hidden
        * indicator_2 is not hidden
    Result:
        * raises exception
    """
    staff = abjad.Staff("c'4 d' e' f'")
    abjad.attach(abjad.Clef("treble"), staff[0])
    with pytest.raises(Exception) as e:
        abjad.attach(abjad.Clef("treble"), staff[0])
    assert "attempting to attach conflicting indicator" in str(e)


def test_indicators_02():
    """
    Conditions:
        * indicator_1, indicator_2 attach to same leaf
        * class(indicator_1) is class(indicator_2)
        * indicator_1 != indicator_2
        * indicator_1 is not hidden
        * indicator_2 is not hidden
    Result:
        * raises exception
    """
    staff = abjad.Staff("c'4 d' e' f'")
    abjad.attach(abjad.Clef("treble"), staff[0])
    with pytest.raises(Exception):
        abjad.attach(abjad.Clef("alto"), staff[0])


def test_indicators_03():
    """
    Conditions:
        * indicator_1, indicator_2 attach to same leaf
        * class(indicator_1) is class(indicator_2)
        * indicator_1 == indicator_2
        * indicator_1 is hidden
        * indicator_2 is hidden
    Result:
        * raises exception
    """
    staff = abjad.Staff("c'4 d' e' f'")
    abjad.attach(abjad.Clef("treble"), staff[0], hide=True)
    with pytest.raises(Exception):
        abjad.attach(abjad.Clef("treble"), staff[0], hide=True)


def test_indicators_04():
    """
    Conditions:
        * indicator_1, indicator_2 attach to same leaf
        * class(indicator_1) is class(indicator_2)
        * indicator_1 == indicator_2
        * indicator_1 is not hidden
        * indicator_2 is hidden
    Result:
        * raises exception
    """
    staff = abjad.Staff("c'4 d' e' f'")
    abjad.attach(abjad.Clef("treble"), staff[0])
    with pytest.raises(Exception):
        abjad.attach(abjad.Clef("treble", hide=True), staff[0])


def test_indicators_05():
    """
    Conditions:
        * indicator_1, indicator_2 attach to same leaf
        * class(indicator_1) is class(indicator_2)
        * indicator_1 == indicator_2
        * indicator_1 is hidden
        * indicator_2 is not hidden
    Result:
        * raises exception
    """
    staff = abjad.Staff("c'4 d' e' f'")
    abjad.attach(abjad.Clef("treble"), staff[0], hide=True)
    with pytest.raises(Exception):
        abjad.attach(abjad.Clef("treble"), staff[0])


def test_indicators_06():
    """
    Conditions:
        * indicator_1, indicator_2 attach to same leaf
        * class(indicator_1) is class(indicator_2)
        * indicator_1 =! indicator_2
        * indicator_1 is not hidden
        * indicator_2 is hidden
    Result:
        * ok
    """
    staff = abjad.Staff("c'4 d' e' f'")
    abjad.attach(abjad.Clef("treble"), staff[0])
    abjad.attach(abjad.Clef("alto"), staff[0], hide=True)


def test_indicators_07():
    """
    Conditions:
        * indicator_1, indicator_2 attach to same leaf
        * class(indicator_1) is class(indicator_2)
        * indicator_1 != indicator_2
        * indicator_1 is hidden
        * indicator_2 is not hidden
    Result:
        * ok
    """
    staff = abjad.Staff("c'4 d' e' f'")
    abjad.attach(abjad.Clef("treble"), staff[0], hide=True)
    abjad.attach(abjad.Clef("alto"), staff[0])


def test_indicators_08():
    """
    Conditions:
        * indicator_1, indicator_2 attach to same leaf
        * class(indicator_1) is class(indicator_2)
        * indicator_1 == indicator_2
        * indicator_1.site != indicator_2.site
    Result:
        * ok
    """
    voice = abjad.Voice("c'4", name="Voice")
    staff = abjad.Staff([voice], name="Staff")
    abjad.Score([staff], name="Score")
    abjad.attach(abjad.BarLine("|", site="before"), voice[0])
    abjad.attach(abjad.BarLine("|", site="after"), voice[0])

    # TODO: this should raise some other type of exception
    #       having to do with redundancy because ottava 1
    #       followed later by ottava 1 is redundant;
    #       this arises only for persistent indicators
    voice = abjad.Voice("c'4", name="Voice")
    staff = abjad.Staff([voice], name="Staff")
    abjad.Score([staff], name="Score")
    abjad.attach(abjad.Ottava(1, site="before"), voice[0])
    abjad.attach(abjad.Ottava(1, site="after"), voice[0])


def test_indicators_09():
    """
    Conditions:
        * indicator_1, indicator_2 attach to same leaf
        * class(indicator_1) is class(indicator_2)
        * indicator_1 != indicator_2
        * indicator_1.site != indicator_2.site
    Result:
        * ok
    """
    voice = abjad.Voice("c'4", name="Voice")
    staff = abjad.Staff([voice], name="Staff")
    abjad.Score([staff], name="Score")
    abjad.attach(abjad.BarLine("|", site="before"), voice[0])
    abjad.attach(abjad.BarLine("||", site="after"), voice[0])

    voice = abjad.Voice("c'4", name="Voice")
    staff = abjad.Staff([voice], name="Staff")
    abjad.Score([staff], name="Score")
    abjad.attach(abjad.Ottava(1, site="before"), voice[0])
    abjad.attach(abjad.Ottava(0, site="after"), voice[0])


def test_indicators_10():
    """
    Conditions:
        * indicator_1, indicator_2 attach to same leaf
        * class(indicator_1) is class(indicator_2)
        * indicator_1 == indicator_2
        * indicator_1.site == indicator_2.site
    Result:
        * exception
    """
    voice = abjad.Voice("c'4", name="Voice")
    staff = abjad.Staff([voice], name="Staff")
    abjad.Score([staff], name="Score")
    abjad.attach(abjad.BarLine("|", site="after"), voice[0])
    with pytest.raises(Exception) as e:
        abjad.attach(abjad.BarLine("|", site="after"), voice[0])
    assert "attempting to attach conflicting indicator" in str(e)

    voice = abjad.Voice("c'4", name="Voice")
    staff = abjad.Staff([voice], name="Staff")
    abjad.Score([staff], name="Score")
    abjad.attach(abjad.Ottava(1, site="before"), voice[0])
    with pytest.raises(Exception) as e:
        abjad.attach(abjad.Ottava(1, site="before"), voice[0])
    assert "attempting to attach conflicting indicator" in str(e)


def test_indicators_11():
    """
    Conditions:
        * indicator_1, indicator_2 attach to same leaf
        * class(indicator_1) is class(indicator_2)
        * indicator_1 != indicator_2
        * indicator_1.site == indicator_2.site
    Result:
        * exception
    """
    voice = abjad.Voice("c'4", name="Voice")
    staff = abjad.Staff([voice], name="Staff")
    abjad.Score([staff], name="Score")
    abjad.attach(abjad.BarLine("|", site="after"), voice[0])
    with pytest.raises(Exception) as e:
        abjad.attach(abjad.BarLine("||", site="after"), voice[0])
    assert "attempting to attach conflicting indicator" in str(e)

    voice = abjad.Voice("c'4", name="Voice")
    staff = abjad.Staff([voice], name="Staff")
    abjad.Score([staff], name="Score")
    abjad.attach(abjad.Ottava(1, site="before"), voice[0])
    with pytest.raises(Exception) as e:
        abjad.attach(abjad.Ottava(0, site="before"), voice[0])
    assert "attempting to attach conflicting indicator" in str(e)


def test_allowable_sites():
    """
    Indicators with "allowable_sites" property behave like this.
    """

    voice = abjad.Voice("c'4")
    literal = abjad.LilyPondLiteral("% leaf comment", site="before")
    abjad.attach(literal, voice[0])
    literal = abjad.LilyPondLiteral("% container comment", site="opening")
    abjad.attach(literal, voice)
    literal = abjad.LilyPondLiteral("% container comment", site="opening")
    with pytest.raises(Exception) as e:
        abjad.attach(literal, voice[0])
    assert "allows only" in str(e)


def test_StartTrillSpan_01():
    """
    Forces trill pitch head accidental when force_trill_pitch_head_accidental=True.
    """

    voice = abjad.Voice("c'4 d' e' f'")
    start_trill_span = abjad.StartTrillSpan(
        pitch=abjad.NamedPitch("D4"),
        force_trill_pitch_head_accidental=True,
    )
    abjad.attach(start_trill_span, voice[0])
    stop_trill_span = abjad.StopTrillSpan()
    abjad.attach(stop_trill_span, voice[-1])

    assert abjad.lilypond(voice) == abjad.string.normalize(r"""
        \new Voice
        {
            \pitchedTrill
            c'4
            \startTrillSpan d'!
            d'4
            e'4
            f'4
            \stopTrillSpan
        }
        """)


def test_indicators_Dynamic_01():
    """
    Duplicate dynamics raise exception on attach.
    """

    voice = abjad.Voice("c'4")
    dynamic_1 = abjad.Dynamic("p")
    abjad.attach(dynamic_1, voice[0])
    dynamic_2 = abjad.Dynamic("p")
    with pytest.raises(Exception) as exception:
        abjad.attach(dynamic_2, voice[0])
    assert "attempting to attach conflicting indicator" in str(exception)


@pytest.mark.parametrize(
    "pair",
    [(3, 8), (4, 4), (1, 3), (4, 3), (5, 14)],
    ids=["3/8", "4/4", "1/3", "4/3", "5/14"],
)
@pytest.mark.parametrize("hide", [False, True], ids=["visible", "hidden"])
@pytest.mark.parametrize(
    "partial", [None, abjad.Duration(1, 8)], ids=["full", "pickup"]
)
def test_indicators_TimeSignature_format(pair, hide, partial):
    """Format only the requested pickup and meter, without warning directives."""
    staff = abjad.Staff("c'8")
    score = abjad.Score([staff])
    note = score[0][0]
    signature = abjad.TimeSignature(pair, partial=partial)
    abjad.attach(signature, note, hide=hide)
    expected = []
    if not hide:
        if partial is not None:
            expected.append(r"\partial 8")
        expected.append(rf"\time {pair[0]}/{pair[1]}")
    expected.append("c'8")
    assert abjad.lilypond(note).splitlines() == expected
