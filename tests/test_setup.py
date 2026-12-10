"""Test the config-entry setup wiring (entry.data passed to the feed)."""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ha_stub

ha_stub.install()

init_mod = ha_stub.load_package()


class TestSetupEntry(unittest.IsolatedAsyncioTestCase):
    async def test_setup_entry_passes_entry_data_to_feed(self):
        hass = MagicMock()

        async def _noop(*args, **kwargs):
            return True

        hass.config_entries.async_forward_entry_setups = _noop

        entry = MagicMock()
        entry.entry_id = "test"
        entry.data = {"source": "file", "filename": "www/gtfs2/x.json"}
        entry.options = {}

        result = await init_mod.async_setup_entry(hass, entry)
        self.assertTrue(result)
        feed = entry.runtime_data._feed
        self.assertEqual(feed._filename, "www/gtfs2/x.json")


if __name__ == "__main__":
    unittest.main()
