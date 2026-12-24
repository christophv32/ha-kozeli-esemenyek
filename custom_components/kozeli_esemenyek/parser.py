"""Pure parsing helpers (no Home Assistant imports, so they are easy to test)."""
from __future__ import annotations

from datetime import datetime
import json
import math
import re
from typing import Any
from urllib.parse import unquote_plus
from zoneinfo import ZoneInfo

_TZ = ZoneInfo("Europe/Budapest")

TIPUS = {
    "ACCIDENT": "Baleset",
    "VEHICLEOBSTRUCTION": "Akadályozó jármű",
    "GENERALOBSTRUCTION": "Akadály az úton",
    "ENVIRONMENTALOBSTRUCTION": "Környezeti akadály",
    "NONWEATHERRELATEDROADCONDITIONS": "Útállapot",
    "WEATHERRELATEDROADCONDITIONS": "Időjárási útviszony",
    "AUTHORITYOPERATION": "Hatósági intézkedés",
    "ROADORCARRIAGEWAYORLANEMANAGEMENT": "Forgalomkorlátozás",
    "PUBLICEVENT": "Rendezvény",
    "ABNORMALTRAFFIC": "Rendkívüli forgalom",
    "CONSTRUCTIONWORKS": "Útépítés",
    "MAINTENANCEWORKS": "Útkarbantartás",
}
# Long-running works are left out; only sudden events are interesting.
KIHAGY = {"CONSTRUCTIONWORKS", "MAINTENANCEWORKS", "PUBLICEVENT"}

MASODLAGOS = {
    "ACCIDENT_INVESTIGATION_WORK": "baleset-helyszínelés",
    "POLICE_INVESTIGATION": "rendőrségi intézkedés",
    "POLICE_CHECKPOINT": "rendőrségi ellenőrzés",
    "VEHICLE_INSPECTION_CHECK_POINT": "járműellenőrzés",
    "BOMB_SQUAD_IN_ACTION": "tűzszerészek a helyszínen",
    "EMERGENCY_SERVICES": "mentés folyik",
}

GROUP_KM = 0.5  # events closer than this on the same road are shown as one


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


_SEGMENT_RE = re.compile(
    r"(?P<m>M\s*)?(?P<num>\d+)"
    r"(?:-?[eoöa]s)?\.?(?:\s*(?:sz\.|számú))?(?:\s*(?:út|főút|autópálya|autóút))?"
    r"(?:\s+(?P<lo>\d+(?:[.,]\d+)?)\s*(?:km)?\s*[-–]\s*(?P<hi>\d+(?:[.,]\d+)?)\s*(?:km)?)?",
    re.I,
)


def parse_segment(text: str) -> dict[str, Any]:
    """``"[name:] road [from-to]"``, e.g. ``M7``, ``M7 0-110``, ``Balaton: M7 0-110``.

    Raises ValueError if the text cannot be understood.
    """
    name, _, spec = (text or "").rpartition(":")
    match = _SEGMENT_RE.fullmatch(spec.strip())
    if not match:
        raise ValueError(text)
    road = ("M" if match["m"] else "") + match["num"]
    lo = hi = None
    label = road if match["m"] else f"{road}. sz. út"
    if match["lo"]:
        lo, hi = sorted(float(match[k].replace(",", ".")) for k in ("lo", "hi"))
        label += f" {lo:g}–{hi:g} km".replace(".", ",")
    return {"label": name.strip() or label, "road": road, "lo": lo, "hi": hi}


def _km(props: dict, which: str) -> float | None:
    if props.get(f"{which}PointKm") is None:
        return None
    return float(props[f"{which}PointKm"]) + float(props.get(f"{which}PointM") or 0) / 1000


BOTH_WAYS = "mindkét irány"
# Road ends where Útinform's road name is not a plain "from-to"
ROAD_ENDS = {
    "M0": ("M1", "11-es főút"),
    "M4": ("Budapest", "Nagykereki"),
    "M43": ("Szeged", "Nagylak"),
}


def _road_ends(road: str, name: str) -> tuple[str, str] | None:
    """First and last place of the road, in the direction of the growing kilometres."""
    if road in ROAD_ENDS:
        return ROAD_ENDS[road]
    match = re.search(r"/([^/]+)/\s*$", name) or re.match(
        r"(.+?)\s+(?:elsőrendű|másodrendű|összekötő|bekötő)\b", name
    )
    if not match or "csp" in name:
        return None
    places = re.sub(r"\([^)]*\)|\bközött\b", "", match[1])
    parts = [p.strip() for p in re.split(r"\s*[-–]\s*", places) if p.strip()]
    return (parts[0], parts[-1]) if len(parts) > 1 else None


