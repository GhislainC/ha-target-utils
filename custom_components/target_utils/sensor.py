"""Sensors following a target."""

from collections.abc import Iterable
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import (
    ATTR_ENTITY_ID,
    CONF_EXCLUDE,
    CONF_TARGET,
    ENTITY_MATCH_ALL,
    STATE_UNAVAILABLE,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import group
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import (
    async_track_state_added_domain,
    async_track_state_change_event,
    async_track_state_removed_domain,
)
from homeassistant.helpers.start import async_at_started

from . import resolver
from .const import (
    CONF_DOMAIN_FILTER,
    CONF_EXPAND_GROUP,
    CONF_PRIMARY_ENTITIES_ONLY,
    SUBENTRY_TYPE_TARGET,
)

_MATCH_ALL_DOMAINS = "*"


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
        self._watched: set[str] = set()
        self._unsub_watched: CALLBACK_TYPE | None = None

    async def async_added_to_hass(self) -> None:
        """Start following the target."""
        listen = self.hass.bus.async_listen
        handle = self._handle_change
        self.async_on_remove(listen(er.EVENT_ENTITY_REGISTRY_UPDATED, handle))
        self.async_on_remove(listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, handle))
        self.async_on_remove(listen(ar.EVENT_AREA_REGISTRY_UPDATED, handle))
        if self._target.get(ATTR_ENTITY_ID) == ENTITY_MATCH_ALL:
            for track in (
                async_track_state_added_domain,
                async_track_state_removed_domain,
            ):
                self.async_on_remove(
                    track(self.hass, _MATCH_ALL_DOMAINS, self._handle_change)
                )
        self.async_on_remove(self._stop_watching)
        # Groups may not be loaded yet while Home Assistant starts
        self.async_on_remove(async_at_started(self.hass, self._handle_started))
        self._update()

    @callback
    def _handle_started(self, hass: HomeAssistant) -> None:
        self._handle_change()

    @callback
    def _handle_change(self, event: Event[Any] | None = None) -> None:
        """Resolve the target again and write the state if it changed."""
        if self._update():
            self.async_write_ha_state()

    @callback
    def _handle_member_change(self, event: Event[EventStateChangedData]) -> None:
        """Resolve again when a group appears, disappears or gets new members."""
        old_state = event.data["old_state"]
        new_state = event.data["new_state"]
        if (
            old_state is None
            or new_state is None
            # An unloaded entity of the registry stays, but unavailable
            or (old_state.state == STATE_UNAVAILABLE)
            != (new_state.state == STATE_UNAVAILABLE)
            or old_state.attributes.get(ATTR_ENTITY_ID)
            != new_state.attributes.get(ATTR_ENTITY_ID)
        ):
            self._handle_change()

    @callback
    def _update(self) -> bool:
        """Resolve the target. Return True if the result changed."""
        config = resolver.async_normalize(self.hass, self._target)
        self._watch_groups(config)
        entities = resolver.async_resolve(
            self.hass,
            config,
            expand_group=self._expand_group,
            primary_entities_only=self._primary_entities_only,
            domain=self._domain,
        ).entities
        entities.discard(self.entity_id)
        if (entity_ids := sorted(entities)) == self._entity_ids:
            return False
        self._entity_ids = entity_ids
        self._attr_native_value = len(entity_ids)
        self._attr_extra_state_attributes = {ATTR_ENTITY_ID: entity_ids}
        return True

    @callback
    def _watch_groups(self, config: dict[str, Any]) -> None:
        """Watch the targeted and excluded groups and their members."""
        watched: set[str] = set()
        if self._expand_group:
            for part in (config, config.get(CONF_EXCLUDE, {})):
                entity_ids: str | Iterable[str] = part.get(ATTR_ENTITY_ID, [])
                if not isinstance(entity_ids, str):
                    watched.update(
                        group.expand_entity_ids(
                            self.hass, entity_ids, include_groups=True
                        )
                    )
        watched.discard(self.entity_id)
        if watched == self._watched:
            return
        previous = self._unsub_watched
        self._watched = watched
        self._unsub_watched = (
            async_track_state_change_event(
                self.hass, watched, self._handle_member_change
            )
            if watched
            else None
        )
        if previous:
            previous()

    @callback
    def _stop_watching(self) -> None:
        if self._unsub_watched:
            self._unsub_watched()
            self._unsub_watched = None
        self._watched = set()
