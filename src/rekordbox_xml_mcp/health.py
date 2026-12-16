"""Library health checks. Only checks that paths exist; never reads audio."""

from __future__ import annotations

import os
from collections import defaultdict

from .library import Library, normalise

LOSSLESS_HINTS = ("wav", "aiff", "aif", "flac", "alac")


def health_check(lib: Library, low_bitrate_kbps: int = 256, max_items: int = 50,
                 check_files: bool = True) -> dict:
    tracks = list(lib.tracks.values())
    missing_files = []
    if check_files:
        for t in tracks:
            p = t.path
            if p and not os.path.exists(p):
                missing_files.append({"track_id": t.track_id, "name": t.name, "artist": t.artist, "path": p})

    groups: dict[tuple[str, str], list] = defaultdict(list)
    for t in tracks:
        a, n = normalise(t.artist), normalise(t.name)
        if n:
            groups[(a, n)].append(t)
    duplicates = []
    for (a, n), ts in groups.items():
        if len(ts) < 2:
            continue
        by_fp: dict[tuple[int, int], list] = defaultdict(list)
        for t in ts:
            by_fp[(t.size, t.seconds)].append(t)
        confident = [g for g in by_fp.values() if len(g) > 1 and g[0].size > 0]
        duplicates.append({
            "artist": ts[0].artist, "title": ts[0].name,
            "track_ids": [t.track_id for t in ts],
            "confidence": "same_size_and_duration" if confident else "same_name_only",
        })
    duplicates.sort(key=lambda d: (d["confidence"] != "same_size_and_duration", d["artist"], d["title"]))

    no_bpm = [t.track_id for t in tracks if t.bpm <= 0]
    no_key = [t.track_id for t in tracks if not t.camelot]
    low_bitrate = [
        {"track_id": t.track_id, "name": t.name, "bitrate_kbps": t.bitrate}
        for t in tracks
        if 0 < t.bitrate < low_bitrate_kbps and not any(h in t.kind.lower() for h in LOSSLESS_HINTS)
    ]

    def cap(items):
        return {"count": len(items), "items": items[:max_items], "truncated": len(items) > max_items}

    return {
        "tracks_checked": len(tracks),
        "files_checked_on_disk": check_files,
        "missing_files": cap(missing_files),
        "duplicates": cap(duplicates),
        "missing_bpm": cap(no_bpm),
        "missing_key": cap(no_key),
        "low_bitrate": cap(low_bitrate),
    }
