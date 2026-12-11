"""Constants for the gtfs2_trains integration."""

from datetime import timedelta
from typing import Final

DOMAIN: Final = "gtfs2_trains"

CONF_SOURCE = "source"
CONF_FILENAME = "filename"
CONF_CONTENT = "content"
CONF_URL = "url"
CONF_REMOVE_STALE = "remove_stale_entities"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL: Final = timedelta(seconds=30)
DEFAULT_REMOVE_STALE: Final = True

SOURCE: Final = "gtfs2_trains"

SIGNAL_DELETE_ENTITY: Final = "gtfs2_trains_delete_{}"
SIGNAL_UPDATE_ENTITY: Final = "gtfs2_trains_update_{}"
