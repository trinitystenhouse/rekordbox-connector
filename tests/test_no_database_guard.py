"""Fails the build if the source refers to rekordbox's encrypted database.

The connector works only with the documented XML export. These strings must
never appear in the package source.
"""

from pathlib import Path

FORBIDDEN = ["master" + ".db", "sql" + "cipher", "pyrek" + "ordbox", "Library/" + "Pioneer",
             "masterPlaylists" + "6"]
SRC = Path(__file__).resolve().parent.parent / "src"


def test_source_never_mentions_database_access():
    files = [p for p in SRC.rglob("*") if p.is_file() and p.suffix in {".py", ".toml", ".json", ".txt"}]
    assert files, "no source files found"
    hits = []
    for p in files:
        text = p.read_text(errors="ignore").lower()
        hits += [(p.name, f) for f in FORBIDDEN if f.lower() in text]
    assert not hits, hits


def test_pyproject_has_no_forbidden_dependency():
    text = (SRC.parent / "pyproject.toml").read_text().lower()
    for f in FORBIDDEN:
        assert f.lower() not in text
