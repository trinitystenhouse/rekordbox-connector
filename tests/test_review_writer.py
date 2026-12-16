"""Regression tests from the independent review of 16 Dec 2026."""

import pytest

from rekordbox_xml_mcp.writer import WriteRefused, write_playlist_xml


def test_control_character_name_is_refused_and_leaves_no_file(lib, tmp_path):
    with pytest.raises(WriteRefused):
        write_playlist_xml(lib, "bad\x01name", ["1"], output_dir=str(tmp_path))
    with pytest.raises(WriteRefused):
        write_playlist_xml(lib, "ok", ["1"], folder="f\x02", output_dir=str(tmp_path))
    assert list(tmp_path.iterdir()) == []
