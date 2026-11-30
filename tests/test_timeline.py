from fractions import Fraction

from midiflow.pattern import Note, Pattern
from midiflow.timeline import PlaybackConfig, ProgramChange, Timeline


def test_to_track_preserves_nonzero_channel_on_note_events():
    pat = Pattern(notes=[(Fraction(0), Note(duration=Fraction(1, 4), note=60, velocity=90))])
    timeline = Timeline(canvas=[(Fraction(0), 3, pat)])

    track = timeline.to_track(PlaybackConfig())
    note_msgs = [msg for msg in track if msg.type in ('note_on', 'note_off')]

    assert [(msg.type, msg.channel) for msg in note_msgs] == [('note_on', 3), ('note_off', 3)]


def test_to_track_orders_note_off_then_program_change_then_note_on():
    pat_first = Pattern(notes=[(Fraction(0), Note(duration=Fraction(1, 4), note=60, velocity=80))])
    pat_second = Pattern(notes=[(Fraction(0), Note(duration=Fraction(1, 4), note=60, velocity=80))])
    timeline = Timeline(canvas=[
        (Fraction(1, 4), 0, pat_second),
        (Fraction(1, 4), 0, ProgramChange(program=40)),
        (Fraction(0), 0, pat_first),
    ])

    track = timeline.to_track(PlaybackConfig())
    msgs = [msg for msg in track if msg.type != 'set_tempo']

    assert [msg.type for msg in msgs] == ['note_on', 'note_off', 'program_change', 'note_on', 'note_off']
    assert [msg.time for msg in msgs] == [0, 480, 0, 0, 480]


def test_to_track_avoids_cumulative_tick_truncation_drift():
    p9 = Pattern(notes=[(Fraction(i, 9), Note(duration=Fraction(1, 9), note=60)) for i in range(9)])
    track_9 = Timeline(canvas=[(Fraction(0), 0, p9)]).to_track(PlaybackConfig(ppq=480))
    total_ticks_9 = sum(msg.time for msg in track_9 if msg.type in ('note_on', 'note_off'))
    assert total_ticks_9 == 1920

    p3 = Pattern(notes=[(Fraction(i, 12), Note(duration=Fraction(1, 12), note=62)) for i in range(3)])
    track_3 = Timeline(canvas=[(Fraction(0), 0, p3)]).to_track(PlaybackConfig(ppq=100))
    total_ticks_3 = sum(msg.time for msg in track_3 if msg.type in ('note_on', 'note_off'))
    assert total_ticks_3 == 100
