"""Config flow, setup and new-event tests (needs pytest-homeassistant-custom-component).

The test instance runs in English, so the entity ids are the English ones; on a
Hungarian Home Assistant they are e.g. sensor.kozeli_esemenyek_kozuti_esemenyek.
"""
import copy
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.kozeli_esemenyek.const import CARD_URL, DOMAIN, EVENT_NEW, EVENT_NEW_WORK
from custom_components.kozeli_esemenyek.api import SourceError

from ..fixtures import HOME, KATVED_HTML, NOW, UTINFORM, feature

STATE = {"utinform": UTINFORM}


async def _fake_utinform(self):
    return copy.deepcopy(STATE["utinform"])


async def _fake_katved(self):
    return KATVED_HTML


@pytest.fixture
def mock_api():
    with patch(
        "custom_components.kozeli_esemenyek.api.EventsClient.async_get_utinform", _fake_utinform
    ), patch(
        "custom_components.kozeli_esemenyek.api.EventsClient.async_get_katved_html", _fake_katved
    ), patch("custom_components.kozeli_esemenyek.coordinator.time.time", return_value=NOW):
        STATE["utinform"] = UTINFORM
        yield


async def _setup(hass: HomeAssistant, **extra):
    hass.config.latitude, hass.config.longitude = HOME
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    user = {
        "use_home": True,
        "sources": ["utinform", "katved"],
        "road_radius": 15,
        "katved_radius": 7,
        "obstructions": True,
        "scan_interval": 5,
        **extra,
    }
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user)
    await hass.async_block_till_done()
    return result


async def test_setup_home(hass: HomeAssistant, mock_api):
    result = await _setup(hass)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Közeli események"
    assert "location" not in result["options"]  # nothing stored when the home zone is used

    road = hass.states.get("sensor.kozeli_esemenyek_road_events")
    kat = hass.states.get("sensor.kozeli_esemenyek_disaster_management_events")
    acc = hass.states.get("binary_sensor.kozeli_esemenyek_accident_nearby")
    assert road.state == "2"
    assert road.attributes["balesetek"] == 1
    assert road.attributes["ids"] == ["acc-1", "auth-1", "veh-1"]
    assert kat.state == "1"
    assert acc.state == "on"
    assert acc.attributes["darab"] == 1


async def test_custom_location(hass: HomeAssistant, mock_api):
    # a point far from every event
    result = await _setup(hass, use_home=False, location={"latitude": 46.0, "longitude": 21.0})
    assert result["options"]["location"] == {"latitude": 46.0, "longitude": 21.0}
    assert hass.states.get("sensor.kozeli_esemenyek_road_events").state == "0"
    assert hass.states.get("binary_sensor.kozeli_esemenyek_accident_nearby").state == "off"


async def test_no_sources_error(hass: HomeAssistant, mock_api):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"use_home": True, "sources": [], "road_radius": 15, "katved_radius": 7, "obstructions": True, "scan_interval": 5},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"sources": "no_sources"}


async def test_new_event_fired_once(hass: HomeAssistant, mock_api):
    events = []
    hass.bus.async_listen(EVENT_NEW, lambda e: events.append(e.data))
    await _setup(hass)
    assert events == []  # nothing on startup

    entry = hass.config_entries.async_entries(DOMAIN)[0]
    coordinator = entry.runtime_data
    new = copy.deepcopy(UTINFORM)
    f = copy.deepcopy(new["accident"][0])
    f["properties"]["id"] = "acc-2"
    f["properties"]["centerY"], f["properties"]["centerX"] = 47.52, 19.10
    f["properties"]["roadNumber"], f["properties"]["roadName"] = "3", "M3 autópálya"
    new["accident"].append(f)
    STATE["utinform"] = new
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert [e["id"] for e in events] == ["acc-2"]
    assert events[0]["baleset"] is True and events[0]["forras"] == "utinform"

    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert len(events) == 1  # not repeated


async def test_options_change_location(hass: HomeAssistant, mock_api):
    await _setup(hass)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"use_home": False, "location": {"latitude": 46.0, "longitude": 21.0}, "sources": ["utinform"],
         "road_radius": 15, "katved_radius": 7, "obstructions": True, "scan_interval": 5},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert hass.states.get("sensor.kozeli_esemenyek_road_events").state == "0"


async def test_card_served(hass: HomeAssistant, hass_client, mock_api):
    await _setup(hass)
    client = await hass_client()
    resp = await client.get(CARD_URL)
    assert resp.status == 200
    assert "kozeli-esemenyek-card" in await resp.text()



