"""Write a NEW rekordbox import XML containing playlists and the tracks they use.

Safety properties, all enforced here and covered by tests:
- Output goes to a new file in a configured output folder. Existing files are
  never opened for writing (exclusive create).
- The output never contains POSITION_MARK or TEMPO elements, so importing it
  carries no cue or beat grid data.
- Removable drives (/Volumes) are refused as an output location.
- Audio files are never touched.
"""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

from . import __version__
from .library import Library

ENV_OUTPUT_DIR = "REKORDBOX_XML_MCP_OUTPUT_DIR"
MAX_TRACKS = 5000

IMPORT_STEPS = [
    "Back up your rekordbox library first (File > Library > Backup Library).",
    "One time: Preferences > View > Layout > tick 'rekordbox xml'.",
    "One time: Preferences > Advanced > Database > rekordbox xml > Imported Library, choose the file written here.",
    "Open the 'rekordbox xml' node in the browser tree and reload it if it was already open.",
    "Right-click the playlist (or the folder, not the root) and choose Import Playlist.",
    "Check the track count. To re-import a changed playlist, delete the old copy in rekordbox first.",
    "Cue and beat grid behaviour on import is unverified. Test on a backup before relying on it.",
]


class WriteRefused(ValueError):
    """Raised when a write would break one of the safety rules."""


def resolve_output_dir(output_dir: str | None) -> Path:
    """The output folder is mandatory: ENV_OUTPUT_DIR must be set, and output_dir
    (if given) must lie inside it."""
    configured = (os.environ.get(ENV_OUTPUT_DIR) or "").strip()
    if not configured:
        raise WriteRefused(
            f"No output folder is configured, so nothing was written. Set {ENV_OUTPUT_DIR} to a "
            "folder of your choice in the MCP server's environment (the 'env' block of its config) "
            "and restart the server. Passing output_dir alone is not enough.")
    base = Path(configured).expanduser().resolve()
    target = Path(output_dir).expanduser().resolve() if output_dir else base
    for p in (base, target):
        parts = [x.lower() for x in p.parts]
        if len(parts) > 1 and parts[1] == "volumes":
            raise WriteRefused("Writing to removable drives (/Volumes) is refused.")
        if "pioneer" in parts:
            raise WriteRefused("Writing into a Pioneer or rekordbox application folder is refused.")
    if target != base and base not in target.parents:
        raise WriteRefused(f"output_dir must be inside the configured folder {base}.")
    return target


_BAD_XML_CHARS = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _slug(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")
    return (s or "playlist")[:60]


def write_playlist_xml(lib: Library, name: str, track_ids: list[str],
                       folder: str | None = None, output_dir: str | None = None) -> dict:
    name = (name or "").strip()
    if not name:
        raise WriteRefused("Playlist name is required.")
    folder_name = (folder or "").strip()
    if _BAD_XML_CHARS.search(name) or _BAD_XML_CHARS.search(folder_name):
        raise WriteRefused("Names may not contain control characters.")
    ids = [str(t) for t in track_ids]
    if not ids:
        raise WriteRefused("At least one track id is required.")
    if len(ids) > MAX_TRACKS:
        raise WriteRefused(f"At most {MAX_TRACKS} tracks per playlist.")
    unknown = [t for t in ids if t not in lib.tracks]
    if unknown:
        raise WriteRefused(f"Unknown track ids: {', '.join(unknown[:10])}")
    out_dir = resolve_output_dir(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    root = ET.Element("DJ_PLAYLISTS", Version="1.0.0")
    ET.SubElement(root, "PRODUCT", Name="rekordbox-xml-mcp", Version=__version__, Company="")
    coll = ET.SubElement(root, "COLLECTION")
    used: list[str] = []
    for tid in ids:
        if tid not in used:
            used.append(tid)
    for tid in used:
        # attributes only: children (TEMPO, POSITION_MARK) are deliberately dropped
        ET.SubElement(coll, "TRACK", dict(lib.tracks[tid].attrs))
    coll.set("Entries", str(len(used)))

    pls = ET.SubElement(root, "PLAYLISTS")
    top = ET.SubElement(pls, "NODE", Type="0", Name="ROOT", Count="1")
    parent = top
    if folder and folder.strip():
        parent = ET.SubElement(top, "NODE", Type="0", Name=folder.strip(), Count="1")
    node = ET.SubElement(parent, "NODE", Name=name, Type="1", KeyType="0", Entries=str(len(ids)))
    for tid in ids:
        ET.SubElement(node, "TRACK", Key=tid)
    ET.indent(root, space="  ")
    data = ET.tostring(root, encoding="UTF-8", xml_declaration=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = f"{_slug(name)}_{stamp}"
    path = None
    for n in range(0, 100):
        candidate = out_dir / (f"{base}.xml" if n == 0 else f"{base}_{n}.xml")
        try:
            with open(candidate, "xb") as fh:  # never overwrites
                fh.write(data)
            path = candidate
            break
        except FileExistsError:
            continue
    if path is None:
        raise WriteRefused("Could not find a free file name.")

    try:
        problem = _verify(path, ids)
    except Exception as exc:  # never leave an unreadable file behind
        problem = f"output did not re-parse ({exc})"
    if problem:
        path.unlink()  # remove only the file this call just created
        raise WriteRefused(f"Self-check failed, file removed: {problem}")
    return {"path": str(path), "tracks_in_playlist": len(ids), "collection_entries": len(used),
            "contains_cues_or_beat_grids": False, "import_steps": IMPORT_STEPS}


def _verify(path: Path, ids: list[str]) -> str | None:
    root = ET.parse(path).getroot()
    if root.find(".//POSITION_MARK") is not None or root.find(".//TEMPO") is not None:
        return "output contained POSITION_MARK or TEMPO"
    keys = [t.get("Key") for t in root.find("PLAYLISTS").iter("TRACK")]
    if keys != ids:
        return "playlist order or contents differ"
    have = {t.get("TrackID") for t in root.find("COLLECTION")}
    if not set(ids) <= have:
        return "playlist references tracks missing from COLLECTION"
    return None
