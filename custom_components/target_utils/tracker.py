"""Follow the entities a target selects."""

from collections.abc import Callable, Iterable
from typing import Any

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
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import group
from homeassistant.helpers.event import (
    async_track_state_added_domain,
    async_track_state_change_event,
    async_track_state_removed_domain,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.target import TargetSelection
import probatio as vol

from . import resolver
from .const import CONF_DOMAIN_FILTER, CONF_EXPAND_GROUP, CONF_PRIMARY_ENTITIES_ONLY

_MATCH_ALL_DOMAINS = "*"


def _has_target(target: dict[str, Any]) -> dict[str, Any]:
    if not TargetSelection(target).has_any_target:
        raise vol.Invalid("Select at least one entity, device, area, floor or label")
    return target


# For the trigger and the condition, with the meaning they have in the action
TARGET_SCHEMA = vol.All(vol.Schema(cv.TARGET_FIELDS), _has_target)
OPTIONS_SCHEMA = {
    vol.Optional(CONF_EXPAND_GROUP, default=True): cv.boolean,
    vol.Optional(CONF_PRIMARY_ENTITIES_ONLY, default=True): cv.boolean,
    vol.Optional(CONF_DOMAIN_FILTER): vol.All(cv.ensure_list, [cv.string]),
}
CONFIG_SCHEMA_TARGET = {vol.Required(CONF_TARGET): TARGET_SCHEMA}


class TargetTracker:
    """Call `update` with the entities of a target each time they are resolved.

    They are resolved when started, once Home Assistant has started, and then
    after each change which can affect them, even if the result is the same.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        target: dict[str, Any],
        update: Callable[[set[str]], None],
        *,
        expand_group: bool = True,
        primary_entities_only: bool = True,
        domain: str | Iterable[str] | None = None,
        ignore: str | None = None,
    ) -> None:
        """Initialize the tracker. `ignore` is an entity never to select."""
        self.hass = hass
        self.started = False
        self._target = target
        self._update = update
        self._expand_group = expand_group
        self._primary_entities_only = primary_entities_only
        self._domain = domain
        self._ignore = ignore
        self._watched: set[str] = set()
        self._groups: set[str] = set()
        self._unsubs: list[CALLBACK_TYPE] = []
        self._unsub_watched: CALLBACK_TYPE | None = None

    @callback
    def async_start(self) -> CALLBACK_TYPE:
        """Start following the target. Return a callback to stop."""
        listen = self.hass.bus.async_listen
        handle = self._handle_change
        self._unsubs = [
            listen(er.EVENT_ENTITY_REGISTRY_UPDATED, handle),
            listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, handle),
            listen(ar.EVENT_AREA_REGISTRY_UPDATED, handle),
        ]
        if self._target.get(ATTR_ENTITY_ID) == ENTITY_MATCH_ALL:
            self._unsubs += [
                track(self.hass, _MATCH_ALL_DOMAINS, handle)
                for track in (
                    async_track_state_added_domain,
                    async_track_state_removed_domain,
                )
            ]
        # Groups may not be loaded yet while Home Assistant starts
        self._unsubs.append(async_at_started(self.hass, self._handle_started))
        self._refresh()
        return self._stop

    @property
    def group_unloaded(self) -> bool:
        """Return True if a group, expanded before, has no members for now.

        This happens while it is reloaded, so the selection is not the real one.
        """
        if not self._groups:
            return False
        loaded = group.get_group_entities(self.hass)
        registry = er.async_get(self.hass)
        for entity_id in self._groups & self._watched:
            state = self.hass.states.get(entity_id)
            if state is not None and state.state != STATE_UNAVAILABLE:
                continue
            if entity_id.startswith(group.ENTITY_PREFIX):
                return True
            if entity_id not in loaded and (
                state is not None or registry.async_get(entity_id)
            ):
                return True
        return False

    @callback
    def _handle_started(self, hass: HomeAssistant) -> None:
        self.started = True
        self._refresh()

    @callback
    def _handle_change(self, event: Event[Any] | None = None) -> None:
        self._refresh()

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
            self._refresh()

    @callback
    def _refresh(self) -> None:
        """Resolve the target and pass on the result."""
        config = resolver.async_normalize(self.hass, self._target)
        self._watch_groups(config)
        entities = resolver.async_resolve(
            self.hass,
            config,
            expand_group=self._expand_group,
            primary_entities_only=self._primary_entities_only,
            domain=self._domain,
        ).entities
        if self._ignore:
            entities.discard(self._ignore)
        self._update(entities)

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
        if self._ignore:
            watched.discard(self._ignore)
        loaded = group.get_group_entities(self.hass)
        self._groups -= {
            entity_id
            for entity_id in self._groups
            if entity_id not in loaded and self._is_not_a_group_anymore(entity_id)
        }
        self._groups.update(
            entity_id
            for entity_id in watched
            if entity_id in loaded
            or (
                entity_id.startswith(group.ENTITY_PREFIX)
                and self.hass.states.get(entity_id) is not None
            )
        )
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
    def _is_not_a_group_anymore(self, entity_id: str) -> bool:
        """Return True if a group was deleted, not just unloaded.

        Its ID may then go to another entity, which must not be waited for.
        """
        if entity_id.startswith(group.ENTITY_PREFIX):
            return False
        if (state := self.hass.states.get(entity_id)) is None:
            return er.async_get(self.hass).async_get(entity_id) is None
        return state.state != STATE_UNAVAILABLE

    @callback
    def _stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._unsub_watched:
            self._unsub_watched()
            self._unsub_watched = None
        self._watched = set()
