"""Test the entities_changed trigger."""

from typing import Any

from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.group import GenericGroup
from homeassistant.helpers.trigger import async_validate_trigger_config
from homeassistant.setup import async_setup_component
import probatio as vol
import pytest
from pytest_homeassistant.common import async_mock_service

from .common import add_area, add_entity, add_group, get_state
from .conftest import setup_integration

TRIGGER = "target_utils.entities_changed"


async def _automate(
    hass: HomeAssistant, target: dict[str, Any], **options: Any
) -> list[ServiceCall]:
    """Set up an automation using the trigger, and return the calls it makes."""
    calls = async_mock_service(hass, "test", "changed")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "alias": "Watch",
                "triggers": {"trigger": TRIGGER, "target": target, "options": options},
                "actions": {
                    "action": "test.changed",
                    "data": {
                        "added": "{{ trigger.added }}",
                        "removed": "{{ trigger.removed }}",
                    },
                },
            }
        },
    )
    await hass.async_block_till_done()
    return calls


async def _changes(
    hass: HomeAssistant, calls: list[ServiceCall]
) -> list[tuple[list[str], list[str]]]:
    """Return the changes reported since the last time."""
    await hass.async_block_till_done()
    changes = [(call.data["added"], call.data["removed"]) for call in calls]
    calls.clear()
    return changes


async def test_areas_and_labels(hass: HomeAssistant) -> None:
    """The trigger reports what joins and leaves, and only that."""
    await setup_integration(hass)
    area = add_area(hass, "Kitchen")
    label = lr.async_get(hass).async_create("Night").label_id
    add_entity(hass, "ceiling", area_id=area)
    calls = await _automate(hass, {"area_id": area, "label_id": label})
    assert await _changes(hass, calls) == []

    add_entity(hass, "bedside", labels={label})
    assert await _changes(hass, calls) == [(["light.bedside"], [])]

    er.async_get(hass).async_update_entity("light.ceiling", area_id=None)
    assert await _changes(hass, calls) == [([], ["light.ceiling"])]

    # Neither a state nor an unrelated registry change
    hass.states.async_set("light.bedside", "off")
    er.async_get(hass).async_update_entity("light.bedside", name="Bedside")
    add_entity(hass, "elsewhere")
    assert await _changes(hass, calls) == []


async def test_domain_and_exclude(hass: HomeAssistant) -> None:
    """Only the selected entities are reported."""
    await setup_integration(hass)
    area = add_area(hass, "Kitchen")
    calls = await _automate(
        hass,
        {"area_id": area, "exclude": {"entity_id": "light.excluded"}},
        domain="light",
    )

    add_entity(hass, "plug", domain="switch", area_id=area)
    add_entity(hass, "excluded", area_id=area)
    assert await _changes(hass, calls) == []

    add_entity(hass, "ceiling", area_id=area)
    assert await _changes(hass, calls) == [(["light.ceiling"], [])]


async def test_group_members(hass: HomeAssistant) -> None:
    """New members of a group are reported."""
    await setup_integration(hass)
    group = await add_group(hass, "light.room", ["light.one"])
    calls = await _automate(hass, {"entity_id": "light.room"})

    assert isinstance(group.group, GenericGroup)
    group.group.member_entity_ids = ["light.one", "light.two"]
    group.async_write_ha_state()
    assert await _changes(hass, calls) == [(["light.two"], [])]


async def test_group_not_expanded(hass: HomeAssistant) -> None:
    """A group which is not expanded stays itself, whatever its members."""
    await setup_integration(hass)
    group = await add_group(hass, "light.room", ["light.one"])
    calls = await _automate(hass, {"entity_id": "light.room"}, expand_group=False)

    assert isinstance(group.group, GenericGroup)
    group.group.member_entity_ids = ["light.one", "light.two"]
    group.async_write_ha_state()
    assert await _changes(hass, calls) == []


