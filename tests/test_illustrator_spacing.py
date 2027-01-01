import abjad


def test_components_spacing():
    file = abjad.illustrators.components([abjad.Note("c'4")])
    assert "proportionalNotationDuration = #1/24\n" in abjad.lilypond(file)


def test_pitch_class_segment_spacing():
    file = abjad.illustrate(abjad.PitchClassSegment([0, 4, 7]))
    assert "proportionalNotationDuration = #1/12\n" in abjad.lilypond(file)
