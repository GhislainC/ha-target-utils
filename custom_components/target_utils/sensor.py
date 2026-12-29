"""Sensors following a target."""

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import ATTR_ENTITY_ID, CONF_TARGET
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    CONF_DOMAIN_FILTER,
    CONF_EXPAND_GROUP,
    CONF_PRIMARY_ENTITIES_ONLY,
    SUBENTRY_TYPE_TARGET,
)
from .tracker import TargetTracker


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one sensor per target subentry."""
    for subentry in entry.get_subentries_of_type(SUBENTRY_TYPE_TARGET):
        async_add_entities(
            [TargetSensor(subentry)], config_subentry_id=subentry.subentry_id
        )


class TargetSensor(SensorEntity):
    """The number of entities a target selects, and their IDs."""

    _attr_should_poll = False
    _attr_translation_key = "target"
    _unrecorded_attributes = frozenset({ATTR_ENTITY_ID})

    def __init__(self, subentry: ConfigSubentry) -> None:
        """Initialize the sensor."""
        self._attr_unique_id = subentry.subentry_id
        self._attr_name = subentry.title
        self._target: dict[str, Any] = dict(subentry.data[CONF_TARGET])
        self._expand_group: bool = subentry.data[CONF_EXPAND_GROUP]
        self._primary_entities_only: bool = subentry.data[CONF_PRIMARY_ENTITIES_ONLY]
        self._domain: list[str] = list(subentry.data.get(CONF_DOMAIN_FILTER, []))
        self._entity_ids: list[str] | None = None

    async def async_added_to_hass(self) -> None:
        """Start following the target."""
        tracker = TargetTracker(
            self.hass,
            self._target,
            self._handle_entities,
            expand_group=self._expand_group,
            primary_entities_only=self._primary_entities_only,
            domain=self._domain,
            ignore=self.entity_id,
        )
        self.async_on_remove(tracker.async_start())

    @callback
    def _handle_entities(self, entities: set[str]) -> None:
        """Write the state if the selection changed."""
        if (entity_ids := sorted(entities)) == self._entity_ids:
            return
        self._entity_ids = entity_ids
        self._attr_native_value = len(entity_ids)
        self._attr_extra_state_attributes = {ATTR_ENTITY_ID: entity_ids}
        self.async_write_ha_state()
