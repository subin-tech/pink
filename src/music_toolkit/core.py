"""Process audio input, transcribe notes, transpose pitches, and build MusicXML scores."""

import wave
from math import floor, isfinite
from typing import TypedDict
from xml.etree import ElementTree as ET


class Note(TypedDict):
    """A MIDI pitch and its start and end times in seconds."""

    pitch: int
    start: float
    end: float


def validate_notes(notes: list[Note]) -> None:
    """Validate MIDI pitches and note times in input order.

    Args:
        notes (list[Note]): Notes with MIDI pitches and times in seconds.

    Returns:
        None: All notes are valid, including when the list is empty.

    Raises:
        ValueError: If a pitch is outside 0 to 127, start is negative,
            or end is not greater than start. The message identifies the
            first invalid note by its zero-based index and the reason.

    Examples:
        >>> validate_notes([{'pitch': 60, 'start': 0.0, 'end': 0.5}])
        >>> validate_notes([{'pitch': 200, 'start': 0.0, 'end': 0.5}])
        Traceback (most recent call last):
            ...
        ValueError: notes[0]: pitch must be between 0 and 127 (got 200)

    Note:
        The input list and its note dictionaries are not modified.
        Pitches 0 and 127 and a start time of 0 are valid.
    """
    for index, note in enumerate(notes):
        if not 0 <= note['pitch'] <= 127:
            raise ValueError(
                f"notes[{index}]: pitch must be between 0 and 127 "
                f"(got {note['pitch']})"
            )
        if note['start'] < 0:
            raise ValueError(
                f"notes[{index}]: start must be non-negative (got {note['start']})"
            )
        if note['end'] <= note['start']:
            raise ValueError(
                f"notes[{index}]: end must be greater than start "
                f"(got end={note['end']}, start={note['start']})"
            )


def load_audio(path: str) -> tuple[list[float], int]:
    """Load a mono WAV recording and normalize audio samples to the range[-1,1].

    Args:
        path (str): Path to a mono WAV file longer than 0 and at most 30 seconds.

    Returns:
        tuple[list[float], int]: Audio samples between -1 and 1 and the sample rate in Hz.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file is not a supported mono WAV, contains no frames,
            contains incomplete audio data, or exceeds 30 seconds.

    Examples:
        >>> samples, sample_rate = load_audio("melody.wav")
        >>> sample_rate
        44100

    Note:
        The example assumes a suitable file with a 44100 Hz sample rate.
    """

    try:
        with wave.open(path, "rb") as audio:
            channels = audio.getnchannels()
            sample_rate = audio.getframerate()
            frames = audio.getnframes()
            sample_width = audio.getsampwidth()

            if channels != 1:
                raise ValueError("Audio must be mono")

            if frames == 0:
                raise ValueError("Audio must contain at least one frame")

            if sample_rate <= 0 or frames / sample_rate > 30:
                raise ValueError("Audio must be at most 30 seconds")

            if sample_width not in (1, 2, 3, 4):
                raise ValueError("Unsupported sample width")

            raw = audio.readframes(frames)
            if len(raw) != frames * channels * sample_width:
                raise ValueError("Truncated WAV audio data")

    except (wave.Error, EOFError) as exc:
        raise ValueError("Unsupported WAV file") from exc

    if sample_width == 1:
        samples = [(x - 128) / 128 for x in raw]
    else:
        scale = 1 << (8 * sample_width - 1)
        samples = [
            int.from_bytes(
                raw[i:i + sample_width],
                byteorder="little",
                signed=True
            ) / scale
            for i in range(0, len(raw), sample_width)
        ]

    return samples, sample_rate



def transcribe_notes(samples: list[float], sample_rate: int) -> list[Note]:
    """Estimate notes from a single-instrument recording.

    Args:
        samples (list[float]): Mono audio samples normalized between -1 and 1.
        sample_rate (int): Number of samples per second; must be positive.

    Returns:
        list[Note]: Estimated MIDI pitches and start and end times in seconds.

    Raises:
        ValueError: If samples are empty or the sample rate is not positive.
        ImportError: If the optional transcription dependencies are missing.

    Examples:
        >>> notes = transcribe_notes(samples, 44100)
        >>> notes[0]  # Example result; actual recognition varies.
        {'pitch': 60, 'start': 0.0, 'end': 0.5}

    Note:
        Uses Spotify's Basic Pitch model. Transcription can be inaccurate,
        especially for overlapping notes. Results are ordered by start time
        and then MIDI pitch. Silence returns an empty list. Detected notes
        shorter than 100 milliseconds are filtered out.
    """
    if not samples:
        raise ValueError("samples must not be empty")
    if sample_rate <= 0:
        raise ValueError("sample_rate must be positive")

    try:
        from ._transcription import estimate_notes
    except ModuleNotFoundError as exc:
        if exc.name not in {"numpy", "onnxruntime", "scipy"}:
            raise
        raise ImportError(
            "Install the transcription dependencies: pip install 'music_toolkit[transcription]'"
        ) from exc

    return estimate_notes(samples, sample_rate)


