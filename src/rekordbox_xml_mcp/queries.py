"""Read-only queries over a loaded Library."""

from __future__ import annotations

from collections import Counter

from .keys import camelot, camelot_str, key_relation
from .library import Library, Track

MAX_LIMIT = 200


def summary(lib: Library) -> dict:
    tracks = list(lib.tracks.values())
    n = len(tracks)

    def pct(count: int) -> float:
        return round(100 * count / n, 1) if n else 0.0

    with_bpm = sum(1 for t in tracks if t.bpm > 0)
    with_key = sum(1 for t in tracks if t.camelot)
    formats = Counter(t.kind or "unknown" for t in tracks)
    genres = Counter(t.genre or "(none)" for t in tracks)
    ratings = Counter(t.rating for t in tracks)
    stars = Counter()
    for r, c in ratings.items():
        stars[str(round(r / 51))] += c
    return {
        "source": lib.source,
        "tracks": n,
        "bpm_filled": with_bpm,
        "bpm_filled_percent": pct(with_bpm),
        "key_filled": with_key,
        "key_filled_percent": pct(with_key),
        "genres": dict(genres.most_common()),
        "formats": dict(formats.most_common()),
        "ratings_by_stars": dict(sorted(stars.items())),
        "tracks_with_cues": sum(1 for t in tracks if t.cue_count),
        "playlists": len(lib.playlists()),
    }


def search(
    lib: Library,
    query: str | None = None,
    artist: str | None = None,
    genre: str | None = None,
    bpm_min: float | None = None,
    bpm_max: float | None = None,
    key: str | None = None,
    rating_min: int | None = None,
    limit: int = 25,
) -> dict:
    limit = max(1, min(int(limit), MAX_LIMIT))
    want_key = camelot(key) if key else None
    if key and want_key is None:
        raise ValueError(f"Unrecognised key: {key!r}")
    q = query.lower() if query else None
    matches: list[Track] = []
    for t in lib.tracks.values():
        if q and q not in f"{t.name} {t.artist} {t.attrs.get('Album', '')} {t.attrs.get('Comments', '')}".lower():
            continue
        if artist and artist.lower() not in t.artist.lower():
            continue
        if genre and genre.lower() not in t.genre.lower():
            continue
        if bpm_min is not None and t.bpm < bpm_min:
            continue
        if bpm_max is not None and (t.bpm > bpm_max or t.bpm == 0):
            continue
        if want_key and camelot(t.key) != want_key:
            continue
        if rating_min is not None and t.rating < rating_min * 51:
            continue
        matches.append(t)
    return {
        "total_matches": len(matches),
        "returned": min(len(matches), limit),
        "tracks": [t.to_dict() for t in matches[:limit]],
    }


def get_track(lib: Library, track_id: str) -> dict:
    t = lib.tracks.get(str(track_id))
    if t is None:
        raise KeyError(f"No track with TrackID {track_id}")
    return t.to_dict(full=True)


def list_playlists(lib: Library) -> dict:
    def walk(node):
        if node.is_folder:
            return {"name": node.name, "type": "folder", "children": [walk(c) for c in node.children]}
        return {"name": node.name, "type": "playlist", "tracks": len(node.track_ids)}

    return {"tree": walk(lib.root)}


def get_playlist(lib: Library, path: str) -> dict:
    node = lib.find_node(path)
    if node is None:
        raise KeyError(f"No playlist or folder at {path!r}")
    if node.is_folder:
        return {"path": path, "type": "folder", "contents": [c.name for c in node.children]}
    items = []
    missing = []
    for pos, tid in enumerate(node.track_ids, start=1):
        t = lib.tracks.get(tid)
        if t is None:
            missing.append(tid)
        else:
            items.append({"position": pos, **t.to_dict()})
    return {"path": path, "type": "playlist",
            "entries": len(node.track_ids) + node.unresolved,
            "tracks": items, "ids_not_in_collection": missing,
            "locations_not_in_collection": node.unresolved}


def compatible(lib: Library, track_id: str, bpm_tolerance: float = 4.0,
               key_rule: str = "camelot", limit: int = 50) -> dict:
    if key_rule != "camelot":
        raise ValueError("Only key_rule 'camelot' is supported.")
    base = lib.tracks.get(str(track_id))
    if base is None:
        raise KeyError(f"No track with TrackID {track_id}")
    base_key = camelot(base.key)
    if base_key is None or base.bpm <= 0:
        return {"track": base.to_dict(), "compatible": [],
                "note": "Base track has no usable key or BPM."}
    out = []
    for t in lib.tracks.values():
        if t.track_id == base.track_id or t.bpm <= 0:
            continue
        rel = key_relation(base_key, camelot(t.key))
        diff = abs(t.bpm - base.bpm)
        if rel is None or diff > bpm_tolerance:
            continue
        out.append({**t.to_dict(), "relation": rel, "bpm_difference": round(diff, 2)})
    order = {"same": 0, "neighbour_up": 1, "neighbour_down": 1, "relative": 2}
    out.sort(key=lambda d: (order[d["relation"]], d["bpm_difference"], int(d["track_id"]) if d["track_id"].isdigit() else 0))
    return {"track": base.to_dict(), "bpm_tolerance": bpm_tolerance,
            "total": len(out), "compatible": out[: max(1, min(limit, MAX_LIMIT))]}


__all__ = ["summary", "search", "get_track", "list_playlists", "get_playlist", "compatible", "camelot_str"]
