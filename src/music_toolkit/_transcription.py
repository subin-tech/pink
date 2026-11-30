"""Run Spotify's Basic Pitch ONNX model and decode note events."""

from functools import lru_cache
from math import gcd
from pathlib import Path

import numpy as np
from onnxruntime import InferenceSession, SessionOptions
from scipy.signal import find_peaks, resample_poly

from .core import Note

MODEL_SAMPLE_RATE = 22_050
FRAME_HOP = 256
WINDOW_SAMPLES = 43_844
OVERLAP_FRAMES = 30
WINDOW_HOP = WINDOW_SAMPLES - OVERLAP_FRAMES * FRAME_HOP
FIRST_MIDI_PITCH = 21


@lru_cache(maxsize=1)
def _model_session() -> InferenceSession:
    # Unmodified ICASSP 2022 model distributed with Spotify Basic Pitch v0.4.0.
    model_path = Path(__file__).with_name("models") / "basic_pitch.onnx"
    options = SessionOptions()
    options.intra_op_num_threads = 1
    return InferenceSession(
        str(model_path), sess_options=options, providers=["CPUExecutionProvider"]
    )


def _decode_notes(frames, onsets, timestamps, duration: float) -> list[Note]:
    notes: list[Note] = []
    end_times = np.append(timestamps, duration)
    for pitch_index, (frame_scores, onset_scores) in enumerate(zip(frames.T, onsets.T)):
        onset_peaks, _ = find_peaks(np.pad(onset_scores, 1), height=0.5, distance=6)
        starts = onset_peaks - 1
        stops = [*starts[1:], len(timestamps)]
        for start, stop in zip(starts, stops):
            scores = frame_scores[start:stop]
            # Bridge brief dips in confidence before ending a note.
            quiet_runs = np.flatnonzero(
                np.convolve(scores < 0.3, np.ones(5, dtype=int), mode="valid") == 5
            )
            if quiet_runs.size:
                stop = start + quiet_runs[0]

            start_time = float(timestamps[start])
            end_time = float(end_times[stop])
            if end_time - start_time >= 0.10 and frame_scores[start:stop].max() >= 0.5:
                notes.append(
                    {"pitch": FIRST_MIDI_PITCH + pitch_index, "start": start_time, "end": end_time}
                )
    return sorted(notes, key=lambda note: (note["start"], note["pitch"]))


def estimate_notes(samples: list[float], sample_rate: int) -> list[Note]:
    duration = len(samples) / sample_rate
    audio = np.asarray(samples, dtype=np.float32)
    if sample_rate != MODEL_SAMPLE_RATE:
        divisor = gcd(sample_rate, MODEL_SAMPLE_RATE)
        audio = resample_poly(audio, MODEL_SAMPLE_RATE // divisor, sample_rate // divisor)

    # Retain the center frames of overlapping windows to avoid window-edge artifacts.
    margin_frames = OVERLAP_FRAMES // 2
    margin_samples = margin_frames * FRAME_HOP
    starts = range(0, len(audio), WINDOW_HOP)
    right_pad = starts[-1] + WINDOW_SAMPLES - margin_samples - len(audio)
    padded = np.pad(audio, (margin_samples, right_pad))
    windows = np.stack([padded[start:start + WINDOW_SAMPLES] for start in starts])
    frames, onsets = _model_session().run(
        ["StatefulPartitionedCall:1", "StatefulPartitionedCall:2"],
        {"serving_default_input_2:0": windows[..., None]},
    )

    frames = frames[:, margin_frames:-margin_frames, :]
    onsets = onsets[:, margin_frames:-margin_frames, :]
    frame_offsets = np.arange(frames.shape[1]) * FRAME_HOP
    timestamps = ((np.asarray(starts)[:, None] + frame_offsets) / MODEL_SAMPLE_RATE).ravel()
    in_recording = timestamps < duration
    return _decode_notes(
        frames.reshape(-1, frames.shape[-1])[in_recording],
        onsets.reshape(-1, onsets.shape[-1])[in_recording],
        timestamps[in_recording],
        duration,
    )
