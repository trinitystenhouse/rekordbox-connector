import asyncio
import json

from rekordbox_xml_mcp.server import mcp

EXPECTED_READ_ONLY = {"load_library", "library_summary", "search_tracks", "get_track", "list_playlists",
                      "get_playlist", "compatible_tracks", "health_check", "suggest_set"}


def test_tools_and_annotations():
    tools = {t.name: t for t in asyncio.run(mcp.list_tools())}
    assert set(tools) == EXPECTED_READ_ONLY | {"write_playlist_xml"}
    for name in EXPECTED_READ_ONLY:
        assert tools[name].annotations.readOnlyHint is True
    w = tools["write_playlist_xml"].annotations
    assert w.readOnlyHint is False and w.destructiveHint is False


def _call(name, args):
    res = asyncio.run(mcp.call_tool(name, args))
    content = res[0] if isinstance(res, tuple) else res
    return json.loads(content[0].text)


def test_end_to_end(fixture_xml, tmp_path):
    assert _call("load_library", {"xml_path": fixture_xml})["tracks"] == 50
    assert _call("library_summary", {})["tracks"] == 50
    r = _call("write_playlist_xml", {"name": "E2E", "track_ids": ["1", "2"], "output_dir": str(tmp_path)})
    assert r["tracks_in_playlist"] == 2