async def test_group_reload(hass: HomeAssistant) -> None:
    """A registered group which is reloaded reports nothing, but its new members."""
    await setup_integration(hass)
    entry = er.async_get(hass).async_get_or_create(
        "light", "test", "light.room", suggested_object_id="room"
    )
    group = await add_group(hass, entry.entity_id, ["light.one"])
    calls = await _automate(hass, {"entity_id": "light.room"})

    await group.async_remove()
    await hass.async_block_till_done()
    assert get_state(hass, "light.room").state == "unavailable"
    assert await _changes(hass, calls) == []

    await add_group(hass, "light.room", ["light.one", "light.two"])
    assert await _changes(hass, calls) == [(["light.two"], [])]


async def test_old_style_group_reload(hass: HomeAssistant) -> None:
    """An old style group which is set again reports nothing."""
    await setup_integration(hass)
    hass.states.async_set("group.room", "on", {"entity_id": ["light.one"]})
    calls = await _automate(hass, {"entity_id": "group.room"})

    hass.states.async_remove("group.room")
    assert await _changes(hass, calls) == []
    hass.states.async_set("group.room", "on", {"entity_id": ["light.two"]})
    assert await _changes(hass, calls) == [(["light.two"], ["light.one"])]


async def test_group_deleted(hass: HomeAssistant) -> None:
    """The members of a deleted group leave."""
    await setup_integration(hass)
    entry = er.async_get(hass).async_get_or_create(
        "light", "test", "light.room", suggested_object_id="room"
    )
    await add_group(hass, entry.entity_id, ["light.one"])
    calls = await _automate(hass, {"entity_id": "light.room"})

    er.async_get(hass).async_remove("light.room")
    await hass.async_block_till_done()
    assert await _changes(hass, calls) == [(["light.room"], ["light.one"])]


async def test_group_replaced(hass: HomeAssistant) -> None:
    """An entity which takes the ID of a deleted group is not waited for."""
    await setup_integration(hass)
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "light", "test", "light.room", suggested_object_id="room"
    )
    group = await add_group(hass, "light.room", ["light.one"])
    area = add_area(hass, "Kitchen")
    calls = await _automate(hass, {"entity_id": "light.room", "area_id": area})

    registry.async_remove("light.room")
    await group.async_remove()
    assert await _changes(hass, calls) == [(["light.room"], ["light.one"])]
    add_entity(hass, "room")
    hass.states.async_set("light.room", "unavailable")
    await hass.async_block_till_done()

    add_entity(hass, "ceiling", area_id=area)
    assert await _changes(hass, calls) == [(["light.ceiling"], [])]


async def test_all_is_rejected(hass: HomeAssistant) -> None:
    """As in every trigger of Home Assistant, `all` is not a target."""
    await setup_integration(hass)
    with pytest.raises(vol.Invalid):
        await async_validate_trigger_config(
            hass, [{"platform": TRIGGER, "target": {"entity_id": "all"}}]
        )


async def test_starting(hass: HomeAssistant) -> None:
    """What appears while Home Assistant starts is not reported."""
    hass.set_state(CoreState.starting)
    await setup_integration(hass)
    area = add_area(hass, "Kitchen")
    calls = await _automate(hass, {"area_id": area})

    add_entity(hass, "ceiling", area_id=area)
    assert await _changes(hass, calls) == []

    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    assert await _changes(hass, calls) == []

    add_entity(hass, "counter", area_id=area)
    assert await _changes(hass, calls) == [(["light.counter"], [])]


async def test_turned_off(hass: HomeAssistant) -> None:
    """Nothing is reported once the automation is off."""
    await setup_integration(hass)
    area = add_area(hass, "Kitchen")
    calls = await _automate(hass, {"area_id": area})

    await hass.services.async_call(
        "automation", "turn_off", {"entity_id": "automation.watch"}, blocking=True
    )
    add_entity(hass, "ceiling", area_id=area)
    assert await _changes(hass, calls) == []


@pytest.mark.parametrize(
    "config",
    [
        {},
        {"target": {}},
        {"target": {"area_id": []}},
        {"target": {"exclude": {"entity_id": "light.a"}}},
        {"target": {"area_id": "a"}, "options": {"unknown": True}},
    ],
)
async def test_invalid(hass: HomeAssistant, config: dict[str, Any]) -> None:
    """A target is required, and the options are checked."""
    await setup_integration(hass)

    with pytest.raises(vol.Invalid):
        await async_validate_trigger_config(hass, [{"platform": TRIGGER, **config}])
