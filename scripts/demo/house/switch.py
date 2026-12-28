"""Plugs."""

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import DemoToggle


class DemoSwitch(DemoToggle, SwitchEntity):
    pass


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, add: AddConfigEntryEntitiesCallback
) -> None:
    add([DemoSwitch("tv_plug", True), DemoSwitch("coffee_maker")])
