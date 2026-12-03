from fractions import Fraction
from io import BytesIO

from mido import MidiFile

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

    assert [msg.type for msg in msgs] == [
        'program_change', 'note_on', 'note_off', 'program_change', 'note_on', 'note_off',
    ]
    assert [msg.time for msg in msgs] == [0, 0, 480, 0, 0, 480]


def test_to_track_avoids_cumulative_tick_truncation_drift():
    p9 = Pattern(notes=[(Fraction(i, 9), Note(duration=Fraction(1, 9), note=60)) for i in range(9)])
    track_9 = Timeline(canvas=[(Fraction(0), 0, p9)]).to_track(PlaybackConfig(ppq=480))
    total_ticks_9 = sum(msg.time for msg in track_9 if msg.type in ('note_on', 'note_off'))
    assert total_ticks_9 == 1920

    p3 = Pattern(notes=[(Fraction(i, 12), Note(duration=Fraction(1, 12), note=62)) for i in range(3)])
    track_3 = Timeline(canvas=[(Fraction(0), 0, p3)]).to_track(PlaybackConfig(ppq=100))
    total_ticks_3 = sum(msg.time for msg in track_3 if msg.type in ('note_on', 'note_off'))
    assert total_ticks_3 == 100


def test_to_track_preserves_effective_programs_in_export_window():
    pattern = Pattern(notes=[(Fraction(0), Note(note=60))])
    timeline = Timeline(canvas=[
        (Fraction(1, 4), 2, ProgramChange(program=40)),
        (Fraction(0), 2, ProgramChange(program=10)),
        (Fraction(0), 3, ProgramChange(program=15)),
        (Fraction(1, 2), 2, pattern),
        (Fraction(1, 2), 3, ProgramChange(program=25)),
        (Fraction(3, 4), 3, ProgramChange(program=30)),
        (Fraction(1), 2, ProgramChange(program=50)),
        (Fraction(5, 4), 3, ProgramChange(program=60)),
    ])
    config = PlaybackConfig(start_time=Fraction(1, 2), end_time=Fraction(1))

    track = timeline.to_track(config)

    assert [
        (msg.channel, msg.program, msg.time)
        for msg in track
        if msg.type == 'program_change'
    ] == [(2, 40, 0), (3, 25, 0), (3, 30, 0)]
    assert [msg.type for msg in track] == [
        'set_tempo', 'program_change', 'program_change', 'note_on', 'note_off', 'program_change',
    ]


def test_to_file_uses_default_programs_until_an_explicit_change():
    pattern = Pattern(notes=[(Fraction(0), Note(note=60))])
    start = Fraction(1, 2)
    timeline = Timeline(canvas=[
        (start, 2, pattern),
        (start, 3, pattern),
        (start, 4, pattern),
        (Fraction(1, 4), 3, ProgramChange(program=17)),
        (Fraction(3, 4), 2, ProgramChange(program=40)),
    ])
    config = PlaybackConfig(start_time=start, default_programs={2: 7, 3: 9, 5: 11})
    data = BytesIO()
    timeline.to_file(config).save(file=data)
    data.seek(0)
    track = MidiFile(file=data).tracks[0]

    assert [(msg.channel, msg.program) for msg in track if msg.type == 'program_change'] == [
        (2, 7), (3, 17), (2, 40),
    ]
    assert [(msg.type, msg.time) for msg in track[:6]] == [
        ('set_tempo', 0), ('program_change', 0), ('program_change', 0),
        ('note_on', 0), ('note_on', 0), ('note_on', 0),
    ]


def test_to_track_omits_program_changes_from_empty_window():
    timeline = Timeline(canvas=[(Fraction(0), 2, ProgramChange(program=40))])
    config = PlaybackConfig(start_time=Fraction(1), end_time=Fraction(1))

    assert [msg.type for msg in timeline.to_track(config)] == ['set_tempo']


def test_to_track_omits_zero_duration_notes():
    pattern = Pattern(notes=[(Fraction(0), Note(note=60, duration=Fraction(0)))])
    timeline = Timeline(canvas=[(Fraction(0), 2, pattern)])

    assert [msg.type for msg in timeline.to_track(PlaybackConfig())] == ['set_tempo']


def test_to_track_keeps_muted_note_from_interrupting_same_pitch():
    pattern = Pattern(notes=[
        (Fraction(0), Note(note=60, duration=Fraction(1, 4))),
        (Fraction(1, 8), Note(note=60, velocity=0)),
    ])
    timeline = Timeline(canvas=[(Fraction(0), 2, pattern)])

    track = timeline.to_track(PlaybackConfig())

    assert [(msg.type, msg.time) for msg in track] == [
        ('set_tempo', 0), ('program_change', 0), ('note_on', 0), ('note_off', 480),
    ]


def test_to_track_keeps_positive_duration_when_both_events_round_to_same_tick():
    pattern = Pattern(notes=[(Fraction(0), Note(note=60, duration=Fraction(1, 10000)))])
    timeline = Timeline(canvas=[(Fraction(0), 2, pattern)])

    track = timeline.to_track(PlaybackConfig())

    assert [(msg.type, msg.time) for msg in track] == [
        ('set_tempo', 0), ('program_change', 0), ('note_on', 0), ('note_off', 0),
    ]
