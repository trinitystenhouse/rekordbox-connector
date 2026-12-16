"""Generate the synthetic fixture library. All names and paths are invented."""

from __future__ import annotations

import random
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ARTISTS = ["Nova Quill", "Kettle Moss", "Ada Fenwick", "Orrin Vale", "Pale Harbour",
           "Juno Thorne", "Mica Lowe", "Sable Reed"]
WORDS = ["Lantern", "Static", "Harbour", "Velvet", "Orbit", "Copper", "Drift",
         "Mirror", "Tidal", "Paper", "Signal", "Ember", "Hollow", "Glass"]
GENRES = ["House", "Techno", "Disco", "Breaks"]
KEYS = ["Am", "Em", "Bm", "F#m", "C", "G", "D", "Dm", "Cm", "Fm", "Bb", "F"]
MUSIC_ROOT = "/synthetic/music"


def build(root_dir: str = MUSIC_ROOT) -> ET.ElementTree:
    rng = random.Random(1234)
    root = ET.Element("DJ_PLAYLISTS", Version="1.0.0")
    ET.SubElement(root, "PRODUCT", Name="rekordbox", Version="6.0.0", Company="AlphaTheta")
    coll = ET.SubElement(root, "COLLECTION")
    for i in range(1, 51):
        artist = ARTISTS[i % len(ARTISTS)]
        title = f"{WORDS[i % len(WORDS)]} {WORDS[(i * 3) % len(WORDS)]}"
        fmt = "mp3" if i % 5 else "wav"
        attrs = {
            "TrackID": str(i), "Name": title, "Artist": artist,
            "Album": f"Synthetic Album {i % 6}", "Genre": GENRES[i % len(GENRES)],
            "Kind": "MP3 File" if fmt == "mp3" else "WAV File",
            "Size": str(7_000_000 + i * 1000), "TotalTime": str(300 + (i % 7) * 30),
            "Year": str(2010 + i % 12), "AverageBpm": f"{118 + (i * 7) % 24:.2f}",
            "BitRate": "320" if fmt == "mp3" else "0",
            "SampleRate": "44100", "Rating": str((i % 6) * 51),
            "Location": f"file://localhost{root_dir}/{artist.replace(' ', '_')}/{i:02d}_{title.replace(' ', '_')}.{fmt}",
            "Tonality": KEYS[i % len(KEYS)],
        }
        if i == 7:
            attrs["AverageBpm"] = "0.00"
        if i == 8:
            attrs["Tonality"] = ""
        if i in (9, 10):
            attrs["BitRate"] = "128"
        if i == 11:  # duplicate of track 12 (same name and artist, same size and time)
            pass
        t = ET.SubElement(coll, "TRACK", attrs)
        if i % 3 == 0:
            ET.SubElement(t, "TEMPO", Inizio="0.025", Bpm=attrs["AverageBpm"], Metro="4/4", Battito="1")
            ET.SubElement(t, "POSITION_MARK", Name="", Type="0", Start="1.5", Num="0")
            ET.SubElement(t, "POSITION_MARK", Name="Drop", Type="0", Start="62.1", Num="1")
    # make track 12 an exact duplicate of 11, and 14 a same-name different-file duplicate
    tracks = {t.get("TrackID"): t for t in coll}
    for k in ("Name", "Artist", "Size", "TotalTime"):
        tracks["12"].set(k, tracks["11"].get(k))
    tracks["14"].set("Name", tracks["13"].get("Name"))
    tracks["14"].set("Artist", tracks["13"].get("Artist"))
    coll.set("Entries", "50")

    pl = ET.SubElement(root, "PLAYLISTS")
    top = ET.SubElement(pl, "NODE", Type="0", Name="ROOT", Count="2")
    folder = ET.SubElement(top, "NODE", Type="0", Name="Warm Ups", Count="2")
    for name, ids in (("Early Doors", range(1, 9)), ("Sunday Slow", range(20, 26))):
        n = ET.SubElement(folder, "NODE", Name=name, Type="1", KeyType="0", Entries=str(len(ids)))
        for i in ids:
            ET.SubElement(n, "TRACK", Key=str(i))
    n = ET.SubElement(top, "NODE", Name="Peak", Type="1", KeyType="0", Entries="10")
    for i in range(30, 40):
        ET.SubElement(n, "TRACK", Key=str(i))
    ET.indent(root, space="  ")
    return ET.ElementTree(root)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "fixtures" / "synthetic_library.xml"
    build().write(out, encoding="UTF-8", xml_declaration=True)
    print(out)
