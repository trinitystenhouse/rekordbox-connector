import pytest

from rekordbox_xml_mcp import queries


def test_summary(lib):
    s = queries.summary(lib)
    assert s["tracks"] == 50
    assert s["bpm_filled"] == 49
    assert s["key_filled"] == 49
    assert s["playlists"] == 3
    assert s["tracks_with_cues"] == 16


def test_search_filters(lib):
    r = queries.search(lib, genre="techno", limit=500)
    assert r["total_matches"] > 0
    assert all(t["genre"] == "Techno" for t in r["tracks"])
    r = queries.search(lib, bpm_min=120, bpm_max=125)
    assert all(120 <= t["bpm"] <= 125 for t in r["tracks"])
    r = queries.search(lib, key="8A")
    assert all(t["camelot"] == "8A" for t in r["tracks"])
    assert queries.search(lib, limit=3)["returned"] == 3


def test_search_bad_key(lib):
    with pytest.raises(ValueError):
        queries.search(lib, key="zzz")


def test_get_track_and_playlists(lib):
    t = queries.get_track(lib, "3")
    assert t["cue_count"] == 2
    assert queries.list_playlists(lib)["tree"]["children"][0]["name"] == "Warm Ups"
    pl = queries.get_playlist(lib, "Warm Ups/Early Doors")
    assert [x["track_id"] for x in pl["tracks"]] == [str(i) for i in range(1, 9)]
    assert [x["position"] for x in pl["tracks"]] == list(range(1, 9))
    with pytest.raises(KeyError):
        queries.get_track(lib, "999")
    with pytest.raises(KeyError):
        queries.get_playlist(lib, "Nope")


def test_compatible(lib):
    r = queries.compatible(lib, "1", bpm_tolerance=6)
    base_bpm = lib.tracks["1"].bpm
    for c in r["compatible"]:
        assert abs(c["bpm"] - base_bpm) <= 6
        assert c["relation"] in {"same", "neighbour_up", "neighbour_down", "relative"}
    assert queries.compatible(lib, "8")["compatible"] == []
