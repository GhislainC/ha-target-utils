"""The target_utils.entities_in_state condition."""

from collections.abc import Callable
from typing import Any, Unpack, cast, override

from homeassistant.const import CONF_OPTIONS, CONF_STATE
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.condition import (
    Condition,
    ConditionCheckParams,
    ConditionConfig,
)
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.typing import ConfigType
import probatio as vol

from . import resolver
from .const import (
    CONF_AT_LEAST,
    CONF_AT_MOST,
    CONF_DOMAIN_FILTER,
    CONF_EXPAND_GROUP,
    CONF_PRIMARY_ENTITIES_ONLY,
)
from .tracker import CONFIG_SCHEMA_TARGET, OPTIONS_SCHEMA, TargetTracker


def _bounds_in_order(options: dict[str, Any]) -> dict[str, Any]:
    if options.get(CONF_AT_MOST, options[CONF_AT_LEAST]) < options[CONF_AT_LEAST]:
        raise vol.Invalid("at_most cannot be lower than at_least")
    return options


_SCHEMA = vol.Schema(
    {
        **CONFIG_SCHEMA_TARGET,
        vol.Required(CONF_OPTIONS): vol.All(
            vol.Schema(
                {
                    **OPTIONS_SCHEMA,
                    # Strings only: an unquoted `on` is a boolean in YAML, and
                    # would never match as "True"
                    vol.Required(CONF_STATE): vol.All(
                        cv.ensure_list, vol.Length(min=1), [str]
                    ),
                    vol.Optional(CONF_AT_LEAST, default=1): cv.positive_int,
                    vol.Optional(CONF_AT_MOST): cv.positive_int,
                }
            ),
            _bounds_in_order,
        ),
    }
)


class EntitiesInStateCondition(Condition):
    """Test how many entities of a target are in a state."""

    @classmethod
    @override
    async def async_validate_config(
        cls, hass: HomeAssistant, config: ConfigType
    ) -> ConfigType:
        """Validate config."""
        return cast(ConfigType, _SCHEMA(config))

    def __init__(self, hass: HomeAssistant, config: ConditionConfig) -> None:
        """Initialize the condition."""
        super().__init__(hass, config)
        self._target = cast("dict[str, Any]", config.target)
        self._options = cast("dict[str, Any]", config.options)
        self._states = set(self._options[CONF_STATE])

    @override
    def _async_check(self, **kwargs: Unpack[ConditionCheckParams]) -> bool:
        """Count the entities in one of the states."""
        entities = resolver.async_resolve(
            self._hass,
            resolver.async_normalize(self._hass, self._target),
            expand_group=self._options[CONF_EXPAND_GROUP],
            primary_entities_only=self._options[CONF_PRIMARY_ENTITIES_ONLY],
            domain=self._options.get(CONF_DOMAIN_FILTER),
        ).entities
        count = sum(
            (state := self._hass.states.get(entity_id)) is not None
            and state.state in self._states
            for entity_id in entities
        )
        at_most = self._options.get(CONF_AT_MOST, count)
        return self._options[CONF_AT_LEAST] <= count <= at_most

    @property
    @override
    def needs_polling(self) -> bool:
        """Return False, every possible change of the result is tracked."""
        return False

    @override
    async def _async_track_changes(self, action: Callable[[], None]) -> CALLBACK_TYPE:
        """Call action on a change of the selection or of a selected state."""
        selected: set[str] | None = None
        unsub_states: CALLBACK_TYPE | None = None

        @callback
        def state_changed(event: Event[EventStateChangedData]) -> None:
            action()

        @callback
        def update(entities: set[str]) -> None:
            nonlocal selected, unsub_states
            if entities == selected:
                return
            first = selected is None
            selected = entities
            previous = unsub_states
            # Subscribe first, not to lose events which are not dispatched yet
            unsub_states = async_track_state_change_event(
                self._hass, entities, state_changed
            )
            if previous:
                previous()
            if not first:
                action()

        stop_tracker = TargetTracker(
            self._hass,
            self._target,
            update,
            expand_group=self._options[CONF_EXPAND_GROUP],
            primary_entities_only=self._options[CONF_PRIMARY_ENTITIES_ONLY],
            domain=self._options.get(CONF_DOMAIN_FILTER),
        ).async_start()

        @callback
        def stop() -> None:
            stop_tracker()
            if unsub_states:
                unsub_states()

        return stop


async def async_get_conditions(hass: HomeAssistant) -> dict[str, type[Condition]]:
    """Return the conditions of Target Utils."""
    return {"entities_in_state": EntitiesInStateCondition}