def transpose_notes(notes: list[Note], semitones: int) -> list[Note]:
    """Shift all MIDI pitches by the requested number of semitones.

    Args:
        notes (list[Note]): Notes with MIDI pitches and times in seconds.
        semitones (int): Signed number of semitones to move each pitch.

    Returns:
        list[Note]: New notes with shifted pitches and unchanged times.

    Raises:
        TypeError: If semitones is not an integer or is a boolean.
        ValueError: If a resulting MIDI pitch is outside the range 0 to 127.

    Examples:
        >>> transpose_notes([{'pitch': 60, 'start': 0.0, 'end': 0.5}], 2)
        [{'pitch': 62, 'start': 0.0, 'end': 0.5}]

    Note:
        The input list and its note dictionaries are not modified.
    """
    validate_semitones(semitones)
    transposed_notes: list[Note] = []
    for index, note in enumerate(notes):
        pitch = note["pitch"] + semitones
        if not 0 <= pitch <= 127:
            raise ValueError(
                f"notes[{index}]: transposed pitch must be between 0 and 127 "
                f"(got {pitch})"
            )
        transposed_note = note.copy()
        transposed_note["pitch"] = pitch
        transposed_notes.append(transposed_note)
    return transposed_notes


def summarize_transposition(
    original_notes: list[Note],
    transposed_notes: list[Note],
) -> list[tuple[int, int]]:
    """Pair each original MIDI pitch with its transposed pitch.

    Args:
        original_notes (list[Note]): Notes in their original order.
        transposed_notes (list[Note]): Corresponding notes in the same order.

    Returns:
        list[tuple[int, int]]: One (original pitch, transposed pitch) pair
            per note, in input order. Two empty lists yield an empty list.

    Raises:
        ValueError: If the two lists have different lengths.

    Examples:
        >>> original = [{'pitch': 60, 'start': 0.0, 'end': 0.5}]
        >>> changed = [{'pitch': 62, 'start': 0.0, 'end': 0.5}]
        >>> summarize_transposition(original, changed)
        [(60, 62)]

    Note:
        The input lists and their note dictionaries are not modified.
        Notes are paired by position; this function does not transpose or
        validate notes. Use validate_notes separately to check pitch and times.
    """
    if len(original_notes) != len(transposed_notes):
        raise ValueError("original_notes and transposed_notes must have the same length")
    return [
        (original['pitch'], transposed['pitch'])
        for original, transposed in zip(original_notes, transposed_notes)
    ]


