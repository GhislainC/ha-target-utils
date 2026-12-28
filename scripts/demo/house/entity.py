"""One device for each thing of the house."""

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import HOUSE


class DemoEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_name = None

    def __init__(self, key: str) -> None:
        self._attr_unique_id = key
        self._attr_device_info = DeviceInfo(
            identifiers={("demo_home", key)}, name=HOUSE[key][1]
        )


class DemoToggle(DemoEntity):
    def __init__(self, key: str, on: bool = False) -> None:
        super().__init__(key)
        self._attr_is_on = on

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._attr_is_on = False
        self.async_write_ha_state()
