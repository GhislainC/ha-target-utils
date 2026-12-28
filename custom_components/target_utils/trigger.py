"""The target_utils.entities_changed trigger."""

from typing import Any, cast, override

from homeassistant.const import CONF_OPTIONS
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.trigger import (
    Trigger,
    TriggerActionRunner,
    TriggerConfig,
    TriggerNotTriggeredReporter,
)
from homeassistant.helpers.typing import ConfigType
import probatio as vol

from .const import CONF_DOMAIN_FILTER, CONF_EXPAND_GROUP, CONF_PRIMARY_ENTITIES_ONLY
from .tracker import CONFIG_SCHEMA_TARGET, OPTIONS_SCHEMA, TargetTracker

_SCHEMA = vol.Schema(
    {
        **CONFIG_SCHEMA_TARGET,
        vol.Optional(CONF_OPTIONS, default=dict): OPTIONS_SCHEMA,
    }
)


class EntitiesChangedTrigger(Trigger):
    """Fire when entities join or leave a target."""

    @classmethod
    @override
    async def async_validate_config(
        cls, hass: HomeAssistant, config: ConfigType
    ) -> ConfigType:
        """Validate config."""
        return cast(ConfigType, _SCHEMA(config))

    def __init__(self, hass: HomeAssistant, config: TriggerConfig) -> None:
        """Initialize the trigger."""
        super().__init__(hass, config)
        self._target = cast("dict[str, Any]", config.target)
        self._options = cast("dict[str, Any]", config.options)

    @override
    async def async_attach_runner(
        self,
        run_action: TriggerActionRunner,
        did_not_trigger: TriggerNotTriggeredReporter | None = None,
    ) -> CALLBACK_TYPE:
        """Follow the target and run the action when its entities change."""
        previous: set[str] | None = None

        @callback
        def update(entities: set[str]) -> None:
            nonlocal previous
            # Entities appear and disappear while Home Assistant starts or stops,
            # and while a group is reloaded: none of this is a change to report
            if not tracker.started or self._hass.is_stopping or tracker.group_unloaded:
                return
            added = entities - previous if previous is not None else set()
            removed = previous - entities if previous is not None else set()
            previous = entities
            if added or removed:
                run_action(
                    {"added": sorted(added), "removed": sorted(removed)},
                    "entities of a target changed",
                )

        tracker = TargetTracker(
            self._hass,
            self._target,
            update,
            expand_group=self._options[CONF_EXPAND_GROUP],
            primary_entities_only=self._options[CONF_PRIMARY_ENTITIES_ONLY],
            domain=self._options.get(CONF_DOMAIN_FILTER),
        )
        return tracker.async_start()


async def async_get_triggers(hass: HomeAssistant) -> dict[str, type[Trigger]]:
    """Return the triggers of Target Utils."""
    return {"entities_changed": EntitiesChangedTrigger}