SEGMENT_SENSOR = "sensor.kozeli_esemenyek_road_segment_events"


async def test_segments(hass: HomeAssistant, mock_api):
    events = []
    hass.bus.async_listen(EVENT_NEW, lambda e: events.append(e.data))
    result = await _setup(hass, segments=["Balaton: M7 0-110", " ", "3"])
    assert result["options"]["segments"] == ["Balaton: M7 0-110", "3"]
    state = hass.states.get(SEGMENT_SENSOR)
    assert state.state == "1"  # veh-1 on road 3
    assert state.attributes["szakaszok"] == {"Balaton": 0, "3. sz. út": 1}

    new = copy.deepcopy(UTINFORM)
    new["accident"].append(feature("m7-1", "ACCIDENT", 46.92, 18.12, road="M7", km=100, m=0))  # far from home
    new["accident"].append(feature("r3-1", "ACCIDENT", 47.52, 19.10, road="3", km=8, m=0))  # nearby and on a segment
    STATE["utinform"] = new
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert {(e["id"], e["forras"]) for e in events} == {("m7-1", "szakasz"), ("r3-1", "utinform")}
    assert len(events) == 2
    assert hass.states.get(SEGMENT_SENSOR).state == "3"
    assert hass.states.get("binary_sensor.kozeli_esemenyek_accident_nearby").attributes["darab"] == 2

    # emptied in the options: the watched segments are gone
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"use_home": True, "sources": ["utinform"], "road_radius": 15, "katved_radius": 7, "obstructions": True, "scan_interval": 5},
    )
    await hass.async_block_till_done()
    assert result["data"]["segments"] == []


@pytest.mark.parametrize(
    ("sources", "segments", "error"),
    [(["utinform"], ["Siófok-Budapest"], "invalid_segment"), (["katved"], ["M7"], "segments_need_utinform")],
)
async def test_segment_errors(hass: HomeAssistant, mock_api, sources, segments, error):
    result = await _setup(hass, sources=sources, segments=segments)
    assert result["errors"] == {"segments": error}


async def test_no_segment_sensor_without_segments(hass: HomeAssistant, mock_api):
    await _setup(hass)
    assert hass.states.get(SEGMENT_SENSOR) is None


WORKS_SENSOR = "sensor.kozeli_esemenyek_road_works"


def _work(fid, start, end):
    return feature(
        fid, "CONSTRUCTIONWORKS", 47.7, 19.6, road="M3", km=50, m=0, disId=fid,
        overallStartTimeEpoch=NOW + start * 86400, overallEndTimeEpoch=NOW + end * 86400,
    )


async def test_works(hass: HomeAssistant, mock_api):
    works, incidents = [], []
    hass.bus.async_listen(EVENT_NEW_WORK, lambda e: works.append(e.data))
    hass.bus.async_listen(EVENT_NEW, lambda e: incidents.append(e.data))
    planned = {"result": SourceError("down")}

    async def _planned(self):
        if isinstance(planned["result"], Exception):
            raise planned["result"]
        return planned["result"]

    with patch("custom_components.kozeli_esemenyek.api.EventsClient.async_get_planned", _planned):
        await _setup(hass, segments=["M3"], works=True)
        coordinator = hass.config_entries.async_entries(DOMAIN)[0].runtime_data
        # the planned list is down: the accidents are still there
        assert hass.states.get(WORKS_SENSOR).state == "unknown"
        assert hass.states.get("sensor.kozeli_esemenyek_road_events").state == "2"

        # the first successful read is not news
        planned["result"] = [_work("w1", 5, 40)]
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert hass.states.get(WORKS_SENSOR).state == "1"
        assert works == []

        planned["result"] = [_work("w1", 5, 40), _work("w2", 60, 90)]
        await coordinator.async_refresh()
        await coordinator.async_refresh()
        await hass.async_block_till_done()
    assert [w["id"] for w in works] == ["w2"]
    assert incidents == []
    state = hass.states.get(WORKS_SENSOR)
    assert (state.state, state.attributes["tervezett"], state.attributes["folyamatban"]) == ("2", 2, 0)
    assert state.attributes["szakaszok"] == {"M3": 2}


async def test_works_off_by_default(hass: HomeAssistant, mock_api):
    await _setup(hass, segments=["M3"])
    assert hass.states.get(WORKS_SENSOR) is None


async def test_works_need_segments(hass: HomeAssistant, mock_api):
    result = await _setup(hass, works=True)
    assert result["errors"] == {"segments": "works_need_segments"}
