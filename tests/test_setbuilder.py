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


def _rows(n, bpm=124.0, key="8A"):
    return [(f"Artist{i}", f"Song{i}", bpm, key) for i in range(n)]


def test_full_phase_has_no_stop_reason(tmp_path):
    from tests.synth import make_lib
    r = suggest_set(make_lib(tmp_path, _rows(10)), [{"name": "a", "minutes": 8}])
    ph = r["phases"][0]
    assert ph["short"] is False and ph["stopped_because"] is None
    assert ph["shortfall_minutes"] == 0


def test_short_phase_says_why_when_pool_runs_out(tmp_path):
    from tests.synth import make_lib
    r = suggest_set(make_lib(tmp_path, _rows(3)), [{"name": "a", "minutes": 30}])
    ph = r["phases"][0]
    assert ph["short"] and ph["target_minutes"] == 30 and ph["actual_minutes"] == 12
    assert ph["shortfall_minutes"] == 18
    assert "Ran out" in ph["stopped_because"] and "3 matching" in ph["stopped_because"]


def test_short_phase_says_why_when_nothing_matches(tmp_path):
    from tests.synth import make_lib
    r = suggest_set(make_lib(tmp_path, _rows(3)),
                    [{"name": "a", "minutes": 10, "bpm_min": 170, "bpm_max": 180}])
    ph = r["phases"][0]
    assert ph["tracks"] == [] and "no track" in ph["stopped_because"].lower()


def test_short_phase_says_why_when_earlier_phase_used_everything(tmp_path):
    from tests.synth import make_lib
    r = suggest_set(make_lib(tmp_path, _rows(3)),
                    [{"name": "a", "minutes": 12}, {"name": "b", "minutes": 8}])
    assert r["phases"][1]["tracks"] == []
    assert "already used" in r["phases"][1]["stopped_because"]
