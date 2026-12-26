"""Test the config flows."""

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .common import get_state
from .conftest import setup_integration


async def test_install_once(hass: HomeAssistant) -> None:
    """The integration is added once."""
    result = await hass.config_entries.flow.async_init(
        "target_utils", context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    result = await hass.config_entries.flow.async_init(
        "target_utils", context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT


async def test_target_sensor(hass: HomeAssistant) -> None:
    """A target sensor is added, changed and removed."""
    entry = await setup_integration(hass)

    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "target"), context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": "Watched", "target": {}}
    )
    assert result["errors"] == {"target": "empty_target"}

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": "Watched", "target": {"entity_id": ["light.a"]}}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert get_state(hass, "sensor.watched").state == "1"

    subentry_id = next(iter(entry.subentries))
    result = await entry.start_subentry_reconfigure_flow(hass, subentry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"name": "Watched", "target": {"entity_id": ["light.a", "light.b"]}},
    )
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert get_state(hass, "sensor.watched").state == "2"

    assert hass.config_entries.async_remove_subentry(entry, subentry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.watched") is None
