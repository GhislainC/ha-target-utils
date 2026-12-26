"""Test the target sensors."""

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr

from .common import add_area, add_entity, add_group, get_state
from .conftest import setup_integration


def _subentry(target: dict[str, Any], **data: Any) -> dict[str, Any]:
    return {
        "subentry_type": "target",
        "title": "Watched",
        "unique_id": None,
        "data": {
            "target": target,
            "expand_group": True,
            "primary_entities_only": True,
            "domain": [],
            **data,
        },
    }


def _entities(hass: HomeAssistant) -> list[str]:
    state = get_state(hass, "sensor.watched")
    assert state.state == str(len(state.attributes["entity_id"]))
    return state.attributes["entity_id"]


async def test_follows_areas_and_labels(hass: HomeAssistant) -> None:
    """The sensor follows the registries and never counts itself."""
    area = add_area(hass, "Kitchen")
    label = lr.async_get(hass).async_create("Night").label_id
    add_entity(hass, "ceiling", area_id=area)
    await setup_integration(hass, [_subentry({"area_id": [area], "label_id": [label]})])
    assert _entities(hass) == ["light.ceiling"]

    add_entity(hass, "bedside", labels={label})
    await hass.async_block_till_done()
    assert _entities(hass) == ["light.bedside", "light.ceiling"]

    er.async_get(hass).async_update_entity("sensor.watched", area_id=area)
    er.async_get(hass).async_update_entity("light.ceiling", area_id=None)
    await hass.async_block_till_done()
    assert _entities(hass) == ["light.bedside"]


async def test_follows_groups(hass: HomeAssistant) -> None:
    """The sensor follows groups which load later or change."""
    await setup_integration(hass, [_subentry({"entity_id": ["light.late"]})])
    assert _entities(hass) == ["light.late"]

    group = await add_group(hass, "light.late", ["light.one"])
    assert _entities(hass) == ["light.one"]

    await group.async_remove()
    await hass.async_block_till_done()
    assert _entities(hass) == ["light.late"]


async def test_follows_all(hass: HomeAssistant) -> None:
    """The sensor follows every entity of a domain."""
    hass.states.async_set("light.first", "on")
    await setup_integration(hass, [_subentry({"entity_id": "all"}, domain=["light"])])
    assert _entities(hass) == ["light.first"]

    hass.states.async_set("light.second", "on")
    await hass.async_block_till_done()
    assert _entities(hass) == ["light.first", "light.second"]

    hass.states.async_remove("light.first")
    await hass.async_block_till_done()
    assert _entities(hass) == ["light.second"]


async def test_unload(hass: HomeAssistant) -> None:
    """The sensors are unloaded with the integration."""
    entry = await setup_integration(hass, [_subentry({"entity_id": ["light.a"]})])

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert get_state(hass, "sensor.watched").state == "unavailable"
