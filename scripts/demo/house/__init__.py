"""A fictional house, for screenshots and to try the integration.

Two floors, four rooms, lights, plugs, one diagnostic sensor and a label.
Nothing here comes from a real installation.
"""

from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.typing import ConfigType

from .const import HOUSE

CONFIG_SCHEMA = cv.empty_config_schema("demo_home")
PLATFORMS = ["light", "switch", "sensor"]
FLOORS = {
    "Ground floor": (0, ["Living room", "Kitchen"]),
    "First floor": (1, ["Bedroom", "Bathroom"]),
}
# Unique IDs: the entity IDs can be changed in the interface
NIGHT = ("living_room_lamp", "bedside_lamp")


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    if not hass.config_entries.async_entries("demo_home"):
        hass.async_create_task(
            hass.config_entries.flow.async_init(
                "demo_home", context={"source": SOURCE_IMPORT}, data={}
            )
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    floors, areas = fr.async_get(hass), ar.async_get(hass)
    for name, (level, rooms) in FLOORS.items():
        floor = floors.async_get_floor_by_name(name) or floors.async_create(
            name, level=level
        )
        for room in rooms:
            # Onboarding creates some of these rooms too, without a floor
            area = areas.async_get_area_by_name(room) or areas.async_create(room)
            areas.async_update(area.id, name=room, floor_id=floor.floor_id)
    labels = lr.async_get(hass)
    if not labels.async_get_label_by_name("Night"):
        labels.async_create("Night", icon="mdi:weather-night", color="indigo")

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    devices, entities = dr.async_get(hass), er.async_get(hass)
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        key = next(iter(device.identifiers))[1]
        devices.async_update_device(device.id, area_id=HOUSE[key][0])
    for key in NIGHT:
        if entity_id := entities.async_get_entity_id("light", "demo_home", key):
            # Keep the labels added while trying things
            labels = entities.entities[entity_id].labels | {"night"}
            entities.async_update_entity(entity_id, labels=labels)
    return True
