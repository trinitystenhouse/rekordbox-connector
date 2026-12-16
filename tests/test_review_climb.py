"""Synthetic data only."""

from rekordbox_xml_mcp.setbuilder import suggest_set
from tests.synth import make_lib


def test_phase_climbs_towards_bpm_max(tmp_path):
    rows = [("Artist", f"Song {i}", 135 + i * 0.5, "Am") for i in range(30)]
    lib = make_lib(tmp_path, rows)
    r = suggest_set(lib, [{"name": "a", "minutes": 20, "bpm_min": 135, "bpm_max": 150}])
    bpms = [t["bpm"] for t in r["phases"][0]["tracks"]]
    assert len(bpms) >= 4
    assert bpms[-1] - bpms[0] >= 6
    assert all(abs(b - a) <= 4 for a, b in zip(bpms, bpms[1:]))
    assert r == suggest_set(lib, [{"name": "a", "minutes": 20, "bpm_min": 135, "bpm_max": 150}])
