import logging
import pytest
from rekordbox_xml_mcp import server


def test_logs_to_stderr_at_warning(monkeypatch, capsys):
    monkeypatch.delenv("REKORDBOX_XML_MCP_LOG_LEVEL", raising=False)
    server.setup_logging()
    assert server.log.level == logging.WARNING
    server.log.warning("probe")
    out = capsys.readouterr()
    assert out.out == "" and "probe" in out.err


def test_load_failure_logs_basename_only(tmp_path, capsys):
    server.setup_logging()
    bad = tmp_path / "secret_dir" / "missing.xml"
    with pytest.raises(Exception):
        server.load_library(str(bad))
    err = capsys.readouterr().err
    assert "missing.xml" in err and "secret_dir" not in err
