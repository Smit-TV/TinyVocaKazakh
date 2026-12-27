"""Symbols and token layout of tiny-voca-ru, which these voices share.

Taken from tiny-voca-ru (https://github.com/yilbegan/tiny-voca-ru, Apache License 2.0), itself based on
tiny-voca (https://github.com/n4ze3m/tiny-voca, Apache License 2.0, Copyright 2026 Muhammed Nazeem).
Changed: only the parts needed for Kazakh are kept, joined into one file, and sentences may start with the
Kazakh capitals.
The order of the symbols is part of the trained models and must not change.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

PAD = "<pad>"
BOS = "<bos>"
EOS = "<eos>"
SP = "<sp>"
UNK = "<unk>"

SPECIALS: tuple[str, ...] = (PAD, BOS, EOS, SP, UNK)
PUNCTUATION: tuple[str, ...] = (",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…")

CONSONANTS: tuple[str, ...] = (
    # stops (hard / soft)
    "p",
    "pʲ",
    "b",
    "bʲ",
    "t",
    "tʲ",
    "d",
    "dʲ",
    "k",
    "kʲ",
    "ɡ",
    "ɡʲ",
    # fricatives (hard / soft)
    "f",
    "fʲ",
    "v",
    "vʲ",
    "s",
    "sʲ",
    "z",
    "zʲ",
    # ш ж (always hard), щ, х
    "ʂ",
    "ʐ",
    "ɕ",
    "x",
    "xʲ",
    # ц (always hard), ч (always soft)
    "ts",
    "tɕ",
    # sonorants
    "m",
    "mʲ",
    "n",
    "nʲ",
    "l",
    "lʲ",
    "r",
    "rʲ",
    "j",
)

# Full vowels plus reduced ɐ (first pretonic / word-initial) and ə (other unstressed а/о).
VOWELS: tuple[str, ...] = ("a", "o", "e", "i", "u", "ɨ", "ɐ", "ə")
PHONES: tuple[str, ...] = CONSONANTS + VOWELS
SYMBOLS: tuple[str, ...] = SPECIALS + PUNCTUATION + PHONES

SYMBOL_TO_ID: dict[str, int] = {symbol: index for index, symbol in enumerate(SYMBOLS)}
PHONE_SET: frozenset[str] = frozenset(PHONES)


Piece = tuple[bool, str | list[list[tuple[str, int]]]]

_SPACE = re.compile(r"[\s\ufeff]+")
_SENTENCE_END = re.compile(
    r"""(?:(?<=[.!?…])|(?<=[.!?…]["')\]»“]))\s+(?=["'(\[«„]?\+?[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ0-9])"""
)
_NOT_AN_END = re.compile(
    r"(?:(?i:\b(?:тыс|млн|млрд|руб|коп|долл|ул|пр|просп|пер|наб|пл|обл|кв|корп|стр|рис|табл|см|ср|"
    r"напр|проф|акад|доц|им|св|гр|тел|др|т\.\s?е|т\.\s?д|т\.\s?п|т\.\s?к|т\.\s?н|"
    r"г|д|п|т|ч|р|в|с|н))|\b[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ])\.$"
)
_CLAUSE_END = re.compile(r"(?<=[,;:—])\s+")
_TERMINAL_PUNCT: frozenset[str] = frozenset((".", "!", "?"))
_PAUSE_PUNCT: frozenset[str] = frozenset((",", ";", ":", "—"))
_PAUSE_OR_TERMINAL: frozenset[str] = _PAUSE_PUNCT | _TERMINAL_PUNCT



class NothingToPronounce(ValueError):
    """Raised when text contains no pronounceable words, numbers, or letters."""


@dataclass(frozen=True)
class PhoneSequence:
    """Encoded token sequence ready for ``TinyVoca`` or ONNX inference."""

    symbols: tuple[str, ...]
    ids: tuple[int, ...]
    stress: tuple[int, ...]
    unknown: tuple[str, ...]

    def __len__(self) -> int:
        return len(self.ids)


def tokenize(phrase_pieces: Sequence[Piece]) -> PhoneSequence:
    """Convert ``pieces()`` output into a ``PhoneSequence`` with ``<bos>``/``<sp>``/``<eos>``."""
    last_speech = -1
    for index, (is_punct, value) in enumerate(phrase_pieces):
        if not is_punct:
            assert not isinstance(value, str)
            if any(word for word in value):
                last_speech = index

    symbols: list[str] = [BOS]
    stress_levels: list[int] = [0]
    unknown: list[str] = []
    seen_speech = False

    def last_sig() -> str:
        for sym in reversed(symbols):
            if sym != '"':
                return sym
        return BOS

    def pop_trailing_pauses(only_comma: bool = False) -> None:
        target = (",",) if only_comma else _PAUSE_PUNCT
        while len(symbols) > 1 and symbols[-1] in target:
            symbols.pop()
            stress_levels.pop()

    for index, (is_punct, value) in enumerate(phrase_pieces):
        if is_punct:
            assert isinstance(value, str)
            speech_follows = index < last_speech
            if value == "'":
                continue
            if value in ("(", ")", "—"):
                if not (seen_speech and speech_follows) or last_sig() in _PAUSE_OR_TERMINAL:
                    continue
                token = ","
            elif value == "…":
                if speech_follows:
                    if not seen_speech or last_sig() in _PAUSE_OR_TERMINAL:
                        continue
                    token = ","
                else:
                    later_terminal = any(
                        p and v in ("!", "?") for p, v in phrase_pieces[index + 1 :]
                    )
                    if later_terminal:
                        continue
                    token = "."
            elif value in _TERMINAL_PUNCT and speech_follows:
                if not seen_speech or last_sig() in _PAUSE_OR_TERMINAL:
                    continue
                token = ","
            else:
                token = value

            if token in _PAUSE_PUNCT:
                if not seen_speech:
                    continue
                if token in (";", ":") and symbols[-1] == ",":
                    pop_trailing_pauses(only_comma=True)
                if last_sig() in _PAUSE_OR_TERMINAL:
                    continue
            elif token in _TERMINAL_PUNCT:
                pop_trailing_pauses(only_comma=False)
                if last_sig() in _TERMINAL_PUNCT:
                    continue
            if symbols[-1] != token:  # collapse repeated punctuation like "!!"
                symbols.append(token)
                stress_levels.append(0)
            continue
        assert not isinstance(value, str)
        for word in value:
            if not word:
                continue
            if symbols[-1] in PHONE_SET or symbols[-1] == UNK:
                symbols.append(SP)
                stress_levels.append(0)
            for phone, level in word:
                if phone not in PHONE_SET:
                    unknown.append(phone)
                    phone = UNK
                symbols.append(phone)
                stress_levels.append(level)
                seen_speech = True
    symbols.append(EOS)
    stress_levels.append(0)
    if not any(s in PHONE_SET or s == UNK for s in symbols):
        raise NothingToPronounce("the text has nothing to pronounce")
    return PhoneSequence(
        symbols=tuple(symbols),
        ids=tuple(SYMBOL_TO_ID[s] for s in symbols),
        stress=tuple(stress_levels),
        unknown=tuple(unknown),
    )


def split_sentences(text: str) -> list[str]:
    """Split text into sentences without breaking after abbreviations or initials."""
    parts: list[str] = []
    current = ""
    for piece in _SENTENCE_END.split(_SPACE.sub(" ", text).strip()):
        current = f"{current} {piece}" if current else piece
        if not _NOT_AN_END.search(current.replace("+", "")):
            parts.append(current)
            current = ""
    if current:
        parts.append(current)
    return [part for part in parts if any(char.isalnum() for char in part)]


def split_clause(text: str) -> list[str]:
    """Split an overly long sentence at clause punctuation, or in half by words."""
    clauses = _CLAUSE_END.split(text)
    if len(clauses) > 1:
        return clauses
    words = text.split(" ")
    if len(words) < 2:
        return []
    half = (len(words) + 1) // 2
    return [" ".join(words[:half]), " ".join(words[half:])]
