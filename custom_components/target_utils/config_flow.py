"""Config flow for Target Utils and its target sensors."""

from typing import Any, override

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_NAME, CONF_TARGET, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
import voluptuous as vol

from . import resolver
from .const import (
    CONF_DOMAIN_FILTER,
    CONF_EXPAND_GROUP,
    CONF_PRIMARY_ENTITIES_ONLY,
    DOMAIN,
    SUBENTRY_TYPE_TARGET,
)

_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME): selector.TextSelector(),
        vol.Required(CONF_TARGET): selector.TargetSelector(),
        vol.Optional(CONF_DOMAIN_FILTER, default=[]): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=sorted(str(platform) for platform in Platform),
                multiple=True,
                custom_value=True,
            )
        ),
        vol.Required(CONF_EXPAND_GROUP, default=True): selector.BooleanSelector(),
        vol.Required(
            CONF_PRIMARY_ENTITIES_ONLY, default=True
        ): selector.BooleanSelector(),
    }
)


@callback
def _target_error(hass: HomeAssistant, target: Any) -> str | None:
    """Return why the target cannot be followed, if it cannot."""
    try:
        config = resolver.async_normalize(hass, target)
    except ValueError, vol.Invalid:
        return "invalid_target"
    if not any(key in config for key in resolver.TARGET_KEYS):
        return "empty_target"
    return None


class TargetUtilsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add the integration."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm the installation."""
        if user_input is None:
            return self.async_show_form(step_id="user")
        return self.async_create_entry(title="Target Utils", data={})

    @classmethod
    @callback
    @override
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Return the helpers which can be added to the integration."""
        return {SUBENTRY_TYPE_TARGET: TargetSubentryFlow}


class TargetSubentryFlow(ConfigSubentryFlow):
    """Add or change a target sensor."""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Add a target sensor."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if error := _target_error(self.hass, user_input[CONF_TARGET]):
                errors[CONF_TARGET] = error
            else:
                data = dict(user_input)
                return self.async_create_entry(title=data.pop(CONF_NAME), data=data)
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Change a target sensor."""
        subentry = self._get_reconfigure_subentry()
        errors: dict[str, str] = {}
        if user_input is not None:
            if error := _target_error(self.hass, user_input[CONF_TARGET]):
                errors[CONF_TARGET] = error
            else:
                data = dict(user_input)
                return self.async_update_and_abort(
                    self._get_entry(),
                    subentry,
                    title=data.pop(CONF_NAME),
                    data=data,
                )
        suggested = user_input or {CONF_NAME: subentry.title, **subentry.data}
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(_SCHEMA, suggested),
            errors=errors,
        )
