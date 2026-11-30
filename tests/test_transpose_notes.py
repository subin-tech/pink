import pytest

from music_toolkit import transpose_notes


@pytest.mark.parametrize(("shift", "expected_pitches"), [(2, [62, 127]), (-1, [59, 124]), (0, [60, 125])])
def test_shifts_only_pitches_without_mutating_input(shift, expected_pitches):
    notes = [
        {"pitch": 60, "start": 0.0, "end": 0.5},
        {"pitch": 125, "start": 0.25, "end": 1.0},
    ]
    original_notes = [note.copy() for note in notes]

    result = transpose_notes(notes, shift)

    assert result == [
        {**note, "pitch": pitch}
        for note, pitch in zip(original_notes, expected_pitches)
    ]
    assert notes == original_notes
    assert all(changed is not original for changed, original in zip(result, notes))


def test_accepts_lowest_midi_pitch_and_empty_notes():
    assert transpose_notes([{"pitch": 1, "start": 0.0, "end": 1.0}], -1) == [
        {"pitch": 0, "start": 0.0, "end": 1.0}
    ]
    assert transpose_notes([], 0) == []


@pytest.mark.parametrize(("pitch", "shift"), [(0, -1), (127, 1)])
def test_rejects_pitches_outside_midi_range(pitch, shift):
    notes = [
        {"pitch": 60, "start": 0.0, "end": 0.5},
        {"pitch": pitch, "start": 0.5, "end": 1.0},
    ]
    original_notes = [note.copy() for note in notes]
    with pytest.raises(ValueError, match=r"notes\[1\]: transposed pitch"):
        transpose_notes(notes, shift)
    assert notes == original_notes


def test_rejects_invalid_shift_even_for_empty_notes():
    with pytest.raises(TypeError, match="semitones must be an integer"):
        transpose_notes([], True)