def direction_text(props: dict) -> str:
    """``Hegyeshalom felé (jobb oldal)``; the right side is where the kilometres grow."""
    direction = props.get("directionRelativeOnLinearSection")
    if direction == "BOTH":
        return BOTH_WAYS
    if direction not in ("ALIGNED", "OPPOSITE"):
        return ""
    right = direction == "ALIGNED"
    ends = _road_ends(str(props.get("roadNumber") or ""), props.get("roadName") or "")
    towards = f"{ends[1] if right else ends[0]} felé" if ends else ("növekvő km irány" if right else "csökkenő km irány")
    return f"{towards} ({'jobb' if right else 'bal'} oldal)"


def _matching_segments(props: dict, segments: list[dict[str, Any]]) -> list[str]:
    """Labels of the segments that the event touches."""
    road = str(props.get("roadNumber") or "").replace(" ", "").upper()
    start, end = _km(props, "start"), _km(props, "end")
    if start is None:
        start = end
    if end is None:
        end = start
    out: list[str] = []
    for seg in segments:
        if seg["road"] != road:
            continue
        if seg["lo"] is not None and (
            start is None or max(start, end) < seg["lo"] or min(start, end) > seg["hi"]
        ):
            continue
        if seg["label"] not in out:
            out.append(seg["label"])
    return out


def _local(epoch: float) -> datetime:
    return datetime.fromtimestamp(epoch, _TZ)


def _coords(feature: dict) -> tuple[float, float] | None:
    props = feature.get("properties") or {}
    if props.get("centerY") is not None and props.get("centerX") is not None:
        return float(props["centerY"]), float(props["centerX"])
    coords = (feature.get("geometry") or {}).get("coordinates")
    while isinstance(coords, list) and coords and isinstance(coords[0], list):
        coords = coords[0]
    if isinstance(coords, list) and len(coords) >= 2:
        return float(coords[1]), float(coords[0])
    return None


def _details(props: dict, now: float) -> list[str]:
    out: list[str] = []
    sec = (props.get("secondaryType") or "").split(".")[-1]
    if MASODLAGOS.get(sec):
        out.append(MASODLAGOS[sec])
    restricted, lanes = props.get("numberOfLanesRestricted"), props.get("originalNumberOfLanes")
    if restricted and lanes:
        out.append(f"{restricted} sáv lezárva ({lanes} sávból)")
    elif props.get("constrictionType") == "CARRIAGEWAY_BLOCKED" or props.get("capacityRemaining") == 0:
        out.append("úttest lezárva")
    if props.get("temporarySpeedLimit"):
        out.append(f"{props['temporarySpeedLimit']} km/h sebességkorlátozás")
    if props.get("overallEndTimeEpoch"):
        end = _local(props["overallEndTimeEpoch"])
        same_day = end.date() == _local(now).date()
        out.append("várható vége " + end.strftime("%H:%M" if same_day else "%m.%d. %H:%M"))
    text = (props.get("generalPublicCommentHu") or props.get("titleHu") or props.get("description") or "").strip()
    if text:
        out.append(text)
    return out


def _km_from_hely(hely: str) -> float | None:
    match = re.search(r"(\d+(?:,\d+)?)\s*km", hely or "")
    return float(match.group(1).replace(",", ".")) if match else None


