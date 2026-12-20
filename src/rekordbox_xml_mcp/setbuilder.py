"""Deterministic greedy set suggestion with key and BPM rules."""

from __future__ import annotations

import re

from .keys import camelot, key_relation, key_score
from .library import Library, Track, normalise

DEFAULT_SECONDS = 300


_COPY_SUFFIX = re.compile(r"(\s*-\s*\d+|\s*\(\d+\))\s*$")


def song_key(artist: str, title: str) -> tuple[str, str]:
    """Identify a song across duplicate copies: a trailing -1, -2 or (1) is ignored."""
    return normalise(artist), normalise(_COPY_SUFFIX.sub("", title or ""))


def _tid(t: Track) -> tuple[int, str]:
    return (int(t.track_id) if t.track_id.isdigit() else 0, t.track_id)


def _candidates(lib: Library, phase: dict) -> list[Track]:
    pool = list(lib.tracks.values())
    pl = phase.get("playlist")
    if pl:
        node = lib.find_node(pl)
        if node is None or node.is_folder:
            raise KeyError(f"Phase {phase.get('name')!r}: no playlist at {pl!r}")
        ids = set(node.track_ids)
        pool = [t for t in pool if t.track_id in ids]
    genre = phase.get("genre")
    if genre:
        pool = [t for t in pool if genre.lower() in t.genre.lower()]
    lo, hi = phase.get("bpm_min"), phase.get("bpm_max")
    pool = [t for t in pool if t.bpm > 0
            and (lo is None or t.bpm >= lo) and (hi is None or t.bpm <= hi)]
    return sorted(pool, key=_tid)


def suggest_set(lib: Library, phases: list[dict], max_bpm_step: float = 4.0) -> dict:
    if not phases:
        raise ValueError("At least one phase is required.")
    used: set[str] = set()
    used_songs: set[tuple[str, str]] = set()
    out_phases = []
    prev: Track | None = None
    for ph in phases:
        name = ph.get("name") or f"phase {len(out_phases) + 1}"
        target = float(ph.get("minutes", 0)) * 60
        if target <= 0:
            raise ValueError(f"Phase {name!r} needs minutes > 0.")
        matching = _candidates(lib, ph)
        cands = [t for t in matching if t.track_id not in used
                 and song_key(t.artist, t.name) not in used_songs]
        lo = ph.get("bpm_min")
        hi = ph.get("bpm_max")
        picked = []
        elapsed = 0
        cur = prev
        first_in_phase = True
        while elapsed < target and cands:
            if first_in_phase:
                anchor = lo if lo is not None else (cur.bpm if cur else None)
                if anchor is None:
                    choice = cands[0]
                else:
                    choice = min(cands, key=lambda t: (abs(t.bpm - anchor), _tid(t)))
                reason = "phase start" if cur is None else f"hard cut: new phase {name!r}"
                if cur is not None and abs(choice.bpm - cur.bpm) <= max_bpm_step \
                        and key_relation(camelot(cur.key), camelot(choice.key)):
                    reason = f"phase change, still a clean mix ({_describe(cur, choice)})"
                first_in_phase = False
            else:
                ck = camelot(cur.key)
                ok = [t for t in cands if abs(t.bpm - cur.bpm) <= max_bpm_step
                      and (camelot(t.key) is None or ck is None or key_relation(ck, camelot(t.key)))]
                if ok:
                    if lo is not None and hi is not None and hi > lo:
                        # climb: aim for a BPM that rises from bpm_min to bpm_max over the phase
                        goal = lo + (hi - lo) * min(elapsed / target, 1.0)
                        choice = min(ok, key=lambda t: (round(abs(t.bpm - goal), 1),
                                                        -key_score(ck, camelot(t.key)), _tid(t)))
                    else:
                        choice = min(ok, key=lambda t: (-key_score(ck, camelot(t.key)),
                                                        abs(t.bpm - cur.bpm), _tid(t)))
                    reason = _describe(cur, choice)
                else:
                    choice = min(cands, key=lambda t: (abs(t.bpm - cur.bpm), _tid(t)))
                    reason = f"hard cut: no track within {max_bpm_step} BPM and a compatible key"
            used.add(choice.track_id)
            chosen_song = song_key(choice.artist, choice.name)
            used_songs.add(chosen_song)
            cands = [t for t in cands if t.track_id != choice.track_id
                     and song_key(t.artist, t.name) != chosen_song]
            secs = choice.seconds or DEFAULT_SECONDS
            elapsed += secs
            picked.append({**choice.to_dict(), "reason": reason,
                           "assumed_duration": not choice.seconds})
            cur = choice
        prev = cur if picked else prev
        out_phases.append({
            "name": name, "target_minutes": target / 60,
            "actual_minutes": round(elapsed / 60, 1), "tracks": picked,
            "short": elapsed < target,
            "shortfall_minutes": round(max(target - elapsed, 0) / 60, 1),
            "stopped_because": _why_short(elapsed < target, len(matching), len(picked)),
        })
    return {"max_bpm_step": max_bpm_step, "phases": out_phases}


def _why_short(short: bool, matching: int, picked: int) -> str | None:
    if not short:
        return None
    if matching == 0:
        return "No track in the library matches this phase's filters (BPM, genre, playlist)."
    if picked == 0:
        return (f"All {matching} matching tracks were already used in earlier phases "
                "or are copies of songs already played.")
    return (f"Ran out of tracks: {matching} matching, {picked} usable after skipping "
            "tracks and songs already used, and all were played.")


def _describe(a: Track, b: Track) -> str:
    rel = key_relation(camelot(a.key), camelot(b.key))
    diff = b.bpm - a.bpm
    key_txt = {"same": "same key", "neighbour_up": "key up one", "neighbour_down": "key down one",
               "relative": "relative major or minor", None: "key unknown"}[rel]
    return f"{key_txt} ({a.camelot or '?'} to {b.camelot or '?'}), BPM {diff:+.1f}"
