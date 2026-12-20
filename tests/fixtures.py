"""Synthetic test data (a made-up spot in Budapest, nothing personal)."""
import json
from urllib.parse import quote_plus

HOME = (47.4979, 19.0402)  # Budapest centre
NOW = 1_800_000_000  # fixed epoch for the tests


def feature(fid, rtype, lat, lon, road="1", road_name="M1 autópálya", km=10, m=500, **props):
    p = {
        "id": fid,
        "situationRecordType": rtype,
        "roadNumber": road,
        "roadName": road_name,
        "startPointKm": km,
        "startPointM": m,
        "centerY": lat,
        "centerX": lon,
        "overallStartTimeEpoch": NOW - 1800,
        "situationRecordVersionTimeEpoch": NOW - 600,
    }
    p.update(props)
    return {"type": "Feature", "properties": p, "geometry": {"type": "Point", "coordinates": [lon, lat]}}


UTINFORM = {
    "accident": [
        feature("acc-1", "ACCIDENT", 47.4612, 18.9580),
    ],
    "active": [
        # same place, 0.1 km further: the investigation of the accident above
        feature(
            "auth-1", "AUTHORITYOPERATION", 47.4618, 18.9571, m=600,
            secondaryType="X.ACCIDENT_INVESTIGATION_WORK", numberOfLanesRestricted=1,
            originalNumberOfLanes=3, overallEndTimeEpoch=NOW + 3600,
        ),
        # an obstruction elsewhere
        feature("veh-1", "VEHICLEOBSTRUCTION", 47.53, 19.08, road="3", road_name="M3 autópálya", km=5, m=0),
        # road works are never shown
        feature("wrk-1", "CONSTRUCTIONWORKS", 47.50, 19.05),
        # far away
        feature("far-1", "VEHICLEOBSTRUCTION", 46.25, 20.15),
        # ended long ago
        feature("old-1", "VEHICLEOBSTRUCTION", 47.50, 19.05, overallEndTimeEpoch=NOW - 7200),
        # a months-old restriction
        feature("lng-1", "ROADORCARRIAGEWAYORLANEMANAGEMENT", 47.50, 19.05, overallStartTimeEpoch=NOW - 90 * 86400),
    ],
}

KATVED_EVENTS = [
    {
        "event_id": 111,
        "mainCategoryName": "Tűzeset",
        "msg_title": quote_plus("Kigyulladt egy konténer"),
        "msg_details": quote_plus("A tűzoltók a helyszínre vonultak. A konténer egy parkoló szélén áll."),
        "msg_mobile": "",
        "address": quote_plus("Budapest, Példa utca"),
        "location": "47.5010,19.0450",
        "event_date": "2027-01-15T20:10:00",
    },
    {
        "event_id": 222,
        "mainCategoryName": "Műszaki mentés",
        "msg_title": quote_plus("Messzi esemény"),
        "msg_details": "",
        "msg_mobile": "",
        "address": "",
        "location": "46.0,18.0",
        "event_date": "2027-01-15T19:00:00",
    },
]
KATVED_HTML = (
    "<html><script>map.init({ zoom: 7, eventMessages: "
    + json.dumps(KATVED_EVENTS)
    + " });</script></html>"
)
