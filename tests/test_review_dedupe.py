"""Synthetic data only."""

from rekordbox_xml_mcp.setbuilder import song_key, suggest_set
from tests.synth import make_lib


def test_song_key_strips_copy_suffixes():
    assert song_key("Ann Lee", "Say It Again-1") == song_key("ann  lee", "say it again")
    assert song_key("A", "Song (1)") == song_key("A", "Song")
    assert song_key("A", "Song-2") == song_key("A", "Song")
    assert song_key("A", "Song (Remix)") != song_key("A", "Song")


def test_duplicate_copies_never_repeat(tmp_path):
    rows = [("Ann Lee", "Say It Again-1", 128, "Am"), ("Ann Lee", "Say It Again", 128, "Am"),
            ("Ann Lee", "Say It Again", 128, "Am"), ("Bo Ray", "Other", 129, "Am"),
            ("Cy Dow", "Third", 130, "Am")]
    lib = make_lib(tmp_path, rows)
    r = suggest_set(lib, [{"name": "a", "minutes": 60, "bpm_min": 126, "bpm_max": 132}])
    tracks = r["phases"][0]["tracks"]
    keys = [song_key(t["artist"], t["name"]) for t in tracks]
    assert len(keys) == len(set(keys)) == 3
