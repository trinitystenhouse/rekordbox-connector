"""MCP server (stdio). Works only with rekordbox XML exports.

Not affiliated with AlphaTheta or Pioneer DJ. Local only: no network access.
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from . import health, queries, setbuilder, writer
from .library import Library, load_xml

log = logging.getLogger("rekordbox_xml_mcp")

mcp = FastMCP("rekordbox-xml-mcp")

READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                            idempotentHint=True, openWorldHint=False)
# Creates new files only and never overwrites, so destructiveHint is false.
WRITE_NEW = ToolAnnotations(readOnlyHint=False, destructiveHint=False,
                            idempotentHint=False, openWorldHint=False)

_state: dict[str, Library] = {}


def _lib() -> Library:
    lib = _state.get("lib")
    if lib is None:
        raise ValueError("No library loaded. Call load_library with the path to a rekordbox XML export first.")
    return lib


@mcp.tool(annotations=READ_ONLY)
def load_library(xml_path: str) -> dict[str, Any]:
    """Parse a rekordbox XML export (read only) and cache it. Returns counts."""
    try:
        lib = load_xml(xml_path)
    except Exception as e:
        log.error("load_library failed for %s: %s", os.path.basename(str(xml_path)), type(e).__name__)
        raise
    _state["lib"] = lib
    return {"source": lib.source, "tracks": len(lib.tracks), "playlists": len(lib.playlists()),
            "tracks_with_cues": sum(1 for t in lib.tracks.values() if t.cue_count)}


@mcp.tool(annotations=READ_ONLY)
def library_summary() -> dict[str, Any]:
    """Track count, BPM and key fill, genres, formats, ratings and playlist count."""
    return queries.summary(_lib())


@mcp.tool(annotations=READ_ONLY)
def search_tracks(query: str | None = None, artist: str | None = None, genre: str | None = None,
                  bpm_min: float | None = None, bpm_max: float | None = None,
                  key: str | None = None, rating_min: int | None = None,
                  limit: int = 25) -> dict[str, Any]:
    """Search the loaded library. key accepts Camelot (8A) or musical (Am). rating_min is 0 to 5 stars."""
    return queries.search(_lib(), query, artist, genre, bpm_min, bpm_max, key, rating_min, limit)


@mcp.tool(annotations=READ_ONLY)
def get_track(track_id: str) -> dict[str, Any]:
    """All fields of one track, plus its cue and tempo marker counts (read only)."""
    return queries.get_track(_lib(), track_id)


@mcp.tool(annotations=READ_ONLY)
def list_playlists() -> dict[str, Any]:
    """The playlist and folder tree."""
    return queries.list_playlists(_lib())


@mcp.tool(annotations=READ_ONLY)
def get_playlist(path: str) -> dict[str, Any]:
    """Tracks of one playlist in order. path is slash separated, e.g. 'Folder/Playlist'."""
    return queries.get_playlist(_lib(), path)


@mcp.tool(annotations=READ_ONLY)
def compatible_tracks(track_id: str, bpm_tolerance: float = 4.0, key_rule: str = "camelot",
                      limit: int = 50) -> dict[str, Any]:
    """Tracks within the BPM tolerance whose key is the same, a Camelot neighbour or the relative."""
    return queries.compatible(_lib(), track_id, bpm_tolerance, key_rule, limit)


@mcp.tool(annotations=READ_ONLY)
def health_check(low_bitrate_kbps: int = 256, max_items: int = 50) -> dict[str, Any]:
    """Missing files (path check only), duplicates, missing BPM or key, and low bitrate lossy files."""
    return health.health_check(_lib(), low_bitrate_kbps, max_items)


@mcp.tool(annotations=READ_ONLY)
def suggest_set(phases: list[dict[str, Any]], max_bpm_step: float = 4.0) -> dict[str, Any]:
    """Deterministic greedy set. Each phase: name, minutes, optional bpm_min, bpm_max, genre, playlist."""
    return setbuilder.suggest_set(_lib(), phases, max_bpm_step)


@mcp.tool(annotations=WRITE_NEW)
def write_playlist_xml(name: str, track_ids: list[str], folder: str | None = None,
                       output_dir: str | None = None) -> dict[str, Any]:
    """Write a NEW import XML (playlist plus its tracks, no cues or beat grids). Never overwrites.

    Refuses unless REKORDBOX_XML_MCP_OUTPUT_DIR is set; output_dir, if given, must be inside it.
    Returns the new file path and the steps to import it into rekordbox.
    """
    try:
        return writer.write_playlist_xml(_lib(), name, track_ids, folder, output_dir)
    except Exception as e:
        log.error("write_playlist_xml failed: %s", type(e).__name__)
        raise


def setup_logging() -> None:
    """Log to stderr only (stdout carries the MCP protocol). WARNING by default, override with REKORDBOX_XML_MCP_LOG_LEVEL."""
    level = os.environ.get("REKORDBOX_XML_MCP_LOG_LEVEL", "WARNING").upper()
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    log.handlers[:] = [handler]
    log.setLevel(getattr(logging, level, logging.WARNING))
    log.propagate = False


def main() -> None:
    setup_logging()
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
