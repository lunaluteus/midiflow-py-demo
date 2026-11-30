from fractions import Fraction
from mido import Message, MidiTrack

from midiflow.pattern import Note, Pattern


def test_from_track_standard_note_on_off_preserves_press_velocity_and_default_ppq():
    track = MidiTrack([
        Message('note_on', channel=0, note=60, velocity=96, time=0),
        Message('note_off', channel=0, note=60, velocity=12, time=480),
    ])

    pattern = Pattern.from_track(track)

    assert pattern.duration == Fraction(1, 4)
    assert pattern.notes == [(Fraction(0), Note(duration=Fraction(1, 4), note=60, velocity=96))]


def test_from_track_note_on_zero_velocity_acts_as_note_off():
    track = MidiTrack([
        Message('note_on', channel=0, note=64, velocity=80, time=240),
        Message('note_on', channel=0, note=64, velocity=0, time=480),
    ])

    pattern = Pattern.from_track(track, ppq=480)

    assert pattern.duration == Fraction(3, 8)
    assert pattern.notes == [(Fraction(1, 8), Note(duration=Fraction(1, 4), note=64, velocity=80))]


def test_from_track_multi_channel_overlapping_same_pitch():
    track = MidiTrack([
        Message('note_on', channel=0, note=60, velocity=70, time=0),
        Message('note_on', channel=1, note=60, velocity=110, time=240),
        Message('note_off', channel=0, note=60, velocity=0, time=240),
        Message('note_off', channel=1, note=60, velocity=0, time=480),
    ])

    pattern = Pattern.from_track(track, ppq=480)

    assert pattern.duration == Fraction(1, 2)
    assert pattern.notes == [
        (Fraction(0), Note(duration=Fraction(1, 4), note=60, velocity=70)),
        (Fraction(1, 8), Note(duration=Fraction(3, 8), note=60, velocity=110)),
    ]


def test_from_track_same_channel_overlapping_same_pitch_fifo():
    track = MidiTrack([
        Message('note_on', channel=2, note=62, velocity=65, time=0),
        Message('note_on', channel=2, note=62, velocity=105, time=240),
        Message('note_off', channel=2, note=62, velocity=0, time=240),
        Message('note_off', channel=2, note=62, velocity=0, time=480),
    ])

    pattern = Pattern.from_track(track, ppq=480)

    assert pattern.duration == Fraction(1, 2)
    assert pattern.notes == [
        (Fraction(0), Note(duration=Fraction(1, 4), note=62, velocity=65)),
        (Fraction(1, 8), Note(duration=Fraction(3, 8), note=62, velocity=105)),
    ]


def test_from_track_unclosed_note_resolves_to_track_end():
    track = MidiTrack([
        Message('note_on', channel=0, note=67, velocity=90, time=480),
        Message('control_change', channel=0, control=64, value=127, time=960),
    ])

    pattern = Pattern.from_track(track, ppq=480)

    assert pattern.duration == Fraction(3, 4)
    assert pattern.notes == [(Fraction(1, 4), Note(duration=Fraction(1, 2), note=67, velocity=90))]
