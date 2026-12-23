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


DAY = 86400


def work(fid, km, end, start_day, days, road="M3", rtype="CONSTRUCTIONWORKS", **props):
    return feature(
        fid, rtype, 47.7, 19.6, road=road, km=km, m=0, endPointKm=end, endPointM=0, disId=fid,
        overallStartTimeEpoch=NOW + start_day * DAY, overallEndTimeEpoch=NOW + (start_day + days) * DAY, **props,
    )


def test_works():
    active = [
        work("run", 50, 56, -100, 400, directionRelativeOnLinearSection="ALIGNED"),
        work("run-again", 50.5, 56, -95, 420, directionRelativeOnLinearSection="ALIGNED"),
        work("run-left", 50, 56, -101, 400, directionRelativeOnLinearSection="OPPOSITE"),
        work("newer", 80, 81, -3, 10, rtype="MAINTENANCEWORKS", secondaryType="roadMainteneceType.REPAIR_WORK.BRIDGE"),
        work("short", 60, 109, 0, 0.3, rtype="MAINTENANCEWORKS"),
        work("other-road", 50, 56, -1, 40, road="3"),
        work("over", 50, 56, -40, 30),
        feature("acc", "ACCIDENT", 47.7, 19.6, road="M3", km=50),
    ]
    planned = [work("later", 20, 30, 40, 35), work("soon", 30, 31, 1, 7), work("newer", 80, 81, -3, 10)]
    planned.append(feature("event", "PUBLICEVENT", 47.7, 19.6, road="M3", km=50, overallStartTimeEpoch=NOW + DAY))
    segs = [parser.parse_segment("M3")]
    items = parser.parse_works(active, planned, *HOME, NOW, segs, 2)
    assert [i["ids"] for i in items] == [["soon"], ["later"], ["newer"], ["run", "run-again"], ["run-left"]]
    assert [i["tervezett"] for i in items] == [True, True, False, False, False]
    assert [i["napok_mulva"] for i in items] == [1, 40, 0, 0, 0]
    assert [i["hossz"] for i in items] == ["7 nap", "5 hét", "10 nap", "14 hónap", "13 hónap"]
    assert items[2]["munka"] == "híd" and items[2]["tipus"] == "Útkarbantartás"
    assert items[3]["hely"] == "M3 50,0–56,0 km"
    assert not any(k.startswith("_") for i in items for k in i)
    assert "short" in [i["id"] for i in parser.parse_works(active, planned, *HOME, NOW, segs, 0)]


@pytest.mark.parametrize(("days", "text"), [(0.3, "1 napnál rövidebb"), (1, "1 nap"), (42, "6 hét"), (90, "3 hónap"), (913, "2,5 év")])
def test_duration(days, text):
    assert parser.duration_text(days) == text


@pytest.mark.parametrize(
    ("road", "name", "direction", "text"),
    [
        ("M1", "M1 autópálya /Budapest-Hegyeshalom/", "ALIGNED", "Hegyeshalom felé (jobb oldal)"),
        ("M1", "M1 autópálya /Budapest-Hegyeshalom/", "OPPOSITE", "Budapest felé (bal oldal)"),
        ("M7", "M7 autópálya /Budapest-Letenye/", "BOTH", "mindkét irány"),
        ("M70", "M70 autópálya /Letenye (M7) - Tornyiszentmiklós/", "OPPOSITE", "Letenye felé (bal oldal)"),
        ("M31", "M31 autópálya /M0 - M3 között/", "ALIGNED", "M3 felé (jobb oldal)"),
        ("M4", "M4 gyorsforg. út /Bp-Kisújszállás/B.újfalu-Nagykereki/", "ALIGNED", "Nagykereki felé (jobb oldal)"),
        ("M0", "M0 autóút körgyűrű /M1 - 11 sz. főút között/", "OPPOSITE", "M1 felé (bal oldal)"),
        ("2", "Budapest-Vác-Rétság-Hont elsőrendű főút", "ALIGNED", "Hont felé (jobb oldal)"),
        ("10453", 'M1 Tatabánya I. csp. "D" bal felhajtó', "ALIGNED", "növekvő km irány (jobb oldal)"),
        ("M7", "", None, ""),
    ],
)
def test_direction(road, name, direction, text):
    props = {"roadNumber": road, "roadName": name, "directionRelativeOnLinearSection": direction}
    assert parser.direction_text(props) == text


def test_direction_of_grouped_events():
    def ev(fid, direction):
        return feature(fid, "ACCIDENT", 47.46, 18.95, directionRelativeOnLinearSection=direction)

    for a, b, text in (("ALIGNED", "ALIGNED", "növekvő km irány (jobb oldal)"), ("ALIGNED", "OPPOSITE", "mindkét irány")):
        items = parser.parse_utinform({"accident": [ev("a", a), ev("b", b)], "active": []}, *HOME, 15, NOW)
        assert [i["irany"] for i in items] == [text]
