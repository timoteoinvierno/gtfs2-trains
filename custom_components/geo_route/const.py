"""Constants for the geo_route integration."""

from datetime import timedelta
from typing import Final

DOMAIN: Final = "geo_route"

CONF_SOURCE = "source"
CONF_FILENAME = "filename"
CONF_CONTENT = "content"
CONF_URL = "url"
CONF_REMOVE_STALE = "remove_stale_entities"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL: Final = timedelta(seconds=30)
DEFAULT_REMOVE_STALE: Final = True

SOURCE: Final = "geo_route"

SIGNAL_DELETE_ENTITY: Final = "geo_route_delete_{}"
SIGNAL_UPDATE_ENTITY: Final = "geo_route_update_{}"
