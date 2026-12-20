import xml.etree.ElementTree as ET

from rekordbox_xml_mcp.library import load_xml


def _lib(tmp_path, key_type="1", keys=None):
    root = ET.Element("DJ_PLAYLISTS", Version="1.0.0")
    coll = ET.SubElement(root, "COLLECTION", Entries="2")
    ET.SubElement(coll, "TRACK", TrackID="7", Name="A", Artist="X",
                  Location="file://localhost/synthetic/My%20Song.mp3")
    ET.SubElement(coll, "TRACK", TrackID="9", Name="B", Artist="Y",
                  Location="file://localhost/synthetic/other.mp3")
    pls = ET.SubElement(root, "PLAYLISTS")
    top = ET.SubElement(pls, "NODE", Type="0", Name="ROOT", Count="1")
    n = ET.SubElement(top, "NODE", Name="ByPath", Type="1", KeyType=key_type, Entries="2")
    for k in keys or ["file://localhost/synthetic/other.mp3",
                      "file://localhost/synthetic/My%20Song.mp3"]:
        ET.SubElement(n, "TRACK", Key=k)
    p = tmp_path / "loc.xml"
    ET.ElementTree(root).write(p)
    return load_xml(str(p))


def test_location_keyed_playlist_maps_to_track_ids_in_order(tmp_path):
    lib = _lib(tmp_path)
    assert lib.find_node("ByPath").track_ids == ["9", "7"]


def test_location_keys_match_despite_different_encoding(tmp_path):
    lib = _lib(tmp_path, keys=["file://localhost/synthetic/My Song.mp3"])
    assert lib.find_node("ByPath").track_ids == ["7"]


def test_unmatched_location_is_counted_not_listed_as_a_track(tmp_path):
    lib = _lib(tmp_path, keys=["file://localhost/synthetic/gone.mp3",
                               "file://localhost/synthetic/other.mp3"])
    node = lib.find_node("ByPath")
    assert node.track_ids == ["9"]
    assert node.unresolved == 1


def test_id_keyed_playlists_unchanged(tmp_path):
    lib = _lib(tmp_path, key_type="0", keys=["9", "7"])
    assert lib.find_node("ByPath").track_ids == ["9", "7"]


def test_get_playlist_reports_unresolved_locations(tmp_path):
    from rekordbox_xml_mcp.queries import get_playlist
    lib = _lib(tmp_path, keys=["file://localhost/synthetic/gone.mp3",
                               "file://localhost/synthetic/other.mp3"])
    r = get_playlist(lib, "ByPath")
    assert [t["track_id"] for t in r["tracks"]] == ["9"]
    assert r["locations_not_in_collection"] == 1
    assert r["entries"] == 2  # what the export declares, not silently reduced


def test_get_playlist_zero_unresolved_for_id_keyed(tmp_path):
    from rekordbox_xml_mcp.queries import get_playlist
    lib = _lib(tmp_path, key_type="0", keys=["9"])
    assert get_playlist(lib, "ByPath")["locations_not_in_collection"] == 0
