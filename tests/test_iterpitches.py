import abjad


def test_transpose_from_sounding_pitch_01():
    voice = abjad.Voice("c'4 c'4 c'4 c'4")
    staff = abjad.Staff([voice])
    trill_pitch = abjad.NamedPitch("d'")
    start_trill_span = abjad.StartTrillSpan(pitch=trill_pitch)
    abjad.attach(start_trill_span, voice[1])
    stop_trill_span = abjad.StopTrillSpan()
    abjad.attach(stop_trill_span, voice[2])
    instrument = abjad.AltoSaxophone()
    abjad.attach(instrument, voice[0])
    abjad.iterpitches.transpose_from_sounding_pitch(voice)
    string = abjad.lilypond(staff)
    assert string == abjad.string.normalize(r"""
        \new Staff
        {
            \new Voice
            {
                a'4
                \pitchedTrill
                a'4
                \startTrillSpan b'
                a'4
                \stopTrillSpan
                a'4
            }
        }
        """)


def test_transpose_from_sounding_pitch_02():
    """
    REGRESSION #1577. Do not lose note-head tweaks on chords during transposition.
    """
    staff = abjad.Staff("<d'' fs''>8 e'4")
    abjad.attach(abjad.Violin(), staff[0])
    abjad.tweak(staff[0].note_heads()[1], r"\tweak color #red")
    abjad.tweak(staff[1].note_head(), r"\tweak color #blue")
    string = abjad.lilypond(staff)
    assert string == abjad.string.normalize(r"""
        \new Staff
        {
            <
                d''
                \tweak color #red
                fs''
            >8
            \tweak color #blue
            e'4
        }
        """)
    abjad.iterpitches.transpose_from_sounding_pitch(staff)
    string = abjad.lilypond(staff)
    assert string == abjad.string.normalize(r"""
        \new Staff
        {
            <
                d''
                \tweak color #red
                fs''
            >8
            \tweak color #blue
            e'4
        }
        """)


def test_transpose_from_sounding_pitch_unison():
    staff = abjad.Staff("cqs'8 <df' fs' gqf'>8 c''4")
    abjad.attach(abjad.Violin(), staff[0])
    abjad.tweak(staff[1].note_heads()[0], r"\tweak color #red")
    trill = abjad.StartTrillSpan(pitch=abjad.NamedPitch("ef'"))
    bundle = abjad.bundle(trill, r"- \tweak color #blue")
    abjad.attach(bundle, staff[0], tag=abjad.Tag("TRILL"))
    abjad.attach(abjad.StopTrillSpan(), staff[2])
    before = abjad.lilypond(staff, keep_tags=True)
    abjad.iterpitches.transpose_from_sounding_pitch(staff)
    assert abjad.lilypond(staff, keep_tags=True) == before


def test_transpose_from_sounding_pitch_instrument_change():
    staff = abjad.Staff("c'4 c'4 c'4")
    abjad.attach(abjad.Flute(), staff[0])
    abjad.attach(abjad.ClarinetInBFlat(), staff[1])
    abjad.attach(abjad.Flute(), staff[2])
    abjad.iterpitches.transpose_from_sounding_pitch(staff)
    assert [note.written_pitch() for note in staff] == [
        abjad.NamedPitch("c'"),
        abjad.NamedPitch("d'"),
        abjad.NamedPitch("c'"),
    ]


def test_transpose_from_written_pitch_01():
    voice = abjad.Voice("a'4 a'4 a'4 a'4")
    staff = abjad.Staff([voice])
    trill_pitch = abjad.NamedPitch("b'")
    start_trill_span = abjad.StartTrillSpan(pitch=trill_pitch)
    abjad.attach(start_trill_span, voice[1])
    stop_trill_span = abjad.StopTrillSpan()
    abjad.attach(stop_trill_span, voice[2])
    instrument = abjad.AltoSaxophone()
    abjad.attach(instrument, voice[0])
    abjad.iterpitches.transpose_from_written_pitch(voice)
    string = abjad.lilypond(staff)
    assert string == abjad.string.normalize(r"""
        \new Staff
        {
            \new Voice
            {
                c'4
                \pitchedTrill
                c'4
                \startTrillSpan d'
                c'4
                \stopTrillSpan
                c'4
            }
        }
        """)


def test_transpose_from_written_pitch_02():
    """
    REGRESSION #1577. Do not lose note-head tweaks on chords during transposition.
    """
    staff = abjad.Staff("<d'' fs''>8 e'4")
    abjad.attach(abjad.Violin(), staff[0])
    abjad.tweak(staff[0].note_heads()[1], r"\tweak color #red")
    abjad.tweak(staff[1].note_head(), r"\tweak color #blue")
    string = abjad.lilypond(staff)
    assert string == abjad.string.normalize(r"""
        \new Staff
        {
            <
                d''
                \tweak color #red
                fs''
            >8
            \tweak color #blue
            e'4
        }
        """)
    abjad.iterpitches.transpose_from_written_pitch(staff)
    string = abjad.lilypond(staff)
    assert string == abjad.string.normalize(r"""
        \new Staff
        {
            <
                d''
                \tweak color #red
                fs''
            >8
            \tweak color #blue
            e'4
        }
        """)


def test_in_instrument_range_violin():
    staff = abjad.Staff("gqf4 g4 g''''4 gqs''''4 <g g''''>4 <g gqs''''>4")
    violin = abjad.Violin()
    abjad.attach(violin, staff[0])
    results = [abjad.iterpitches.in_instrument_range(leaf, violin) for leaf in staff]
    assert results == [False, True, True, False, True, False]
    outside = [staff[0], staff[3], staff[5]]
    assert list(abjad.iterpitches.iterate_out_of_range(staff)) == outside
    assert abjad.wf.check_out_of_range_pitches(staff) == (outside, 6)


def test_in_instrument_range_instrument_change():
    staff = abjad.Staff("e4 e4 d4 <d e>4 <d e>4")
    abjad.attach(abjad.Violin(), staff[0])
    abjad.attach(abjad.ClarinetInBFlat(), staff[1])
    abjad.attach("sounding pitch", staff[4])
    outside = [staff[0], staff[2], staff[3]]
    assert list(abjad.iterpitches.iterate_out_of_range(staff)) == outside
    assert abjad.wf.check_out_of_range_pitches(staff) == (outside, 5)
