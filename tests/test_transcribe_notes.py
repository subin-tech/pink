from importlib.util import find_spec
from pathlib import Path
from struct import iter_unpack
import wave
from xml.etree import ElementTree

import pytest

from music_toolkit.core import (
    create_score,
    load_audio,
    save_score,
    transcribe_notes,
    transpose_notes,
    validate_notes,
)


requires_transcription = pytest.mark.skipif(
    any(find_spec(name) is None for name in ("numpy", "onnxruntime", "scipy")),
    reason="Install the transcription extra to run audio inference tests.",
)


# CC0 Meta Piano samples: individual C4, and a mix of C4, E4, G4.
# https://github.com/facebookincubator/Meta-open-sound/tree/main/systems/instruments/meta-piano
@requires_transcription
@pytest.mark.parametrize(
    ("filename", "expected_pitches"),
    [("piano-c4.wav", [60]), ("piano-c-major.wav", [60, 64, 67])],
)
def test_transcribe_notes_detects_piano_pitches(filename, expected_pitches):
    with wave.open(str(Path(__file__).with_name("fixtures") / filename)) as recording:
        sample_rate = recording.getframerate()
        pcm = recording.readframes(recording.getnframes())
    samples = [0.0] * (sample_rate // 4) + [
        value / 32768 for (value,) in iter_unpack("<h", pcm)
    ]

    notes = transcribe_notes(samples, sample_rate)

    validate_notes(notes)
    assert sorted(note["pitch"] for note in notes) == expected_pitches
    for note in notes:
        assert note["start"] == pytest.approx(0.25, abs=0.1)
        assert note["start"] < note["end"] <= len(samples) / sample_rate


@requires_transcription
def test_transcribe_notes_returns_empty_for_silence():
    assert transcribe_notes([0.0] * 22050, 22050) == []


@pytest.mark.parametrize(("samples", "sample_rate"), [([], 22050), ([0.0], 0), ([0.0], -1)])
def test_transcribe_notes_rejects_invalid_audio(samples, sample_rate):
    with pytest.raises(ValueError):
        transcribe_notes(samples, sample_rate)


@requires_transcription
def test_transpose_wav_and_save_musicxml(tmp_path):
    fixture = Path(__file__).with_name("fixtures") / "piano-c-major.wav"
    wav = tmp_path / fixture.name
    original_audio = fixture.read_bytes()
    wav.write_bytes(original_audio)
    output = tmp_path / "transposed.musicxml"

    samples, sample_rate = load_audio(str(wav))
    notes = transcribe_notes(samples, sample_rate)
    transposed = transpose_notes(notes, 2)
    saved_path = save_score(create_score(transposed), str(output))

    score = ElementTree.parse(output).getroot()
    pitches = {
        (pitch.findtext("step"), pitch.findtext("alter", "0"), pitch.findtext("octave"))
        for pitch in score.findall("./part/measure/note/pitch")
    }
    assert score.tag == "score-partwise"
    assert pitches == {("D", "0", "4"), ("F", "1", "4"), ("A", "0", "4")}
    assert Path(saved_path) == output
    assert wav.read_bytes() == original_audio
