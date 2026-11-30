from fractions import Fraction

from midiflow.modifier import View
from midiflow.pattern import Note, Pattern


def test_view_reused_does_not_mutate_end_time():
    view = View()

    p1 = view(Pattern(duration=Fraction(1)))
    p2 = view(Pattern(duration=Fraction(2)))

    assert view.end_time is None
    assert p1.duration == Fraction(1)
    assert p2.duration == Fraction(2)


def test_view_respects_zero_end_time():
    note = Note(duration=Fraction(1, 4), note=60)
    pattern = Pattern(notes=[(Fraction(0), note)], duration=Fraction(2))

    zero_view = View(start_time=Fraction(0), end_time=Fraction(0))
    shifted_view = View(start_time=Fraction(-1, 2), end_time=Fraction(0))

    p_zero = zero_view(pattern)
    p_shifted = shifted_view(pattern)

    assert p_zero.duration == Fraction(0)
    assert p_shifted.duration == Fraction(1, 2)
    assert p_shifted.notes == [(Fraction(1, 2), note)]


def test_view_nonzero_start_and_default_end_preserves_none():
    note = Note(duration=Fraction(1, 4), note=64)
    pattern = Pattern(notes=[(Fraction(1, 2), note)], duration=Fraction(2))
    view = View(start_time=Fraction(1, 4))

    result = view(pattern)

    assert view.end_time is None
    assert result.duration == Fraction(7, 4)
    assert result.notes == [(Fraction(1, 4), note)]
