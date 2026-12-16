"""Musical key to Camelot conversion and harmonic compatibility.

rekordbox writes the Tonality attribute as a musical key such as "Am", "F#m"
or "Db". Some libraries already hold Camelot codes such as "8A". Both are
accepted here.
"""

from __future__ import annotations

import re

_NOTE_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_CAMELOT_RE = re.compile(r"^(1[0-2]|[1-9])([ABab])$")
_NOTE_RE = re.compile(r"^([A-Ga-g])([#b♯♭]?)\s*(m|min|minor|maj|major|M)?$")

Camelot = tuple[int, str]


def _major_number(pitch_class: int) -> int:
    return ((pitch_class * 7) % 12 + 7) % 12 + 1


def camelot(tonality: str | None) -> Camelot | None:
    """Return (number, letter) for a key string, or None if unknown."""
    if not tonality:
        return None
    text = tonality.strip()
    m = _CAMELOT_RE.match(text)
    if m:
        return int(m.group(1)), m.group(2).upper()
    m = _NOTE_RE.match(text)
    if not m:
        return None
    note, accidental, mode = m.groups()
    pc = _NOTE_PC[note.upper()]
    if accidental in ("#", "♯"):
        pc += 1
    elif accidental in ("b", "♭"):
        pc -= 1
    pc %= 12
    minor = mode in ("m", "min", "minor")
    if minor:
        return _major_number((pc + 3) % 12), "A"
    return _major_number(pc), "B"


def camelot_str(tonality: str | None) -> str | None:
    c = camelot(tonality)
    return f"{c[0]}{c[1]}" if c else None


def key_relation(a: Camelot | None, b: Camelot | None) -> str | None:
    """Name the harmonic relation of b to a, or None if not compatible."""
    if a is None or b is None:
        return None
    if a == b:
        return "same"
    if a[0] == b[0]:
        return "relative"
    step = (b[0] - a[0]) % 12
    if a[1] == b[1] and step in (1, 11):
        return "neighbour_up" if step == 1 else "neighbour_down"
    return None


def key_score(a: Camelot | None, b: Camelot | None) -> int:
    """Higher is better. Same 3, neighbour or relative 2, unknown 1, clash 0."""
    if a is None or b is None:
        return 1
    rel = key_relation(a, b)
    if rel == "same":
        return 3
    if rel is not None:
        return 2
    return 0
