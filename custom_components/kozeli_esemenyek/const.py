"""Constants for the Közeli események integration."""
from __future__ import annotations

DOMAIN = "kozeli_esemenyek"
VERSION = "0.4.0"
TIMEZONE = "Europe/Budapest"
USER_AGENT = f"Mozilla/5.0 (compatible; HomeAssistant-kozeli_esemenyek/{VERSION})"

UTINFORM_URL = "https://www.utinform.hu/api/public/situations/{path}"
KATVED_URL = "https://www.katasztrofavedelem.hu/modules/vesz/esemenyterkep"

CONF_USE_HOME = "use_home"
CONF_LOCATION = "location"
CONF_ROAD_RADIUS = "road_radius"
CONF_KATVED_RADIUS = "katved_radius"
CONF_SOURCES = "sources"
CONF_SEGMENTS = "segments"
CONF_WORKS = "works"
CONF_WORKS_MIN_DAYS = "works_min_days"
CONF_OBSTRUCTIONS = "obstructions"
CONF_SCAN_INTERVAL = "scan_interval"

SOURCE_UTINFORM = "utinform"
SOURCE_KATVED = "katved"
SOURCE_SEGMENTS = "szakasz"  # Útinform events on the watched road segments
SOURCE_WORKS = "utmunka"  # running and planned road works on the watched segments
SOURCES = [SOURCE_UTINFORM, SOURCE_KATVED]

DEFAULT_ROAD_RADIUS = 15  # km
DEFAULT_KATVED_RADIUS = 7  # km
DEFAULT_WORKS_MIN_DAYS = 2  # shorter jobs (pothole filling etc.) are left out
DEFAULT_SCAN_INTERVAL = 5  # minutes
MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 60
MAX_ITEMS = 15

EVENT_NEW = f"{DOMAIN}_uj_esemeny"
EVENT_NEW_WORK = f"{DOMAIN}_uj_utmunka"
CARD_URL = f"/{DOMAIN}/kozeli-esemenyek-card.js"
