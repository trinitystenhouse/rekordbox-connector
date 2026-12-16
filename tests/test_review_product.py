import xml.etree.ElementTree as ET
from pathlib import Path

from rekordbox_xml_mcp import __version__
from rekordbox_xml_mcp.writer import write_playlist_xml


def test_product_does_not_claim_to_be_rekordbox(lib, tmp_path):
    r = write_playlist_xml(lib, "P", ["1"], output_dir=str(tmp_path))
    prod = ET.parse(Path(r["path"])).getroot().find("PRODUCT")
    assert prod.get("Name") == "rekordbox-xml-mcp"
    assert prod.get("Version") == __version__
    assert "alphatheta" not in (prod.get("Company") or "").lower()
