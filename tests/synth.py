"""Build tiny synthetic libraries for tests."""

import xml.etree.ElementTree as ET

from rekordbox_xml_mcp.library import load_xml


def make_lib(tmp_path, rows):
    root = ET.Element("DJ_PLAYLISTS", Version="1.0.0")
    coll = ET.SubElement(root, "COLLECTION", Entries=str(len(rows)))
    for i, (artist, name, bpm, key) in enumerate(rows, start=1):
        ET.SubElement(coll, "TRACK", TrackID=str(i), Name=name, Artist=artist, TotalTime="240",
                      AverageBpm=f"{bpm:.2f}", Tonality=key, Size=str(1000 + i), Genre="House")
    ET.SubElement(root, "PLAYLISTS")
    p = tmp_path / "lib.xml"
    ET.ElementTree(root).write(p)
    return load_xml(str(p))
