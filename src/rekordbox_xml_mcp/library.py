"""Read a rekordbox XML export into memory. Read only.

Only the documented XML export format is understood (DJ_PLAYLISTS with
COLLECTION and PLAYLISTS). The file is read once and never modified.
"""

from __future__ import annotations

import re
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

from .keys import camelot_str

MAX_XML_BYTES = 500 * 1024 * 1024

INT_FIELDS = ("Size", "TotalTime", "BitRate", "SampleRate", "Rating", "PlayCount", "Year")


class LibraryError(ValueError):
    """Raised for input the connector refuses to read."""


@dataclass
class Track:
    track_id: str
    attrs: dict[str, str]
    cue_count: int = 0
    tempo_count: int = 0

    @property
    def name(self) -> str:
        return self.attrs.get("Name", "")

    @property
    def artist(self) -> str:
        return self.attrs.get("Artist", "")

    @property
    def genre(self) -> str:
        return self.attrs.get("Genre", "")

    @property
    def bpm(self) -> float:
        try:
            return float(self.attrs.get("AverageBpm", "") or 0)
        except ValueError:
            return 0.0

    @property
    def key(self) -> str:
        return self.attrs.get("Tonality", "")

    @property
    def camelot(self) -> str | None:
        return camelot_str(self.key)

    @property
    def rating(self) -> int:
        return self._int("Rating")

    @property
    def seconds(self) -> int:
        return self._int("TotalTime")

    @property
    def bitrate(self) -> int:
        return self._int("BitRate")

    @property
    def size(self) -> int:
        return self._int("Size")

    @property
    def kind(self) -> str:
        return self.attrs.get("Kind", "")

    @property
    def path(self) -> str:
        return location_to_path(self.attrs.get("Location", ""))

    def _int(self, field_name: str) -> int:
        try:
            return int(float(self.attrs.get(field_name, "") or 0))
        except ValueError:
            return 0

    def to_dict(self, full: bool = False) -> dict:
        d = {
            "track_id": self.track_id,
            "name": self.name,
            "artist": self.artist,
            "genre": self.genre,
            "bpm": self.bpm or None,
            "key": self.key or None,
            "camelot": self.camelot,
            "rating": self.rating,
            "seconds": self.seconds or None,
        }
        if full:
            d["attributes"] = dict(self.attrs)
            d["path"] = self.path
            d["cue_count"] = self.cue_count
            d["tempo_marker_count"] = self.tempo_count
        return d


@dataclass
class Node:
    name: str
    is_folder: bool
    children: list["Node"] = field(default_factory=list)
    track_ids: list[str] = field(default_factory=list)
    unresolved: int = 0  # location-keyed entries that matched no collection track


@dataclass
class Library:
    source: str
    tracks: dict[str, Track]
    root: Node
    product: dict[str, str]

    def playlists(self) -> list[tuple[str, Node]]:
        out: list[tuple[str, Node]] = []

        def walk(node: Node, prefix: str) -> None:
            for child in node.children:
                p = f"{prefix}/{child.name}" if prefix else child.name
                if child.is_folder:
                    walk(child, p)
                else:
                    out.append((p, child))

        walk(self.root, "")
        return out

    def find_node(self, path: str) -> Node | None:
        parts = [p for p in path.strip("/").split("/") if p]
        if parts and parts[0].upper() == "ROOT":
            parts = parts[1:]
        node = self.root
        for part in parts:
            nxt = next((c for c in node.children if c.name == part), None)
            if nxt is None:
                return None
            node = nxt
        return node if parts else None


def location_to_path(location: str) -> str:
    """Turn a rekordbox Location URL into a local file path (no disk access)."""
    if not location:
        return ""
    if not location.lower().startswith("file:"):
        return unquote(location)
    rest = location[5:]
    if rest.startswith("//"):
        slash = rest.find("/", 2)
        rest = rest[slash:] if slash != -1 else ""
    path = unquote(rest)
    if re.match(r"^/[A-Za-z]:/", path):
        path = path[1:]
    return path


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load_xml(xml_path: str) -> Library:
    path = Path(xml_path).expanduser()
    if path.suffix.lower() != ".xml":
        raise LibraryError("Only .xml rekordbox exports are accepted.")
    resolved = path.resolve()
    lowered = [p.lower() for p in resolved.parts]
    if "pioneer" in lowered or resolved.name.lower().startswith("masterplaylists"):
        raise LibraryError(
            "Application support folders and rekordbox's internal playlist files are refused. "
            "Use a file made with File > Export Collection in xml format.")
    if not path.is_file():
        raise LibraryError(f"No such file: {path}")
    if path.stat().st_size > MAX_XML_BYTES:
        raise LibraryError("File is larger than the 500 MB limit.")
    data = path.read_bytes()
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise LibraryError("XML with a DOCTYPE or entity declaration is refused.")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise LibraryError(f"Not well-formed XML: {exc}") from exc
    if root.tag != "DJ_PLAYLISTS":
        raise LibraryError("Not a rekordbox XML export (root element is not DJ_PLAYLISTS).")
    coll = root.find("COLLECTION")
    if coll is None:
        raise LibraryError("Export has no COLLECTION element.")

    tracks: dict[str, Track] = {}
    for el in coll.findall("TRACK"):
        tid = el.get("TrackID")
        if not tid:
            continue
        tracks[tid] = Track(
            track_id=tid,
            attrs=dict(el.attrib),
            cue_count=len(el.findall("POSITION_MARK")),
            tempo_count=len(el.findall("TEMPO")),
        )

    by_location: dict[str, str] = {}
    for t in tracks.values():
        loc = t.attrs.get("Location", "")
        if loc:
            by_location.setdefault(loc, t.track_id)
            by_location.setdefault(location_to_path(loc), t.track_id)

    def build(el: ET.Element) -> Node:
        is_folder = el.get("Type") == "0"
        node = Node(name=el.get("Name", ""), is_folder=is_folder)
        by_loc = el.get("KeyType") == "1"
        for child in el:
            if child.tag == "NODE":
                node.children.append(build(child))
            elif child.tag == "TRACK" and child.get("Key"):
                key = child.get("Key", "")
                if by_loc:
                    tid = by_location.get(key) or by_location.get(location_to_path(key))
                    if tid is None:
                        node.unresolved += 1
                    else:
                        node.track_ids.append(tid)
                else:
                    node.track_ids.append(key)
        return node

    pl = root.find("PLAYLISTS")
    top = pl.find("NODE") if pl is not None else None
    if top is not None:
        tree = build(top)
        tree.is_folder = True
    else:
        tree = Node(name="ROOT", is_folder=True)
    product_el = root.find("PRODUCT")
    return Library(
        source=str(path),
        tracks=tracks,
        root=tree,
        product=dict(product_el.attrib) if product_el is not None else {},
    )
