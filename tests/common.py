"""Test helpers."""

from typing import Any

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.group import GenericGroup
from homeassistant.helpers.template import Template
from pytest_homeassistant.common import MockEntity, MockEntityPlatform


def render(hass: HomeAssistant, template: str, **variables: Any) -> Any:
    """Render a template."""
    return Template(template, hass).async_render(variables)


def get_state(hass: HomeAssistant, entity_id: str) -> State:
    """Return the state of an entity which must exist."""
    state = hass.states.get(entity_id)
    assert state is not None
    return state


def add_entity(
    hass: HomeAssistant, unique_id: str, domain: str = "light", **updates: Any
) -> str:
    """Add a registry entry with a state, and return its entity ID."""
    registry = er.async_get(hass)
    entry = registry.async_get_or_create(
        domain, "test", unique_id, suggested_object_id=unique_id
    )
    if updates:
        entry = registry.async_update_entity(entry.entity_id, **updates)
    hass.states.async_set(entry.entity_id, "on")
    return entry.entity_id


def add_area(hass: HomeAssistant, name: str, **kwargs: Any) -> str:
    """Add an area and return its ID."""
    return ar.async_get(hass).async_create(name, **kwargs).id


async def add_group(
    hass: HomeAssistant, entity_id: str, members: list[str]
) -> MockEntity:
    """Add a group entity."""
    domain = entity_id.split(".")[0]
    platform = MockEntityPlatform(hass, domain=domain, platform_name="test")
    entity = MockEntity(entity_id=entity_id, unique_id=entity_id)
    entity.group = GenericGroup(entity, members)
    await platform.async_add_entities([entity])
    await hass.async_block_till_done()
    return entity
