"""Tiny Voca Kazakh: two small Kazakh voices, Raya and Iseke, that run on an ordinary processor."""

from .text import phonemize, transcribe
from .tokens import NothingToPronounce
from .tts import VOICES, KazakhVoice

__all__ = ["VOICES", "KazakhVoice", "NothingToPronounce", "phonemize", "transcribe"]
