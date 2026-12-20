# rekordbox-xml-mcp

A local MCP server that lets Claude, or any MCP client, work with a rekordbox library through rekordbox's documented XML format and nothing else.

**Not affiliated with, endorsed by or supported by AlphaTheta or Pioneer DJ.** rekordbox is a trademark of its owner. This is an independent tool that reads and writes the public XML export and import format.

## What it does

Tools:

| Tool | Kind | What it does |
|---|---|---|
| `load_library(xml_path)` | read only | Parses an XML export and caches it in memory. Returns counts. |
| `library_summary` | read only | Track count, BPM and key fill, genres, formats, star ratings, playlist count. |
| `search_tracks` | read only | Filter by text, artist, genre, BPM range, key (Camelot or musical) and minimum stars. |
| `get_track` | read only | Every field of one track, plus how many cues it has (counted, never exposed or changed). |
| `list_playlists`, `get_playlist` | read only | The folder tree, and one playlist's tracks in order. Playlists that rekordbox keys by file location (KeyType 1) are read too. Entries whose file is not in the collection are reported by `get_playlist` as `locations_not_in_collection`. |
| `compatible_tracks` | read only | Same key, Camelot neighbour (plus or minus 1) or relative, within a BPM tolerance. |
| `health_check` | read only | Missing files (a path check, audio is never opened), duplicates, missing BPM or key, low bitrate. |
| `suggest_set` | read only | A deterministic greedy set from phases. BPM climbs through each phase that has both bounds, each song is used once (copies such as "-1" count as the same song), every transition has a reason, and hard cuts between phases are marked. Each phase reports `target_minutes`, `actual_minutes` and `shortfall_minutes`. If a phase ends short, `stopped_because` says why (no matching tracks, all used earlier, or the pool ran out). |
| `write_playlist_xml` | writes a new file | Writes a new import XML with a playlist and the tracks it uses. Never overwrites. Refuses unless `REKORDBOX_XML_MCP_OUTPUT_DIR` is set. |

## Hard limits

- It never opens, decrypts or writes rekordbox's encrypted database, its internal playlist files, analysis files or anything in the application support folder. No database library is a dependency. A test fails the build if the source mentions any of them.
- It reads only the XML file you point it at, and never modifies it. It refuses files under a Pioneer folder and files named like rekordbox's internal playlist files, and it refuses XML that declares a DOCTYPE or entities.
- It writes only new XML files, and only if `REKORDBOX_XML_MCP_OUTPUT_DIR` is set in the server's environment (the `env` block of the MCP config). Without it `write_playlist_xml` refuses and tells you how to set it, and there is no default folder. Any `output_dir` the client passes must sit inside that folder. Files are created exclusively, so nothing is overwritten. It never touches audio files and always refuses `/Volumes` (removable drives) and Pioneer or rekordbox application folders.
- Generated import XML contains the playlist plus the `COLLECTION` entries it references, with **no `POSITION_MARK` and no `TEMPO` elements**, so an import carries no cues or beat grids.
- No network access and no telemetry. Everything stays on your machine.

### Unverified: PRODUCT element

Generated files carry `<PRODUCT Name="rekordbox-xml-mcp" ...>` with an empty Company, because the file was not written by rekordbox. The documented format treats PRODUCT as information about the writing application, but whether rekordbox import ignores it is **unverified**. If an import is refused, report it as an issue.

### Unverified: cues on import

Whether rekordbox leaves your existing cues and beat grids alone when it imports a track that has none in the XML is **unverified**. The design avoids sending any, but please **test on a backup of your library first** (File > Library > Backup Library) and check a track you have cued.

## Install

Needs Python 3.11 or later.

```
git clone https://github.com/trinitystenhouse/rekordbox-connector
cd rekordbox-connector
python3 -m venv .venv
.venv/bin/pip install -e .
```

(`uvx --from /path/to/rekordbox-connector rekordbox-xml-mcp` also works if you use uv. Set `REKORDBOX_XML_MCP_OUTPUT_DIR` in the client's `env` as in the examples below.)

### Claude Desktop

Edit the Claude Desktop config file (Settings > Developer > Edit Config) and add:

```json
{
  "mcpServers": {
    "rekordbox-xml": {
      "command": "/path/to/rekordbox-connector/.venv/bin/rekordbox-xml-mcp",
      "env": { "REKORDBOX_XML_MCP_OUTPUT_DIR": "/path/to/a/folder/for/new/xml/files" }
    }
  }
}
```

Restart Claude Desktop.

### Claude Code

```
claude mcp add rekordbox-xml \
  --env REKORDBOX_XML_MCP_OUTPUT_DIR=/path/to/a/folder/for/new/xml/files \
  -- /path/to/rekordbox-connector/.venv/bin/rekordbox-xml-mcp
```

`REKORDBOX_XML_MCP_OUTPUT_DIR` is required for writing. Any `output_dir` the client passes must sit inside it. Reading tools work without it.

### Claude Desktop bundle (.mcpb)

`manifest.json` describes a Claude Desktop bundle that asks for the output folder when you install it (it is passed to the server as `REKORDBOX_XML_MCP_OUTPUT_DIR`). It uses the `uv` server type, so the host needs to be able to run `uv`. This path is **unverified** end to end: the manifest passes the official validator, but no release is published and it has not been installed in Claude Desktop yet. To build it locally, from the repository root (needs Node and fetches the official CLI with npx, nothing is installed globally):

```
scripts/build_mcpb.sh        # writes dist/rekordbox-xml-mcp.mcpb
```

## Using it with rekordbox

**Export.** In rekordbox choose File > Export Collection in xml format and save the file somewhere you can reach. Ask Claude to `load_library` with that path. Re-export whenever your library changes, because the connector reads a snapshot.

**Import.** After `write_playlist_xml` returns a path:

1. Back up your library first.
2. One time: Preferences > View > Layout, tick "rekordbox xml".
3. One time: Preferences > Advanced > Database, set "Imported Library" under the rekordbox xml heading to the new file.
4. In the browser tree open the "rekordbox xml" node and reload it if it was already open. Your playlists appear under it.
5. Right-click a playlist (or a folder, not the root) and choose Import Playlist, then check the track count.
6. To re-import a changed playlist, delete the old copy in rekordbox first.

The format follows the "rekordbox xml format list" published by the rekordbox developer support page.

## Privacy

Local only. The server speaks to its client over standard input and output, makes no network requests and sends no telemetry. The loaded library lives in memory until the process ends. Track names and paths you load will be visible to the AI client you connect, so use a client you trust with your library.

## Development

```
python3 -m venv .venv
.venv/bin/pip install -e ".[test]"
.venv/bin/pytest
.venv/bin/python scripts/check_server.py   # starts the server and lists its tools
```

Tests use a synthetic library (made-up artists and paths) generated by `tests/make_fixture.py`.

## Out of scope for v1

Writing cues or beat grids, live control of rekordbox, OneLibrary, and any hosted version.

## Licence

MIT. See `LICENSE`.
