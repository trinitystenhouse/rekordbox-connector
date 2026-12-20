import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from rekordbox_xml_mcp.library import load_xml
from rekordbox_xml_mcp.writer import ENV_OUTPUT_DIR, WriteRefused, write_playlist_xml


def test_round_trip_no_cues(lib, tmp_path):
    ids = ["3", "6", "9", "1"]  # 3, 6, 9 carry cues and tempo in the source
    r = write_playlist_xml(lib, "Test Mix", ids, folder="Mine", output_dir=str(tmp_path))
    out = Path(r["path"])
    assert out.parent == tmp_path.resolve()
    text = out.read_text()
    assert "POSITION_MARK" not in text and "TEMPO" not in text
    back = load_xml(str(out))
    assert list(back.tracks) == ["3", "6", "9", "1"]
    for tid in ids:
        a, b = lib.tracks[tid].attrs, back.tracks[tid].attrs
        assert a == b
        assert back.tracks[tid].cue_count == 0
    pls = back.playlists()
    assert [p for p, _ in pls] == ["Mine/Test Mix"]
    assert pls[0][1].track_ids == ids
    assert r["contains_cues_or_beat_grids"] is False


def test_never_overwrites_and_source_untouched(lib, fixture_xml, tmp_path):
    before = Path(fixture_xml).read_bytes()
    a = write_playlist_xml(lib, "Same", ["1"], output_dir=str(tmp_path))
    b = write_playlist_xml(lib, "Same", ["1"], output_dir=str(tmp_path))
    assert a["path"] != b["path"]
    assert Path(fixture_xml).read_bytes() == before


def test_refuses_volumes_and_pioneer(lib, tmp_path):
    with pytest.raises(WriteRefused):
        write_playlist_xml(lib, "x", ["1"], output_dir="/Volumes/Whatever/out")
    with pytest.raises(WriteRefused):
        write_playlist_xml(lib, "x", ["1"], output_dir=str(tmp_path / "Pioneer" / "rekordbox"))


def test_refuses_bad_input(lib, tmp_path):
    for args in (("", ["1"]), ("x", []), ("x", ["999"])):
        with pytest.raises(WriteRefused):
            write_playlist_xml(lib, args[0], args[1], output_dir=str(tmp_path))


def test_requires_output_dir(lib, monkeypatch):
    monkeypatch.delenv(ENV_OUTPUT_DIR, raising=False)
    with pytest.raises(WriteRefused):
        write_playlist_xml(lib, "x", ["1"])


def test_env_dir_confines_output(lib, tmp_path, monkeypatch):
    allowed = tmp_path / "out"
    monkeypatch.setenv(ENV_OUTPUT_DIR, str(allowed))
    r = write_playlist_xml(lib, "x", ["1"])
    assert Path(r["path"]).parent == allowed.resolve()
    with pytest.raises(WriteRefused):
        write_playlist_xml(lib, "x", ["1"], output_dir=str(tmp_path / "elsewhere"))


def test_special_characters_escape(lib, tmp_path):
    r = write_playlist_xml(lib, 'A & "B" <c>', ["1"], output_dir=str(tmp_path))
    back = load_xml(r["path"])
    assert back.playlists()[0][0] == 'A & "B" <c>'


def test_output_dir_argument_alone_is_not_enough(lib, tmp_path, monkeypatch):
    monkeypatch.delenv(ENV_OUTPUT_DIR, raising=False)
    with pytest.raises(WriteRefused) as exc:
        write_playlist_xml(lib, "x", ["1"], output_dir=str(tmp_path))
    msg = str(exc.value)
    assert ENV_OUTPUT_DIR in msg and "mcp" in msg.lower()
    assert not list(tmp_path.glob("*.xml"))


def test_blank_env_counts_as_unset(lib, tmp_path, monkeypatch):
    monkeypatch.setenv(ENV_OUTPUT_DIR, "  ")
    with pytest.raises(WriteRefused):
        write_playlist_xml(lib, "x", ["1"], output_dir=str(tmp_path))


def test_volumes_and_pioneer_still_refused_with_env_set(lib, tmp_path, monkeypatch):
    monkeypatch.setenv(ENV_OUTPUT_DIR, "/Volumes/Stick/out")
    with pytest.raises(WriteRefused, match="removable"):
        write_playlist_xml(lib, "x", ["1"])
    monkeypatch.setenv(ENV_OUTPUT_DIR, str(tmp_path / "Pioneer"))
    with pytest.raises(WriteRefused, match="Pioneer"):
        write_playlist_xml(lib, "x", ["1"])
