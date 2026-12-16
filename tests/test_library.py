import pytest

from rekordbox_xml_mcp.library import LibraryError, load_xml, location_to_path


def test_loads_fixture(lib):
    assert len(lib.tracks) == 50
    assert lib.product["Name"] == "rekordbox"
    assert [p for p, _ in lib.playlists()] == ["Warm Ups/Early Doors", "Warm Ups/Sunday Slow", "Peak"]


def test_cue_counts(lib):
    assert lib.tracks["3"].cue_count == 2
    assert lib.tracks["3"].tempo_count == 1
    assert lib.tracks["4"].cue_count == 0


def test_find_node(lib):
    assert lib.find_node("Peak").track_ids[0] == "30"
    assert lib.find_node("ROOT/Warm Ups/Early Doors") is not None
    assert lib.find_node("Nope") is None


def test_rejects_non_xml_and_bad_root(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("x")
    with pytest.raises(LibraryError):
        load_xml(str(p))
    q = tmp_path / "b.xml"
    q.write_text("<other/>")
    with pytest.raises(LibraryError):
        load_xml(str(q))


def test_rejects_entities(tmp_path):
    q = tmp_path / "c.xml"
    q.write_text('<!DOCTYPE x [<!ENTITY a "b">]><DJ_PLAYLISTS/>')
    with pytest.raises(LibraryError):
        load_xml(str(q))


def test_location_to_path():
    assert location_to_path("file://localhost/synthetic/a%20b.mp3") == "/synthetic/a b.mp3"
    assert location_to_path("file://localhost/C:/Music/x.mp3") == "C:/Music/x.mp3"
