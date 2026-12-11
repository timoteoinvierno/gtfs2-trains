"""Tests for the refresh service / event trigger wiring."""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ha_stub

ha_stub.install()

init_mod = ha_stub.load_package()

from homeassistant.core import Event as _Event, ServiceCall as _ServiceCall


class FakeEntry:
    def __init__(self, entry_id, title):
        self.entry_id = entry_id
        self.runtime_data = None
        self.data = {"source": "file", "filename": f"www/gtfs2/{title}.json"}
        self.options = {}


class FakeFeed:
    def __init__(self, title):
        self._title = title

    @property
    def title(self):
        return self._title

    async def async_get_features(self):
        return []


class FakeManager:
    def __init__(self, entry_id, title):
        self.entry_id = entry_id
        self._feed = FakeFeed(title)
        self.update_count = 0

    async def async_update(self):
        self.update_count += 1


class TestRefreshService(unittest.IsolatedAsyncioTestCase):
    def _setup(self):
        services = {}
        events = []
        hass = MagicMock()
        hass.config_entries.async_entries.return_value = []
        hass.services.async_register.side_effect = lambda domain, name, handler, schema=None: services.__setitem__(name, handler)
        hass.bus.async_listen.side_effect = lambda event, handler: events.append((event, handler))
        return hass, services, events

    async def test_refresh_all(self):
        hass, services, events = self._setup()
        await init_mod.async_setup(hass, {})
        m1, m2 = FakeManager("e1", "route1"), FakeManager("e2", "route2")
        e1, e2 = FakeEntry("e1", "route1"), FakeEntry("e2", "route2")
        e1.runtime_data, e2.runtime_data = m1, m2
        hass.config_entries.async_entries.return_value = [e1, e2]

        await services["refresh"](_ServiceCall({}))
        self.assertEqual(m1.update_count, 1)
        self.assertEqual(m2.update_count, 1)

    async def test_refresh_by_title(self):
        hass, services, events = self._setup()
        await init_mod.async_setup(hass, {})
        m1, m2 = FakeManager("e1", "route1"), FakeManager("e2", "route2")
        e1, e2 = FakeEntry("e1", "route1"), FakeEntry("e2", "route2")
        e1.runtime_data, e2.runtime_data = m1, m2
        hass.config_entries.async_entries.return_value = [e1, e2]

        await services["refresh"](_ServiceCall({"title": "route2"}))
        self.assertEqual(m1.update_count, 0)
        self.assertEqual(m2.update_count, 1)

    async def test_event_triggers_all(self):
        hass, services, events = self._setup()
        await init_mod.async_setup(hass, {})
        m1 = FakeManager("e1", "route1")
        e1 = FakeEntry("e1", "route1")
        e1.runtime_data = m1
        hass.config_entries.async_entries.return_value = [e1]

        event_name, handler = events[0]
        self.assertEqual(event_name, "gtfs2_trains_refresh")
        await handler(_Event({}))
        self.assertEqual(m1.update_count, 1)


if __name__ == "__main__":
    unittest.main()
