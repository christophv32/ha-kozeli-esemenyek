import importlib.util
import pathlib
import sys

import pytest

_P = pathlib.Path(__file__).parents[1] / "custom_components" / "kozeli_esemenyek" / "parser.py"
_spec = importlib.util.spec_from_file_location("kz_parser", _P)
parser = importlib.util.module_from_spec(_spec)
sys.modules["kz_parser"] = parser
_spec.loader.exec_module(parser)

from .fixtures import HOME, KATVED_HTML, NOW, UTINFORM, feature  # noqa: E402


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


@pytest.mark.parametrize(
    ("text", "road", "lo", "hi", "label"),
    [
        ("M7", "M7", None, None, "M7"),
        ("m7 0-110", "M7", 0, 110, "M7 0–110 km"),
        ("M 7 110 – 0 km", "M7", 0, 110, "M7 0–110 km"),
        ("2 20,5-60", "2", 20.5, 60, "2. sz. út 20,5–60 km"),
        ("2-es út 20-60", "2", 20, 60, "2. sz. út 20–60 km"),
        ("Siófok–Budapest: M7 0-110", "M7", 0, 110, "Siófok–Budapest"),
    ],
)
def test_parse_segment(text, road, lo, hi, label):
    assert parser.parse_segment(text) == {"label": label, "road": road, "lo": lo, "hi": hi}


@pytest.mark.parametrize("text", ["", "Siófok-Budapest", "M7 0-", "M7 50", "M7 0-110 M1"])
def test_parse_segment_invalid(text):
    with pytest.raises(ValueError):
        parser.parse_segment(text)


def test_segments():
    def m7(fid, km, end, road="M7"):
        return feature(fid, "VEHICLEOBSTRUCTION", 46.9 + km / 1000, 18.1 + km / 100, road=road, km=km, m=0, endPointKm=end, endPointM=0)

    data = {"accident": [], "active": [
        m7("in", 50, 50), m7("crosses", 112, 109), m7("out", 120, 125), m7("m70", 50, 50, "M70"), m7("seven", 60, 60, "7"),
    ]}
    segs = [parser.parse_segment(s) for s in ("Balaton: M7 0-110", "M7 40-60")]
    items = parser.parse_utinform(data, *HOME, 1, NOW, segments=segs, only_segments=True)
    assert {i["id"]: i["szakaszok"] for i in items} == {"in": ["Balaton", "M7 40–60 km"], "crosses": ["Balaton"]}
    assert {i["hely"] for i in items} == {"M7 50,0 km", "M7 112,0 km"}
    # the radius view is unaffected
    assert parser.parse_utinform(data, *HOME, 1, NOW, segments=segs) == []
