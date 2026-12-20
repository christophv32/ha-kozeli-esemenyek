import importlib.util
import pathlib
import sys

_P = pathlib.Path(__file__).parents[1] / "custom_components" / "kozeli_esemenyek" / "parser.py"
_spec = importlib.util.spec_from_file_location("kz_parser", _P)
parser = importlib.util.module_from_spec(_spec)
sys.modules["kz_parser"] = parser
_spec.loader.exec_module(parser)

from .fixtures import HOME, KATVED_HTML, NOW, UTINFORM  # noqa: E402


def test_utinform_filters_and_groups():
    items = parser.parse_utinform(UTINFORM, *HOME, 15, NOW)
    assert [i["ids"] for i in items] == [["acc-1", "auth-1"], ["veh-1"]]
    acc = items[0]
    assert acc["baleset"] is True
    assert acc["tipus"] == "Baleset"
    assert acc["hely"] == "1. sz. út 10,5–10,6 km"
    assert "baleset-helyszínelés" in acc["reszletek"]
    assert "1 sáv lezárva (3 sávból)" in acc["reszletek"]
    assert any(r.startswith("várható vége") for r in acc["reszletek"])
    assert acc["leiras"] == " · ".join(acc["reszletek"])
    assert 0 < acc["tav_km"] < 15


def test_utinform_without_obstructions():
    items = parser.parse_utinform(UTINFORM, *HOME, 15, NOW, obstructions=False)
    assert [i["id"] for i in items] == ["acc-1"]


def test_radius():
    assert parser.parse_utinform(UTINFORM, *HOME, 1, NOW) == []


def test_forgotten_accident_dropped():
    data = {"accident": [dict(UTINFORM["accident"][0])], "active": []}
    data["accident"][0] = {**data["accident"][0], "properties": {**data["accident"][0]["properties"], "situationRecordVersionTimeEpoch": NOW - 4 * 3600, "overallStartTimeEpoch": NOW - 5 * 3600}}
    assert parser.parse_utinform(data, *HOME, 15, NOW) == []


def test_katved():
    items = parser.parse_katved(KATVED_HTML, *HOME, 7)
    assert len(items) == 1
    it = items[0]
    assert it["cim"] == "Kigyulladt egy konténer"
    assert it["tipus"] == "Tűzeset"
    assert it["helyszin"] == "A konténer egy parkoló szélén áll."
    assert it["kezdet"] == "01.15. 20:10"
    assert it["link"].endswith("/111")


def test_katved_bad_page():
    assert parser.parse_katved("<html></html>", *HOME, 7) == []