def create_score(notes: list[Note], tempo: int = 120) -> str:
    """Create a MusicXML score from notes at a fixed tempo.

    Args:
        notes (list[Note]): MIDI pitches with start and end times in seconds.
        tempo (int): Tempo in beats per minute; must be positive. Defaults to 120.

    Returns:
        str: MusicXML document containing the converted notes.

    Raises:
        ValueError: If tempo is not positive or a note has invalid pitch or times.

    Examples:
        >>> score = create_score([{'pitch': 60, 'start': 0.0, 'end': 0.5}])
        >>> '<score-partwise' in score
        True

    Note:
        Times are rounded to the nearest eighth note, with ties rounded up.
        Each note lasts at least one eighth. The score uses one unmetered
        measure because the input has no time signature.
    """
    if tempo <= 0 or not isfinite(tempo):
        raise ValueError("tempo must be positive and finite")
    validate_notes(notes)

    # Group notes with the same quantized interval into chords.
    chords: dict[tuple[int, int], list[int]] = {}
    for index, note in enumerate(notes):
        if not isfinite(note["start"]) or not isfinite(note["end"]):
            raise ValueError(f"notes[{index}]: note times must be finite")
        start = floor(note["start"] * tempo / 30 + 0.5)
        end = max(start + 1, floor(note["end"] * tempo / 30 + 0.5))
        chords.setdefault((start, end), []).append(note["pitch"])

    score = ET.Element("score-partwise", version="4.0")
    part_list = ET.SubElement(score, "part-list")
    score_part = ET.SubElement(part_list, "score-part", id="P1")
    ET.SubElement(score_part, "part-name").text = "Music"
    part = ET.SubElement(score, "part", id="P1")
    measure = ET.SubElement(part, "measure", number="1")
    attributes = ET.SubElement(measure, "attributes")
    ET.SubElement(attributes, "divisions").text = "2"
    ET.SubElement(ET.SubElement(attributes, "time"), "senza-misura")
    ET.SubElement(measure, "sound", tempo=str(tempo))

    pitch_names = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
    cursor = 0
    voice_ends: list[int] = []
    for (start, end), pitches in sorted(chords.items()):
        # Overlapping intervals with different lengths need independent voices.
        voice = next((i for i, stop in enumerate(voice_ends) if stop <= start),
                     len(voice_ends))
        if voice == len(voice_ends):
            voice_ends.append(end)
        else:
            voice_ends[voice] = end
        if start != cursor:
            move = ET.SubElement(measure, "forward" if start > cursor else "backup")
            ET.SubElement(move, "duration").text = str(abs(start - cursor))
        for i, midi in enumerate(pitches):
            element = ET.SubElement(measure, "note")
            if i:
                ET.SubElement(element, "chord")
            pitch = ET.SubElement(element, "pitch")
            name = pitch_names[midi % 12]
            octave = midi // 12 - 1
            ET.SubElement(pitch, "step").text = name[0]
            # MusicXML octaves start at 0; encode MIDI octave -1 via alteration.
            alter = int(name.endswith("#")) + 12 * min(octave, 0)
            if alter:
                ET.SubElement(pitch, "alter").text = str(alter)
            ET.SubElement(pitch, "octave").text = str(max(0, octave))
            ET.SubElement(element, "duration").text = str(end - start)
            ET.SubElement(element, "voice").text = str(voice + 1)
        cursor = end
    return ET.tostring(score, encoding="unicode")


def save_score(score: str, path: str) -> str:
    """Save a MusicXML document to a new file.

    Args:
        score (str): MusicXML document to save.
        path (str): Destination path ending in .musicxml.

    Returns:
        str: Path of the saved MusicXML file.

    Raises:
        ValueError: If the destination does not end in .musicxml.
        FileExistsError: If the destination already exists.
        OSError: If the file cannot be written.

    Examples:
        >>> save_score(score, 'melody_transposed.musicxml')
        'melody_transposed.musicxml'

    Note:
        The file is created exclusively and written as UTF-8.
    """
    if not path.endswith(".musicxml"):
        raise ValueError("destination must end in .musicxml")
    with open(path, "x", encoding="utf-8", newline="") as destination:
        destination.write(score)
    return path



def validate_audio_input(duration: float, channels: int) -> bool:
    """Check whether audio meets the project's input requirements.

    Args:
        duration (float): Audio duration in seconds.
            Must be greater than 0 and at most 30.
        channels (int): Number of audio channels.
            Must be 1 (mono).

    Returns:
        bool: True if the audio meets the requirements,
            False otherwise.


    Examples:
        >>> validate_audio_input(20.0, 1)
        True
        >>> validate_audio_input(40.0, 1)
        False
        >>> validate_audio_input(20.0, 2)
        False
    """
    return 0 < duration <= 30 and channels == 1


def validate_semitones(semitones: int) -> None:
    """Validate the semitone shift value for note transposition.

    Args:
        semitones (int): Number of semitones to shift.
            Positive values raise the pitch, negative values lower it,
            and zero leaves the pitch unchanged.

    Returns:
        None: If semitones is a valid integer.

    Raises:
        TypeError: If semitones is not an integer or is a boolean.

    Examples:
        >>> validate_semitones(2)
        >>> validate_semitones(-3)
        >>> validate_semitones(0)

    Note:
        This function checks only the type of the semitone shift.
        Resulting MIDI pitch ranges are checked separately.
    """
    if isinstance(semitones, bool) or not isinstance(semitones, int):
        raise TypeError("semitones must be an integer")
