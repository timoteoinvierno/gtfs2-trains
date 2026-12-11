"""Import one gtfs2_trains module without a Home Assistant install.

The component's modules import homeassistant at module level. Installing the
full homeassistant package is a heavy pin for tests whose subject is the
integration's own logic (GeoJSON parsing, feature bookkeeping), so a handful of
homeassistant modules are registered as stubs and the wanted module is loaded
under a synthetic package whose relative imports still resolve.

If homeassistant is actually installed, install() steps aside.
"""

from __future__ import annotations

import sys
import types
import importlib
import importlib.util
from importlib import import_module
from pathlib import Path

COMPONENT_DIR = Path(__file__).resolve().parents[1] / "custom_components" / "gtfs2_trains"
_PACKAGE_NAME = "custom_components.gtfs2_trains"


class _MissingAttribute(types.ModuleType):
    """Raise on attribute access instead of pretending plausibly."""

    def __getattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        raise AttributeError(f"ha_stub reached unstubbed {self.__name__}.{name}")


def _stub(name: str) -> types.ModuleType:
    module = _MissingAttribute(name)
    module.__path__ = []
    sys.modules[name] = module
    return module


def install() -> None:
    """Register minimal homeassistant stubs if not really installed."""
    try:
        import_module("homeassistant.core")
        return  # real HA installed, leave it alone
    except ImportError:
        pass

    for name in [
        "homeassistant",
        "homeassistant.components",
        "homeassistant.components.geo_location",
        "homeassistant.config_entries",
        "homeassistant.const",
        "homeassistant.core",
        "homeassistant.exceptions",
        "homeassistant.helpers",
        "homeassistant.helpers.dispatcher",
        "homeassistant.helpers.entity",
        "homeassistant.helpers.entity_platform",
        "homeassistant.helpers.event",
        "homeassistant.util",
    ]:
        mod = _stub(name)
        if name == "homeassistant.components.geo_location":
            class GeolocationEvent:
                """Empty stand-in matching the real base class surface."""
                _attr_source = ""
                _attr_latitude = None
                _attr_longitude = None
                _attr_distance = None
                _attr_name = ""
                _attr_unique_id = ""
                _attr_should_poll = False

                def __init__(self):
                    self.hass = None

            mod.GeolocationEvent = GeolocationEvent
        if name == "homeassistant.const":
            class Platform:
                GEO_LOCATION = "geo_location"
            mod.ATTR_LATITUDE = "latitude"
            mod.ATTR_LONGITUDE = "longitude"
            mod.Platform = Platform
            mod.ATTR_LATITUDE = "latitude"
            mod.ATTR_LONGITUDE = "longitude"
            mod.ATTR_EXTERNAL_ID = "external_id"
        if name == "homeassistant.core":
            class HomeAssistant:  # minimal
                pass
            class Event:
                def __init__(self, data=None):
                    self.data = data or {}
            class ServiceCall:
                def __init__(self, data=None):
                    self.data = data or {}
            mod.HomeAssistant = HomeAssistant
            mod.Event = Event
            mod.ServiceCall = ServiceCall
            def callback(func):
                return func
            mod.callback = callback
        if name == "homeassistant.helpers.entity":
            class Entity:
                pass
            mod.Entity = Entity
        if name == "homeassistant.helpers.entity_platform":
            class AddConfigEntryEntitiesCallback:
                pass
            mod.AddConfigEntryEntitiesCallback = AddConfigEntryEntitiesCallback
        if name == "homeassistant.helpers.dispatcher":
            def async_dispatcher_connect(hass, signal, target):
                return lambda: None
            def async_dispatcher_send(hass, signal, *args):
                pass
            mod.async_dispatcher_connect = async_dispatcher_connect
            mod.async_dispatcher_send = async_dispatcher_send
        if name == "homeassistant.helpers.event":
            def async_track_time_interval(hass, action, interval):
                return lambda: None
            mod.async_track_time_interval = async_track_time_interval
        if name == "homeassistant.exceptions":
            class HomeAssistantError(Exception):
                pass
            mod.HomeAssistantError = HomeAssistantError
        if name == "homeassistant.config_entries":
            class ConfigEntry:
                entry_id = "test_entry"
            mod.ConfigEntry = ConfigEntry
        if name == "homeassistant.components":
            # make components.gtfs2_trains importable as the real package
            pass


def load(module_name: str):
    """Import a component module under the synthetic package."""
    install()
    _ensure_package()
    return import_module(f"{_PACKAGE_NAME}.{module_name}")


def _ensure_package():
    """Register custom_components and the component package in sys.modules."""
    parent = sys.modules.get("custom_components")
    if parent is None:
        parent = types.ModuleType("custom_components")
        parent.__path__ = []
        sys.modules["custom_components"] = parent
    if _PACKAGE_NAME not in sys.modules:
        pkg = types.ModuleType(_PACKAGE_NAME)
        pkg.__path__ = [str(COMPONENT_DIR)]
        pkg.__package__ = _PACKAGE_NAME
        sys.modules[_PACKAGE_NAME] = pkg


def load_package():
    """Import the component package __init__ itself (setup wiring)."""
    install()
    _ensure_package()
    # Force a fresh load of the real __init__, overriding any pre-registered
    # stub, and run it as the package module.
    spec = importlib.util.spec_from_file_location(
        _PACKAGE_NAME, COMPONENT_DIR / "__init__.py",
        submodule_search_locations=[str(COMPONENT_DIR)],
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[_PACKAGE_NAME] = module
    spec.loader.exec_module(module)
    return module
