"""Regression tests from the independent review of 16 Dec 2026."""

from rekordbox_xml_mcp.library import location_to_path


def test_location_with_literal_hash_and_question_mark():
    assert location_to_path("file://localhost/Users/x/a#b?c.mp3") == "/Users/x/a#b?c.mp3"
    assert location_to_path("file://localhost/Users/x/a%23b%3Fc.mp3") == "/Users/x/a#b?c.mp3"
