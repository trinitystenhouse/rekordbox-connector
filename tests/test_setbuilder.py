import pytest

from rekordbox_xml_mcp.keys import camelot, key_relation
from rekordbox_xml_mcp.setbuilder import suggest_set

PHASES = [
    {"name": "warm", "bpm_min": 118, "bpm_max": 126, "minutes": 20},
    {"name": "peak", "bpm_min": 126, "bpm_max": 141, "minutes": 20},
]


def test_deterministic(lib):
    assert suggest_set(lib, PHASES) == suggest_set(lib, PHASES)


def test_no_repeats_and_ranges(lib):
    r = suggest_set(lib, PHASES)
    ids = [t["track_id"] for p in r["phases"] for t in p["tracks"]]
    assert len(ids) == len(set(ids))
    for p, ph in zip(r["phases"], PHASES):
        for t in p["tracks"]:
            assert ph["bpm_min"] <= t["bpm"] <= ph["bpm_max"]
        assert p["tracks"]


def test_every_transition_has_reason_and_rule_holds(lib):
    r = suggest_set(lib, PHASES)
    seq = [t for p in r["phases"] for t in p["tracks"]]
    for a, b in zip(seq, seq[1:]):
        assert b["reason"]
        if not b["reason"].startswith("hard cut"):
            assert abs(a["bpm"] - b["bpm"]) <= 4.0
    assert seq[0]["reason"] == "phase start"


def test_playlist_filter(lib):
    r = suggest_set(lib, [{"name": "p", "playlist": "Peak", "minutes": 10}])
    assert {t["track_id"] for t in r["phases"][0]["tracks"]} <= {str(i) for i in range(30, 40)}


def test_bad_input(lib):
    with pytest.raises(ValueError):
        suggest_set(lib, [])
    with pytest.raises(ValueError):
        suggest_set(lib, [{"name": "x", "minutes": 0}])
    with pytest.raises(KeyError):
        suggest_set(lib, [{"name": "x", "playlist": "Nope", "minutes": 5}])
