"""The target_utils.resolve action."""

from typing import Any

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import UnknownUser
from homeassistant.helpers import config_validation as cv
import probatio as vol

from . import resolver
from .const import (
    CONF_DOMAIN_FILTER,
    CONF_EXPAND_GROUP,
    CONF_PRIMARY_ENTITIES_ONLY,
    DOMAIN,
    SERVICE_RESOLVE,
)

RESOLVE_SCHEMA = vol.All(
    vol.Schema(
        {
            **cv.ENTITY_SERVICE_FIELDS,
            vol.Optional(CONF_EXPAND_GROUP, default=True): cv.boolean,
            vol.Optional(CONF_PRIMARY_ENTITIES_ONLY, default=True): cv.boolean,
            vol.Optional(CONF_DOMAIN_FILTER): vol.All(cv.ensure_list, [cv.string]),
        }
    ),
    cv.has_at_least_one_key(*cv.TARGET_ID_KEYS),
    cv.exclude_requires_target,
)


async def _async_resolve(call: ServiceCall) -> ServiceResponse:
    """Return what the target of the call resolves to."""
    hass = call.hass
    user = None
    if call.context.user_id:
        user = await hass.auth.async_get_user(call.context.user_id)
        if user is None:
            raise UnknownUser(context=call.context)

    resolved = resolver.async_resolve(
        hass,
        resolver.async_normalize(hass, call.data),
        expand_group=call.data[CONF_EXPAND_GROUP],
        primary_entities_only=call.data[CONF_PRIMARY_ENTITIES_ONLY],
        domain=call.data.get(CONF_DOMAIN_FILTER),
    )
    entities = resolved.entities
    missing = resolved.missing()
    if user is not None:
        entities = {
            entity_id
            for entity_id in entities
            if user.permissions.check_entity(entity_id, POLICY_READ)
        }
        missing["entities"] = [
            entity_id
            for entity_id in missing["entities"]
            if user.permissions.check_entity(entity_id, POLICY_READ)
        ]

    response: dict[str, Any] = {
        "entities": sorted(entities),
        "devices": sorted(resolved.devices),
        "areas": sorted(resolved.areas),
        "missing": missing,
    }
    return response


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_RESOLVE,
        _async_resolve,
        schema=RESOLVE_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
