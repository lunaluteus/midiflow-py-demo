from fractions import Fraction

from mido import MidiFile

from midiflow.pattern import Note, Pattern
from midiflow.timeline import PlaybackConfig, Timeline


def test_saved_midi_preserves_trailing_rest(tmp_path):
    pattern = Pattern(notes=[(0, Note(note=60))], duration=1)
    timeline = Timeline(canvas=[(0, 2, pattern)])
    path = str(tmp_path / "with-rest.mid")

    timeline.save(path, PlaybackConfig())

    track = MidiFile(path).tracks[0]
    assert (track[-1].type, track[-1].time) == ("end_of_track", 1440)
    imported = Pattern.from_filepath(path)
    assert imported.notes == pattern.notes
    assert imported.duration == pattern.duration


def test_silent_pattern_duration_respects_export_window(tmp_path):
    timeline = Timeline(canvas=[(0, 2, Pattern(duration=1))])
    config = PlaybackConfig(start_time=Fraction(1, 4), end_time=Fraction(3, 4))
    path = str(tmp_path / "silent.mid")

    timeline.save(path, config)

    assert Pattern.from_filepath(path).duration == Fraction(1, 2)


def test_silent_pattern_outside_window_does_not_extend_file():
    timeline = Timeline(canvas=[(1, 2, Pattern(duration=1))])
    config = PlaybackConfig(end_time=Fraction(1, 2))

    assert timeline.to_file(config).length == 0


def test_note_can_extend_past_pattern_and_export_window(tmp_path):
    pattern = Pattern(notes=[(0, Note(note=60, duration=Fraction(3, 4)))], duration=Fraction(1, 3))
    timeline = Timeline(canvas=[(0, 2, pattern)])
    config = PlaybackConfig(end_time=Fraction(1, 2))
    path = str(tmp_path / "sustained.mid")

    timeline.save(path, config)

    imported = Pattern.from_filepath(path)
    assert imported.notes == pattern.notes
    assert imported.duration == Fraction(3, 4)
