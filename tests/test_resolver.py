"""Test the resolution of target dicts."""

from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.entity_registry import RegistryEntryHider
from homeassistant.helpers.target import (
    TargetSelection,
    async_extract_referenced_entity_ids,
)
import probatio
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.target_utils import resolver

from .common import add_area, add_entity, add_group


@pytest.fixture
def home(hass: HomeAssistant) -> dict[str, str]:
    """Build a small home with every kind of target."""
    floor = fr.async_get(hass).async_create("First").floor_id
    label = lr.async_get(hass).async_create("Night").label_id
    kitchen = add_area(hass, "Kitchen", floor_id=floor)
    bedroom = add_area(hass, "Bedroom", floor_id=floor, labels={label})

    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("test", "lamp")}
    )
    dr.async_get(hass).async_update_device(device.id, area_id=kitchen)

    registry = er.async_get(hass)
    on_device = registry.async_get_or_create(
        "light", "test", "on_device", device_id=device.id
    ).entity_id
    diagnostic = registry.async_get_or_create(
        "sensor",
        "test",
        "diagnostic",
        device_id=device.id,
        entity_category=EntityCategory.DIAGNOSTIC,
    ).entity_id
    return {
        "floor": floor,
        "label": label,
        "kitchen": kitchen,
        "bedroom": bedroom,
        "device": device.id,
        "on_device": on_device,
        "diagnostic": diagnostic,
        "in_bedroom": add_entity(hass, "in_bedroom", area_id=bedroom),
        "labelled": add_entity(hass, "labelled", labels={label}),
        "hidden": add_entity(
            hass, "hidden", area_id=bedroom, hidden_by=RegistryEntryHider.USER
        ),
        "switch": add_entity(hass, "switch", domain="switch", area_id=kitchen),
    }


@pytest.mark.parametrize(
    "keys",
    [
        {"entity_id": "in_bedroom"},
        {"device_id": "device"},
        {"area_id": "kitchen"},
        {"floor_id": "floor"},
        {"label_id": "label"},
        {"floor_id": "floor", "exclude": {"area_id": "kitchen"}},
        {"floor_id": "floor", "exclude": {"label_id": "label"}},
        {"area_id": "kitchen", "exclude": {"entity_id": "switch"}},
    ],
)
@pytest.mark.parametrize("primary", [True, False])
async def test_parity_with_core(
    hass: HomeAssistant, home: dict[str, str], keys: dict, primary: bool
) -> None:
    """The result is what Home Assistant itself resolves."""
    target = {
        key: (
            {k: home[v] for k, v in value.items()} if key == "exclude" else home[value]
        )
        for key, value in keys.items()
    }
    expected = async_extract_referenced_entity_ids(
        hass, TargetSelection(target), primary_entities_only=primary
    )

    resolved = resolver.async_resolve(
        hass,
        resolver.async_normalize(hass, target),
        primary_entities_only=primary,
    )

    assert resolved.entities == expected.referenced | expected.indirectly_referenced
    assert resolved.devices == expected.referenced_devices
    assert resolved.areas == expected.referenced_areas


@pytest.mark.parametrize("target", [None, [], "light.a", 1, {}, {"entity_id": ""}])
async def test_empty_or_invalid(hass: HomeAssistant, target: object) -> None:
    """Nothing is selected by a target which is empty or not a mapping."""
    config = resolver.async_normalize(hass, target)
    assert resolver.async_resolve(hass, config).entities == set()


async def test_normalize(hass: HomeAssistant) -> None:
    """Strings, registry IDs and other collections are accepted."""
    entry = er.async_get(hass).async_get_or_create("light", "test", "uuid")

    assert resolver.async_normalize(hass, {"entity_id": "light.A, light.b"}) == {
        "entity_id": ["light.a", "light.b"]
    }
    assert resolver.async_normalize(
        hass, {"entity_id": (entry.id,), "area_id": {"x"}}
    ) == {"entity_id": [entry.entity_id], "area_id": ["x"]}
    assert resolver.async_normalize(
        hass, {"entity_id": "all", "exclude": {"entity_id": entry.id}}
    ) == {"entity_id": "all", "exclude": {"entity_id": [entry.entity_id]}}


