from fractions import Fraction

import pytest
from pydantic import ValidationError

from midiflow import Note, Pattern, ScaleVelocity


@pytest.mark.parametrize(("factor", "expected_velocity"), [(0.5, 31), (1e308, 127)])
def test_scale_velocity_clamps_before_converting_to_integer(factor, expected_velocity):
    start_time = Fraction(1, 8)
    pattern = Pattern(notes=[(0, Note(note=60, velocity=0)), (start_time, Note(note=64, velocity=63))])

    result = ScaleVelocity(factor=factor)(pattern)

    assert result.notes == [
        (0, Note(note=60, velocity=0)),
        (start_time, Note(note=64, velocity=expected_velocity)),
    ]
    assert result.duration == pattern.duration
    assert pattern.notes[1][1].velocity == 63


def test_scale_velocity_requires_a_finite_factor():
    with pytest.raises(ValidationError, match="finite"):
        ScaleVelocity(factor=float("inf"))
