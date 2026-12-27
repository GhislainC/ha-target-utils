"""Target Utils: helpers around target dicts."""

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN
from .services import async_setup_services

# Registered on import, which can happen before any setup (see
# docs/installation.md). It relies on Home Assistant internals, so a failure must
# not take the action and the sensors down with it.
try:
    from . import template_ext

    template_ext.patch_environment_class()
except Exception as err:
    template_ext = None
    _IMPORT_ERROR: Exception | None = err
else:
    _IMPORT_ERROR = None

_LOGGER = logging.getLogger(__name__)

# `target_utils:` in a package is allowed, without any option
CONFIG_SCHEMA = cv.empty_config_schema(DOMAIN)

PLATFORMS = [Platform.SENSOR]

_UNAVAILABLE = (
    "The template functions are not available, this version of Home Assistant is"
    " not supported: %s"
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the template functions and the action."""
    if template_ext is None:
        _LOGGER.error(_UNAVAILABLE, _IMPORT_ERROR)
    else:
        try:
            late = template_ext.async_register(hass)
        except Exception as err:
            _LOGGER.error(_UNAVAILABLE, err)
        else:
            if late and not hass.is_running:
                _LOGGER.info(
                    "Loaded after some templates. If a Target Utils filter or test"
                    " was rejected, add the package described in the documentation"
                )
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up the target sensors."""
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the target sensors."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload after a target sensor was added, changed or removed."""
    await hass.config_entries.async_reload(entry.entry_id)
