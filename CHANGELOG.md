# Changelog

All notable changes to this project are recorded here. The format follows Keep a Changelog.

## [0.1.0] - 2026-12-20

First local version. Not released or published.

### Added

- A local MCP server (Python 3.11 or later, official `mcp` SDK, stdio) that works with rekordbox's documented XML format only.
- Read-only tools: `load_library`, `library_summary`, `search_tracks`, `get_track`, `list_playlists`, `get_playlist`, `compatible_tracks`, `health_check` and `suggest_set`.
- `write_playlist_xml`, which writes a new import XML (playlist plus the `COLLECTION` entries it uses, no `POSITION_MARK` or `TEMPO`) and never overwrites.
- `write_playlist_xml` refuses unless `REKORDBOX_XML_MCP_OUTPUT_DIR` is set in the server's environment. Any `output_dir` argument must sit inside that folder. `/Volumes` and Pioneer or rekordbox application folders are always refused.
- Playlists that rekordbox keys by file location (KeyType 1) are read. `get_playlist` reports entries whose file is not in the collection as `locations_not_in_collection`.
- `suggest_set` phases report `target_minutes`, `actual_minutes` and `shortfall_minutes`, plus `stopped_because` when a phase ends short. BPM climbs within each phase and no song is repeated, copies included.
- Loader refusals: files under a Pioneer folder, rekordbox's internal playlist files, XML with a DOCTYPE or entities, files over 500 MB.
- Tests on a synthetic library only, including a guard that fails if the source refers to rekordbox's encrypted database.
- Packaging: SPDX licence, classifiers and project URLs in `pyproject.toml`; wheel and sdist build cleanly. A `manifest.json` for a Claude Desktop `.mcpb` bundle (uv server type, required output folder setting) and `scripts/build_mcpb.sh`. The bundle is unverified in Claude Desktop.
- A demo page for DJs in `demo/`.

### Unverified

- Whether rekordbox ignores the generated `PRODUCT` element on import.
- Whether rekordbox leaves existing cues and beat grids alone when importing a track that carries none. Test on a backup first.
- The `.mcpb` bundle installing and starting in Claude Desktop, and `uvx --from <path> rekordbox-xml-mcp` (uv was not available when packaging was checked; a wheel installed in a clean virtual environment starts and lists all ten tools).
