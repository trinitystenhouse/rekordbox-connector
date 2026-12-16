"""Regression tests from the independent review of 16 Dec 2026."""

from pathlib import Path

import pytest

from rekordbox_xml_mcp.library import LibraryError, load_xml


def test_refuses_to_load_application_support_paths(fixture_xml, tmp_path):
    d = tmp_path / "Pioneer" / "rekordbox"
    d.mkdir(parents=True)
    p = d / "export.xml"
    p.write_bytes(Path(fixture_xml).read_bytes())
    with pytest.raises(LibraryError):
        load_xml(str(p))


def test_refuses_to_load_internal_playlist_file_name(fixture_xml, tmp_path):
    p = tmp_path / ("masterPlaylists" + "6.xml")
    p.write_bytes(Path(fixture_xml).read_bytes())
    with pytest.raises(LibraryError):
        load_xml(str(p))


def test_doctype_refused_even_after_64k_of_comments(tmp_path):
    p = tmp_path / "late.xml"
    p.write_text("<!--" + "x" * 70000 + '--><!DOCTYPE a [<!ENTITY e "v">]><DJ_PLAYLISTS><COLLECTION/></DJ_PLAYLISTS>')
    with pytest.raises(LibraryError):
        load_xml(str(p))