@pytest.mark.parametrize(
    "target", [{"entity_id": "nonsense"}, {"area_id": "a", "exclude": "light.a"}]
)
async def test_normalize_errors(hass: HomeAssistant, target: dict) -> None:
    """Broken targets are reported."""
    with pytest.raises((ValueError, probatio.Invalid)):
        resolver.async_normalize(hass, target)


async def test_all_and_none(hass: HomeAssistant, home: dict[str, str]) -> None:
    """All entities can be targeted, less the excluded ones."""
    resolved = resolver.async_resolve(
        hass,
        {"entity_id": "all", "exclude": {"area_id": [home["kitchen"]]}},
        domain="light",
    )
    assert resolved.entities == {
        home["in_bedroom"],
        home["labelled"],
        home["hidden"],
    }
    assert resolver.async_resolve(hass, {"entity_id": "none"}).entities == set()


async def test_domain_and_missing(hass: HomeAssistant, home: dict[str, str]) -> None:
    """Results can be limited to domains, and missing items are listed."""
    config = {
        "entity_id": ["light.gone"],
        "area_id": [home["kitchen"], "gone_area"],
        "device_id": ["gone_device"],
        "floor_id": ["gone_floor"],
        "label_id": ["gone_label"],
    }
    resolved = resolver.async_resolve(hass, config, domain=["switch"])

    assert resolved.entities == {home["switch"]}
    assert resolved.devices == {home["device"]}
    assert resolved.areas == {home["kitchen"]}
    assert resolved.missing() == {
        "entities": ["light.gone"],
        "devices": ["gone_device"],
        "areas": ["gone_area"],
        "floors": ["gone_floor"],
        "labels": ["gone_label"],
    }


async def test_explain(hass: HomeAssistant, home: dict[str, str]) -> None:
    """Each item and exclusion is explained."""
    explanation = resolver.async_explain(
        hass,
        {
            "area_id": [home["bedroom"]],
            "exclude": {"entity_id": [home["in_bedroom"]], "area_id": ["gone"]},
        },
    )

    assert explanation["includes"][0]["id"] == home["bedroom"]
    assert explanation["includes"][0]["entities"] == [home["in_bedroom"]]
    removed = {item["id"]: item["removed"] for item in explanation["excludes"]}
    assert removed[home["in_bedroom"]][0]["entities"] == [home["in_bedroom"]]
    assert removed["gone"] == []
    assert explanation["missing"]["areas"] == ["gone"]


async def test_merge(hass: HomeAssistant) -> None:
    """Targets are merged without duplicates."""
    assert resolver.async_merge(
        hass,
        {"entity_id": "light.a", "area_id": ["x", "y"]},
        {"entity_id": ["light.a", "light.b"], "area_id": "y", "floor_id": "none"},
        None,
    ) == {"entity_id": ["light.a", "light.b"], "area_id": ["x", "y"]}
    assert resolver.async_merge(
        hass, {"entity_id": "all"}, {"entity_id": "light.a"}
    ) == {"entity_id": "all"}
    with pytest.raises(ValueError, match="cannot be merged"):
        resolver.async_merge(hass, {"area_id": "x", "exclude": {"area_id": "y"}})


async def test_exclude(hass: HomeAssistant) -> None:
    """Items are added to the exclude block."""
    target = {"floor_id": "f", "exclude": {"area_id": "a"}}

    assert resolver.async_exclude(
        hass, target, {"area_id": "b", "entity_id": "light.a"}
    ) == {
        "floor_id": ["f"],
        "exclude": {"entity_id": ["light.a"], "area_id": ["a", "b"]},
    }
    assert resolver.async_exclude(hass, {"area_id": "a"}, {}) == {"area_id": ["a"]}
    assert resolver.async_exclude(hass, {}, {"area_id": "a"}) == {}
    with pytest.raises(ValueError, match="All entities"):
        resolver.async_exclude(hass, target, {"entity_id": "all"})
    with pytest.raises(ValueError, match="exclude block of its own"):
        resolver.async_exclude(hass, target, {"exclude": {"area_id": "a"}})


async def test_is_group(hass: HomeAssistant) -> None:
    """Old style groups and group entities are recognised."""
    await add_group(hass, "light.group", ["light.member"])

    assert resolver.async_is_group(hass, "light.group")
    assert resolver.async_is_group(hass, "group.anything")
    assert not resolver.async_is_group(hass, "light.member")
    assert not resolver.async_is_group(hass, None)
