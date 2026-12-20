import pytest
from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_library.xml"


@pytest.fixture
def fixture_xml() -> str:
    return str(FIXTURE)


@pytest.fixture
def lib(fixture_xml):
    from rekordbox_xml_mcp.library import load_xml
    return load_xml(fixture_xml)


@pytest.fixture(autouse=True)
def _output_dir_env(tmp_path, monkeypatch):
    """The writer needs a configured output folder; tests that check its absence delenv it."""
    monkeypatch.setenv("REKORDBOX_XML_MCP_OUTPUT_DIR", str(tmp_path))
