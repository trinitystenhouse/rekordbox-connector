from rekordbox_xml_mcp.health import health_check


def test_health_fixture(lib):
    h = health_check(lib, check_files=False)
    assert h["missing_bpm"]["items"] == ["7"]
    assert h["missing_key"]["items"] == ["8"]
    assert {i["track_id"] for i in h["low_bitrate"]["items"]} == {"9"}  # 10 is a WAV, so bitrate is ignored
    ids = [tuple(d["track_ids"]) for d in h["duplicates"]["items"]]
    assert ("11", "12") in ids
    exact = [d for d in h["duplicates"]["items"] if d["track_ids"] == ["11", "12"]][0]
    assert exact["confidence"] == "same_size_and_duration"
    loose = [d for d in h["duplicates"]["items"] if d["track_ids"] == ["13", "14"]][0]
    assert loose["confidence"] == "same_name_only"


def test_missing_files_path_check_only(lib):
    h = health_check(lib)
    assert h["missing_files"]["count"] == 50  # synthetic paths do not exist


def test_existing_file_not_missing(tmp_path):
    from tests.make_fixture import build
    import xml.etree.ElementTree as ET
    from rekordbox_xml_mcp.library import load_xml

    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"x")
    tree = build(root_dir=str(tmp_path))
    first = tree.getroot().find("COLLECTION")[0]
    first.set("Location", f"file://localhost{audio}")
    out = tmp_path / "lib.xml"
    tree.write(out)
    h = health_check(load_xml(str(out)))
    assert h["missing_files"]["count"] == 49
