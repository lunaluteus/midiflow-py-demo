from fractions import Fraction

import pytest

from midiflow import Note, Pattern, Quantize


@pytest.mark.parametrize(
    ("start_time", "expected_time"),
    [
        (Fraction(1, 3), Fraction(3, 8)),
        (Fraction(-1, 3), Fraction(-3, 8)),
        (Fraction(3, 8), Fraction(3, 8)),
        (Fraction(1, 16), Fraction(0)),
        (Fraction(3, 16), Fraction(1, 4)),
    ],
)
def test_quantize_snaps_note_start_to_eighth_note_grid(start_time, expected_time):
    note = Note(note=60)
    pattern = Pattern(notes=[(start_time, note)], duration=Fraction(1))

    quantized = Quantize(denominator=8)(pattern)

    assert quantized.notes == [(expected_time, note)]
    assert quantized.duration == pattern.duration
    assert pattern.notes == [(start_time, note)]
