from contextlib import nullcontext
from fractions import Fraction
from types import SimpleNamespace

import midiflow as mf

config = mf.PlaybackConfig(tempo=500000, ppq=480)

pitches1 = [60, 65, 67, 70, 67, 65]
pitches2 = [62, 63, 62, 58]

pattern1 = mf.Pattern(notes=[
    (Fraction(i,8), mf.Note(note=pitch, duration="1/4", velocity=100)) for i, pitch in enumerate(pitches1)
], duration = Fraction(len(pitches1),8))
pattern2 = mf.Pattern(notes=[
    (Fraction(i,8), mf.Note(note=pitch, duration="1/4", velocity=100)) for i, pitch in enumerate(pitches2)
], duration = Fraction(len(pitches2),8))

pattern1112 = mf.Concat()(pattern1, pattern1, pattern1, pattern2)
pattern1112f = mf.Concat()(pattern1112, mf.Invert(pivot=60)(mf.Reverse()(pattern1112)))

timeline = mf.Timeline(canvas=[
    (0, 0, pattern1112f),
    ("11/4", 0, mf.ProgramChange(program=40))
])


def test_play_sends_notes_and_program_change(monkeypatch):
    messages = []
    output = SimpleNamespace(send=messages.append)
    monkeypatch.setattr("midiflow.timeline.open_output", lambda: nullcontext(output))

    # Keep the real playback iterator and shorten its waits.
    timeline.play(mf.PlaybackConfig(tempo=1, ppq=config.ppq))

    assert [msg.note for msg in messages if msg.type == "note_on"] == [
        note.note for _, note in pattern1112f.notes
    ]
    assert sum(msg.type == "note_off" for msg in messages) == len(pattern1112f.notes)
    assert (messages[0].type, messages[0].channel, messages[0].program) == ("program_change", 0, 0)
    assert [(msg.channel, msg.program) for msg in messages if msg.type == "program_change"] == [
        (0, 0),
        (0, 40),
    ]


if __name__ == "__main__":
    timeline.play(config)

"""
A5- D5_ F5=
  _   _   _
"""