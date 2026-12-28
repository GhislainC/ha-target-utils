"""Lights."""

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import DemoToggle

LIGHTS = (
    "living_room_ceiling",
    "living_room_lamp",
    "kitchen_ceiling",
    "bedroom_ceiling",
    "bedside_lamp",
    "bathroom_mirror",
)
ON = {"living_room_lamp", "kitchen_ceiling", "bedside_lamp"}


class DemoLight(DemoToggle, LightEntity):
    _attr_color_mode = ColorMode.ONOFF

    def __init__(self, key: str, on: bool) -> None:
        super().__init__(key, on)
        self._attr_supported_color_modes = {ColorMode.ONOFF}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, add: AddConfigEntryEntitiesCallback
) -> None:
    add([DemoLight(key, key in ON) for key in LIGHTS])