def parse_utinform(
    features_by_kind: dict[str, list[dict]],
    lat: float,
    lon: float,
    radius_km: float,
    now: float,
    obstructions: bool = True,
    segments: list[dict[str, Any]] | None = None,
    only_segments: bool = False,
) -> list[dict[str, Any]]:
    """Turn Útinform GeoJSON features into nearby event items.

    ``features_by_kind`` maps ``"accident"`` and ``"active"`` to feature lists.
    With ``only_segments`` the events on the given road segments are returned, at
    any distance; otherwise the ones within the radius.
    """
    items: list[dict[str, Any]] = []
    seen: set = set()
    for kind in ("accident", "active"):
        is_accident_feed = kind == "accident"
        for feature in features_by_kind.get(kind) or []:
            props = feature.get("properties") or {}
            rtype = props.get("situationRecordType") or ""
            accident = is_accident_feed or rtype == "ACCIDENT"
            # Ended more than 30 minutes ago but still listed
            if props.get("overallEndTimeEpoch") and now > props["overallEndTimeEpoch"] + 1800:
                continue
            # Forgotten accident: no end time and not updated for 3 hours
            if accident and not props.get("overallEndTimeEpoch"):
                version = (
                    props.get("situationRecordVersionTimeEpoch")
                    or props.get("publishDateEpoch")
                    or props.get("overallStartTimeEpoch")
                )
                if version and now - version > 3 * 3600:
                    continue
            if not accident:
                if not obstructions or rtype in KIHAGY:
                    continue
                # Long-standing restrictions are not news; keep the last 3 days only
                if props.get("overallStartTimeEpoch") and now - props["overallStartTimeEpoch"] > 3 * 86400:
                    continue
            point = _coords(feature)
            if not point:
                continue
            dist = distance_km(lat, lon, point[0], point[1])
            on_segments = _matching_segments(props, segments or [])
            wanted = bool(on_segments) if only_segments else dist <= radius_km
            if not wanted or props.get("id") in seen:
                continue
            seen.add(props.get("id"))
            road = props.get("roadNumber") or ""
            km = _km(props, "start")
            hely = (f"{road}. sz. út" if road.isdigit() else road) + (
                " " + f"{km:.1f}".replace(".", ",") + " km" if km is not None else ""
            )
            items.append(
                {
                    "id": str(props.get("id")),
                    "tipus": "Baleset" if accident else TIPUS.get(rtype, rtype.title()),
                    "baleset": accident,
                    "ut": props.get("roadName") or "",
                    "hely": hely.strip(),
                    "irany": direction_text(props),
                    "reszletek": _details(props, now),
                    "szakaszok": on_segments,
                    "tav_km": round(dist, 1),
                    "lat": round(point[0], 5),
                    "lon": round(point[1], 5),
                    "kezdet": _local(props["overallStartTimeEpoch"]).strftime("%m.%d. %H:%M")
                    if props.get("overallStartTimeEpoch")
                    else "",
                    "terkep": f"https://www.google.com/maps/search/?api=1&query={point[0]:.5f},{point[1]:.5f}",
                    "link": f"https://www.utinform.hu/hu/map?d=0&n=1&l=abc&v={point[1]:.5f},{point[0]:.5f},15",
                }
            )
    return group_items(items)


def _same_place(a: dict, b: dict) -> bool:
    ka, kb = _km_from_hely(a.get("hely")), _km_from_hely(b.get("hely"))
    if a.get("ut") and a.get("ut") == b.get("ut") and ka is not None and kb is not None:
        if abs(ka - kb) <= GROUP_KM:
            return True
    return distance_km(a["lat"], a["lon"], b["lat"], b["lon"]) <= GROUP_KM


