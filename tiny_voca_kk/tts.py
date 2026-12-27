"""Speech from Kazakh text with ONNX Runtime. No PyTorch, no internet."""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np
import onnxruntime as ort

from .text import LETTER_NAMES, finish, phonemize
from .tokens import NothingToPronounce, split_clause, split_sentences

VOICES = {"raya": 0, "iseke": 1}  # woman, man
PAUSE = 0.2  # seconds between sentences
PEAK = 0.95


class KazakhVoice:
    """One of the two models: "standard" (one file, smallest) or "hd" (a second network makes the sound).

    >>> KazakhVoice("models/hd").save("Сәлеметсіз бе!", "hello.wav", voice="raya")
    """

    def __init__(self, folder: str | Path, threads: int = 0) -> None:
        folder = Path(folder)
        self.config = json.loads((folder / "model.json").read_text(encoding="utf-8"))
        self.sample_rate: int = self.config["sample_rate"]
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        load = lambda name: ort.InferenceSession(str(folder / name), options, providers=["CPUExecutionProvider"])
        self._model = load("model.onnx")
        self._decoder = load("decoder.onnx") if (folder / "decoder.onnx").exists() else None

    def _say(self, sentence: str, voice: int, speed: float, pitch: float, liveliness: float) -> list[np.ndarray]:
        try:
            phones = phonemize(finish(sentence))
        except NothingToPronounce:
            return []
        if len(phones) <= self.config["max_tokens"]:
            out, durations = self._model.run(None, {
                "tokens": np.array([phones.ids], np.int64),
                "stress": np.array([phones.stress], np.int64),
                "voice": np.array([voice], np.int64),
                "speed": np.array([speed], np.float32),
                "pitch_shift": np.array([pitch * np.log(2) / 12], np.float32),
                "pitch_range": np.array([liveliness], np.float32),
            })
            if int(durations.sum()) <= self.config["max_frames"]:
                if self._decoder is not None:
                    out = self._decoder.run(None, {"frames": out, "start": np.zeros(1, np.int64)})[0]
                return [np.asarray(out, np.float32).reshape(-1)]
        parts = split_clause(sentence)
        if not parts:
            raise ValueError(f"one word is too long to speak: {sentence[:40]!r}")
        return [sound for part in parts for sound in self._say(part, voice, speed, pitch, liveliness)]

    def speak(self, text: str, voice: str = "raya", speed: float = 1.0, pitch: float = 0.0,
              liveliness: float = 1.0) -> np.ndarray:
        """Sound of `text` as float32 at `sample_rate`. speed 0.25 to 4; pitch in semitones;
        liveliness 0 (flat) to 3 is how far the melody moves."""
        if voice not in VOICES:
            raise ValueError(f"unknown voice {voice!r}: choose from {', '.join(VOICES)}")
        if not 0.25 <= speed <= 4 or not 0 <= liveliness <= 3 or not np.isfinite(pitch):
            raise ValueError("speed must be 0.25 to 4 and liveliness 0 to 3")
        text = LETTER_NAMES.get(text.strip().rstrip(".)").lower(), text)
        sounds: list[np.ndarray] = []
        for sentence in split_sentences(text):
            said = self._say(sentence, VOICES[voice], speed, pitch, liveliness)
            if said and sounds:
                sounds.append(np.zeros(int(PAUSE / speed * self.sample_rate), np.float32))
            sounds += said
        if not sounds:
            raise NothingToPronounce("the text has nothing to pronounce")
        audio = np.concatenate(sounds)
        return audio * min(1.0, PEAK / max(float(np.abs(audio).max()), 1e-9))

    def save(self, text: str, path: str | Path, **settings) -> float:
        """Write `text` as a 16-bit WAV file; returns its length in seconds."""
        audio = self.speak(text, **settings)
        with wave.open(str(path), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(self.sample_rate)
            file.writeframes((audio * 32767).round().astype("<i2").tobytes())
        return len(audio) / self.sample_rate
