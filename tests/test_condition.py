"""Test the entities_in_state condition."""

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import condition
from homeassistant.helpers import entity_registry as er
import probatio as vol
import pytest

from .common import add_area, add_entity, add_group
from .conftest import setup_integration

CONDITION = "target_utils.entities_in_state"


async def _condition(
    hass: HomeAssistant, target: dict[str, Any], **options: Any
) -> condition.ConditionChecker:
    config = {"condition": CONDITION, "target": target, "options": options}
    config = await condition.async_validate_condition_config(hass, config)
    return await condition.async_from_config(hass, config)


def _lights(hass: HomeAssistant, area: str, *states: str) -> None:
    for index, state in enumerate(states):
        entity_id = add_entity(hass, f"light_{index}", area_id=area)
        hass.states.async_set(entity_id, state)


@pytest.mark.parametrize(
    ("bounds", "expected"),
    [
        ({}, True),
        ({"at_least": 2}, True),
        ({"at_least": 3}, False),
        ({"at_most": 1}, False),
        ({"at_most": 2}, True),
        ({"at_least": 2, "at_most": 2}, True),
        ({"at_least": 0, "at_most": 0}, False),
    ],
)
async def test_bounds(
    hass: HomeAssistant, bounds: dict[str, int], expected: bool
) -> None:
    """Two lights of three are on."""
    await setup_integration(hass)
    area = add_area(hass, "Kitchen")
    _lights(hass, area, "on", "on", "off")

    check = await _condition(hass, {"area_id": area}, state="on", **bounds)

    assert check.async_check() is expected


async def test_selection(hass: HomeAssistant) -> None:
    """Several states, a domain, an exclude block and missing entities."""
    await setup_integration(hass)
    area = add_area(hass, "Kitchen")
    _lights(hass, area, "on", "off", "unavailable")
    add_entity(hass, "plug", domain="switch", area_id=area)
    target = {
        "area_id": area,
        "entity_id": ["light.gone"],
        "exclude": {"entity_id": "light.light_0"},
    }

    check = await _condition(
        hass, target, state=["on", "off", "unavailable"], domain="light", at_least=2
    )
    assert check.async_check() is True
    check = await _condition(
        hass, target, state=["on", "off", "unavailable"], domain="light", at_least=3
    )
    assert check.async_check() is False


async def test_groups(hass: HomeAssistant) -> None:
    """A group counts as its members, or as itself."""
    await setup_integration(hass)
    hass.states.async_set("light.one", "on")
    hass.states.async_set("light.two", "on")
    await add_group(hass, "light.room", ["light.one", "light.two"])
    target = {"entity_id": "light.room"}

    check = await _condition(hass, target, state="on", at_least=2)
    assert check.async_check() is True
    check = await _condition(hass, target, state="on", at_least=2, expand_group=False)
    assert check.async_check() is False


async def test_track_changes(hass: HomeAssistant) -> None:
    """Changes of the selection and of its states are reported, until unloaded."""
    await setup_integration(hass)
    area = add_area(hass, "Kitchen")
    _lights(hass, area, "off")
    check = await _condition(hass, {"area_id": area}, state="on")
    assert check.needs_polling is False
    changes: list[bool | None] = []
    stop = await check.async_track_changes(lambda: changes.append(check.async_check()))

    async def reported() -> list[bool | None]:
        await hass.async_block_till_done()
        result = list(changes)
        changes.clear()
        return result

    assert await reported() == []

    hass.states.async_set("light.light_0", "on")
    assert await reported() == [True]

    er.async_get(hass).async_update_entity("light.light_0", area_id=None)
    assert await reported() == [False]
    hass.states.async_set("light.light_0", "off")
    assert await reported() == []

    add_entity(hass, "new", area_id=area)
    assert True in await reported()

    stop()
    hass.states.async_set("light.new", "off")
    er.async_get(hass).async_update_entity("light.new", area_id=None)
    assert await reported() == []
    check.async_unload()


@pytest.mark.parametrize(
    "config",
    [
        {"target": {"area_id": "a"}},
        {"target": {"area_id": "a"}, "options": {}},
        {"target": {"area_id": "a"}, "options": {"state": []}},
        {"target": {"area_id": "a"}, "options": {"state": True}},
        {"target": {"area_id": "a"}, "options": {"state": "on", "at_least": -1}},
        {"target": {"area_id": "a"}, "options": {"state": "on", "at_most": 0}},
        {
            "target": {"area_id": "a"},
            "options": {"state": "on", "at_least": 3, "at_most": 2},
        },
        {"target": {}, "options": {"state": "on"}},
        {"target": {"entity_id": "all"}, "options": {"state": "on"}},
        {"options": {"state": "on"}},
    ],
)
async def test_invalid(hass: HomeAssistant, config: dict[str, Any]) -> None:
    """A target and a state are required, and the bounds are checked."""
    await setup_integration(hass)

    with pytest.raises(vol.Invalid):
        await condition.async_validate_condition_config(
            hass, {"condition": CONDITION, **config}
        )
