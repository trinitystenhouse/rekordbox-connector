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
