from rekordbox_xml_mcp.keys import camelot, camelot_str, key_relation


def test_known_conversions():
    assert camelot_str("Am") == "8A"
    assert camelot_str("C") == "8B"
    assert camelot_str("F#m") == "11A"
    assert camelot_str("Db") == "3B"
    assert camelot_str("Bbm") == "3A"
    assert camelot_str("G") == "9B"
    assert camelot_str("Abm") == "1A"
    assert camelot_str("B") == "1B"


def test_enharmonic_and_passthrough():
    assert camelot("G#m") == camelot("Abm")
    assert camelot("C#") == camelot("Db")
    assert camelot_str("8a") == "8A"
    assert camelot_str("") is None
    assert camelot_str("nonsense") is None


def test_relations():
    assert key_relation((8, "A"), (8, "A")) == "same"
    assert key_relation((8, "A"), (9, "A")) == "neighbour_up"
    assert key_relation((1, "A"), (12, "A")) == "neighbour_down"
    assert key_relation((8, "A"), (8, "B")) == "relative"
    assert key_relation((8, "A"), (9, "B")) is None
    assert key_relation(None, (8, "A")) is None
