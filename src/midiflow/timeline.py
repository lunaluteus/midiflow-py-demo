from fractions import Fraction
from typing import Annotated
from pydantic import BaseModel, Field
from mido import MidiFile, MidiTrack, Message, MetaMessage, open_output

from .pattern import Pattern

class ProgramChange(BaseModel):
    """MIDI program change (instrument selection)."""
    program: Annotated[int, Field(default=0, ge=0, le=127)]

class PlaybackConfig(BaseModel):
    tempo: Annotated[int, Field(default=500000, gt=0, description="Microseconds per quarter note")]
    ppq: Annotated[int, Field(default=480, gt=0, description="Pulses (ticks) per quarter note")]
    start_time : Annotated[Fraction, Field(default=Fraction(0), ge=0, description="Start time in quarter notes")]
    end_time : Annotated[Fraction | None, Field(default=None, ge=0, description="End time in quarter notes")]
    default_programs: Annotated[dict[int, int],
                                Field(default_factory=lambda: {channel : 0 for channel in range(16)},
                                      description="Initial programs for channels with notes, unless overridden by the timeline")]

class Timeline(BaseModel):
    """Timeline for rendering and playing back MIDI patterns.
    
    The canvas maps (start_time, channel) to Pattern or ProgramChange objects.
    """
    canvas: Annotated[list[tuple[Fraction, int, Pattern | ProgramChange]], Field(default_factory=list)]
    
    def to_track(self, config : PlaybackConfig) -> MidiTrack:
        """Render the timeline into a single `mido.MidiTrack`."""
        events : list[tuple[Fraction, int, Message]] = []
        initial_programs: dict[int, tuple[Fraction, int]] = {}
        note_channels: set[int] = set()
        for time, channel, item in self.canvas:
            if isinstance(item, Pattern):
                for start_time, note in item.notes:
                    if note.duration == 0 or note.velocity == 0:
                        continue
                    if time + start_time >= config.start_time and (config.end_time is None or time + start_time < config.end_time):
                        note_channels.add(channel)
                        events.append((time + start_time, channel,
                                       Message('note_on', note=note.note, velocity=note.velocity, channel=channel)))
                        events.append((time + start_time + note.duration, channel,
                                       Message('note_off', note=note.note, velocity=note.velocity, channel=channel)))
            elif isinstance(item, ProgramChange):
                if config.end_time is not None and time >= config.end_time:
                    continue
                if time <= config.start_time:
                    previous = initial_programs.get(channel)
                    if previous is None or time >= previous[0]:
                        initial_programs[channel] = (time, item.program)
                else:
                    events.append((time, channel, Message('program_change', program=item.program, channel=channel)))

        if config.end_time is None or config.start_time < config.end_time:
            programs = {
                channel: program
                for channel, program in config.default_programs.items()
                if channel in note_channels
            }
            programs.update((channel, program) for channel, (_, program) in initial_programs.items())
            for channel, program in programs.items():
                events.append((config.start_time, channel, Message('program_change', program=program, channel=channel)))

        event_priority = {'note_off': 0, 'program_change': 1, 'note_on': 2}
        events = sorted(events, key=lambda e: (e[0], event_priority.get(e[2].type, 3), e[1]))
        track = MidiTrack()
        track.append(MetaMessage('set_tempo', tempo=config.tempo, time=0))
        current_tick = 0
        for time, channel, msg in events:
            target_tick = round((time - config.start_time) * config.ppq * 4)
            msg.time = max(0, target_tick - current_tick)
            track.append(msg)
            current_tick += msg.time
        return track

    def to_file(self, config : PlaybackConfig) -> MidiFile:
        """Render the timeline into a `mido.MidiFile`."""
        file = MidiFile(ticks_per_beat=config.ppq)
        track = self.to_track(config)
        pattern_end = config.start_time
        for start_time, _, item in self.canvas:
            if not isinstance(item, Pattern) or item.duration <= 0:
                continue
            if config.end_time is not None and start_time >= config.end_time:
                continue
            pattern_end = max(pattern_end, start_time + item.duration)
        if config.end_time is not None:
            pattern_end = min(pattern_end, config.end_time)

        end_tick = round((pattern_end - config.start_time) * config.ppq * 4)
        trailing_ticks = end_tick - sum(msg.time for msg in track)
        if trailing_ticks > 0:
            track.append(MetaMessage('end_of_track', time=trailing_ticks))
        file.tracks.append(track)
        return file

    def save(self, filename : str, config : PlaybackConfig) -> None:
        """Save the rendered timeline to a MIDI file."""
        file = self.to_file(config)
        file.save(filename)
    
    def play(self, config : PlaybackConfig) -> None:
        """Play back the timeline."""
        file = self.to_file(config)
        with open_output() as op:
            for msg in file.play():
                op.send(msg)