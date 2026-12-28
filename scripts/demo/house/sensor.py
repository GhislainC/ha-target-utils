"""A diagnostic sensor, which actions on an area leave alone."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import DemoEntity


class Signal(DemoEntity, SensorEntity):
    _attr_name = "Signal strength"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_native_value = -61

    def __init__(self) -> None:
        super().__init__("living_room_lamp")
        self._attr_unique_id = "living_room_lamp_signal"


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, add: AddConfigEntryEntitiesCallback
) -> None:
    add([Signal()])