def group_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge events at the same place (e.g. an accident and its investigation)."""
    groups: list[list[dict[str, Any]]] = []
    for item in items:
        for group in groups:
            if any(_same_place(item, other) for other in group):
                group.append(item)
                break
        else:
            groups.append([item])

    out: list[dict[str, Any]] = []
    for group in groups:
        group.sort(key=lambda x: not x["baleset"])
        main = dict(group[0])
        main["reszletek"] = list(main["reszletek"])
        main["szakaszok"] = list(dict.fromkeys(s for g in group for s in g["szakaszok"]))
        sides = {g["irany"] for g in group if g["irany"]}
        main["irany"] = sides.pop() if len(sides) == 1 else (BOTH_WAYS if sides else "")
        main["ids"] = [g["id"] for g in group]
        if len(group) > 1:
            kms = [k for k in (_km_from_hely(g["hely"]) for g in group) if k is not None]
            if kms:
                lo, hi = min(kms), max(kms)
                span = f"{lo:.1f}" if lo == hi else f"{lo:.1f}–{hi:.1f}"
                main["hely"] = re.sub(r"\d+(?:,\d+)?\s*km", span.replace(".", ",") + " km", main["hely"], count=1)
            main["kezdet"] = min((g["kezdet"] for g in group if g["kezdet"]), default="")
            main["tav_km"] = min(g["tav_km"] for g in group)
            main["baleset"] = any(g["baleset"] for g in group)
            for other in group[1:]:
                extra = other["reszletek"] or (
                    [other["tipus"].lower()] if other["tipus"] != main["tipus"] else []
                )
                for line in extra:
                    if line not in main["reszletek"]:
                        main["reszletek"].append(line)
        main["leiras"] = " · ".join(main["reszletek"])
        out.append(main)
    out.sort(key=lambda x: (not x["baleset"], x["tav_km"]))
    return out


# Sentences about which units turned out are noise for a card
_UNIT_RE = re.compile(
    r"tűzolt|egység|vonul|katasztrófavédelm|műveleti|erőgép|vízszállító|helyszínre érkez|oltj|oltás|mentő|rendőr|szakember",
    re.I,
)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def _event_date(value: str | None) -> str:
    try:
        return datetime.fromisoformat(value).strftime("%m.%d. %H:%M") if value else ""
    except ValueError:
        return ""


def parse_katved(html: str, lat: float, lon: float, radius_km: float) -> list[dict[str, Any]]:
    """Nearby events from the disaster-management (VÉSZ) event map page."""
    match = re.search(r"eventMessages:\s*(\[.*?\])\s*\}\);\s*</script>", html or "", re.S)
    events = json.loads(match.group(1)) if match else []
    items: list[dict[str, Any]] = []
    for event in events:
        try:
            elat, elon = (float(x) for x in (event.get("location") or "").split(",")[:2])
        except ValueError:
            continue
        dist = distance_km(lat, lon, elat, elon)
        if dist > radius_km:
            continue
        title = unquote_plus(event.get("msg_title") or "")
        detail = max(
            _clean(unquote_plus(event.get("msg_details") or "")),
            _clean(unquote_plus(event.get("msg_mobile") or "")),
            key=len,
        )
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", detail) if s.strip()]
        place = " ".join(s for s in sentences if not _UNIT_RE.search(s) and s.rstrip(".") != title.rstrip("."))
        items.append(
            {
                "id": str(event.get("event_id")),
                "tipus": event.get("mainCategoryName") or "",
                "cim": title,
                "leiras": detail,
                "helyszin": place,
                "hely": unquote_plus(event.get("address") or ""),
                "tav_km": round(dist, 1),
                "lat": round(elat, 5),
                "lon": round(elon, 5),
                "kezdet": _event_date(event.get("event_date")),
                "terkep": f"https://www.google.com/maps/search/?api=1&query={elat:.5f},{elon:.5f}",
                "link": f"https://www.katasztrofavedelem.hu/modules/vesz/esemeny/{event.get('event_id')}",
            }
        )
    items.sort(key=lambda x: x["tav_km"])
    return items


WORK_TYPES = {"CONSTRUCTIONWORKS": "Útépítés", "MAINTENANCEWORKS": "Útkarbantartás"}
# Last part of Útinform's secondaryType; what is missing here is simply not shown
WORK_DETAILS = {
    "BRIDGE": "híd",
    "BURIED_CABLES": "kábelfektetés",
    "BURIED_SERVICES": "közműépítés",
    "GAS_MAIN_WORK": "gázvezeték",
    "WATER_MAIN": "vízvezeték",
    "INTERCHANGE": "csomópont",
    "POTHOLEFILLINGWORK": "kátyúzás",
    "GAPFILLINGWORK": "hézagkiöntés",
    "TARINGWORK": "burkolatjavítás",
    "CRASH_BARRIER": "szalagkorlát",
    "ROADSIDE_EQUIPMENT": "út menti berendezések",
    "ROADSIDE_EMBANKMENT": "rézsű",
    "DRAINANDVERGEMAINTENANCE": "árok és padka",
    "TREECUTTINGWORK": "fakivágás",
    "VEGETATIONSURGERYWORK": "növényzet gondozása",
}


def duration_text(days: float) -> str:
    """``9 nap``, ``5 hét``, ``4 hónap``, ``2,5 év``."""
    if days < 1:
        return "1 napnál rövidebb"
    if days < 14:
        return f"{round(days)} nap"
    if days < 60:
        return f"{round(days / 7)} hét"
    if days < 700:
        return f"{round(days / 30.4)} hónap"
    return f"{round(days / 365.25, 1):g} év".replace(".", ",")


def _same_work(a: dict, b: dict) -> bool:
    """One project is often listed more than once; the two carriageways are kept apart."""
    if any(a[k] != b[k] for k in ("_road", "irany", "tipus", "tervezett")):
        return False
    if abs(a["_start"] - b["_start"]) > 31 * 86400:
        return False
    (a0, a1), (b0, b1) = a["_km"], b["_km"]
    return abs(a0 - b0) <= 1 and abs(a1 - b1) <= 1


def parse_works(
    active: list[dict],
    planned: list[dict],
    lat: float,
    lon: float,
    now: float,
    segments: list[dict[str, Any]],
    min_days: float = 0,
) -> list[dict[str, Any]]:
    """Running and planned road works on the segments: planned first, soonest first."""
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for feature in [*active, *planned]:
        props = feature.get("properties") or {}
        rtype = props.get("situationRecordType") or ""
        start, end = props.get("overallStartTimeEpoch"), props.get("overallEndTimeEpoch")
        # disId stays the same when Útinform publishes a new version of the record
        work_id = str(props.get("disId") or props.get("id"))
        if rtype not in WORK_TYPES or not start or work_id in seen or (end and end < now):
            continue
        # without an end date it is not a short job
        if end and (end - start) / 86400 < min_days:
            continue
        on_segments = _matching_segments(props, segments)
        point = _coords(feature)
        if not on_segments or not point:
            continue
        seen.add(work_id)
        road = str(props.get("roadNumber") or "")
        km = [k for k in (_km(props, "start"), _km(props, "end")) if k is not None]
        details = []
        restricted, lanes = props.get("numberOfLanesRestricted"), props.get("originalNumberOfLanes")
        if restricted and lanes:
            details.append(f"{restricted} sáv lezárva ({lanes} sávból)")
        if props.get("temporarySpeedLimit"):
            details.append(f"{props['temporarySpeedLimit']} km/h sebességkorlátozás")
        text = (props.get("generalPublicCommentHu") or props.get("titleHu") or props.get("description") or "").strip()
        if text:
            details.append(text)
        items.append(
            {
                "id": work_id,
                "ids": [work_id],
                "tipus": WORK_TYPES[rtype],
                "munka": WORK_DETAILS.get((props.get("secondaryType") or "").split(".")[-1], ""),
                "tervezett": start > now,
                "ut": props.get("roadName") or "",
                "irany": direction_text(props),
                "reszletek": details,
                "szakaszok": on_segments,
                "tav_km": round(distance_km(lat, lon, point[0], point[1]), 1),
                "lat": round(point[0], 5),
                "lon": round(point[1], 5),
                "terkep": f"https://www.google.com/maps/search/?api=1&query={point[0]:.5f},{point[1]:.5f}",
                "link": f"https://www.utinform.hu/hu/map?d=0&n=1&l=abcd&v={point[1]:.5f},{point[0]:.5f},13",
                "_road": road,
                "_km": (min(km), max(km)) if km else (0.0, 0.0),
                "_start": start,
                "_end": end,
            }
        )

    groups: list[dict[str, Any]] = []
    for item in items:
        for main in groups:
            if _same_work(main, item):
                main["ids"].append(item["id"])
                main["_km"] = (min(main["_km"][0], item["_km"][0]), max(main["_km"][1], item["_km"][1]))
                main["_start"] = min(main["_start"], item["_start"])
                main["_end"] = max(main["_end"], item["_end"]) if main["_end"] and item["_end"] else None
                main["munka"] = main["munka"] or item["munka"]
                main["tav_km"] = min(main["tav_km"], item["tav_km"])
                for key in ("reszletek", "szakaszok"):
                    main[key] += [v for v in item[key] if v not in main[key]]
                break
        else:
            groups.append(item)

    groups.sort(key=lambda x: (0, x["_start"]) if x["tervezett"] else (1, -x["_start"]))
    today = _local(now).date()
    for item in groups:
        road, (lo, hi) = item.pop("_road"), item.pop("_km")
        start, end = item.pop("_start"), item.pop("_end")
        span = f"{lo:.1f}" if f"{lo:.1f}" == f"{hi:.1f}" else f"{lo:.1f}–{hi:.1f}"
        item["hely"] = f"{road}. sz. út" if road.isdigit() else road
        item["hely"] += " " + span.replace(".", ",") + " km"
        item["kezdet"] = _local(start).strftime("%Y.%m.%d.")
        item["vege"] = _local(end).strftime("%Y.%m.%d.") if end else ""
        item["hossz_nap"] = round((end - start) / 86400, 1) if end else None
        item["hossz"] = duration_text((end - start) / 86400) if end else ""
        item["napok_mulva"] = max((_local(start).date() - today).days, 0)
        item["leiras"] = " · ".join(
            [f"{item['kezdet']} – {item['vege'] or '?'}" + (f" ({item['hossz']})" if end else ""), *item["reszletek"]]
        )
    return groups
