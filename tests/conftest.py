"""Shared fixtures."""

from typing import Any

from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry

from custom_components.target_utils.const import DOMAIN


async def setup_integration(
    hass: HomeAssistant, subentries_data: list[dict[str, Any]] | None = None
) -> MockConfigEntry:
    """Add and set up the integration."""
    entry = MockConfigEntry(
        domain=DOMAIN, title="Target Utils", subentries_data=subentries_data
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
