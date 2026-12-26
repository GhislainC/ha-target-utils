"""Work with target dicts.

The resolution itself is always Home Assistant's own. This module only prepares
target dicts for it and shapes what comes out.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from homeassistant.const import (
    ATTR_ENTITY_ID,
    CONF_EXCLUDE,
    ENTITY_MATCH_ALL,
    ENTITY_MATCH_NONE,
)
from homeassistant.core import HomeAssistant, callback, split_entity_id
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import group
from homeassistant.helpers.entity import entity_sources
from homeassistant.helpers.target import (
    TargetSelection,
    async_explain_target,
    async_extract_excluded_entity_ids,
    async_extract_referenced_entity_ids,
)

TARGET_KEYS = tuple(str(key) for key in cv.TARGET_ID_KEYS)

_GROUP_DOMAIN = "group"


@dataclass(slots=True)
class Resolved:
    """What a target resolves to."""

    entities: set[str] = field(default_factory=set)
    devices: set[str] = field(default_factory=set)
    areas: set[str] = field(default_factory=set)
    missing_entities: set[str] = field(default_factory=set)
    missing_devices: set[str] = field(default_factory=set)
    missing_areas: set[str] = field(default_factory=set)
    missing_floors: set[str] = field(default_factory=set)
    missing_labels: set[str] = field(default_factory=set)

    def missing(self) -> dict[str, list[str]]:
        """Return the referenced items which do not exist."""
        return {
            "entities": sorted(self.missing_entities),
            "devices": sorted(self.missing_devices),
            "areas": sorted(self.missing_areas),
            "floors": sorted(self.missing_floors),
            "labels": sorted(self.missing_labels),
        }


@callback
def _normalize_ids(hass: HomeAssistant, config: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize the ID keys of a target dict, dropping empty ones."""
    result: dict[str, Any] = {}
    for key in TARGET_KEYS:
        value = config.get(key)
        if isinstance(value, (tuple, set, frozenset)):
            value = list(value)
        if value is None or value == "" or value == []:
            continue
        if key == ATTR_ENTITY_ID:
            value = cv.comp_entity_ids_or_uuids(value)
            if isinstance(value, list):
                value = er.async_validate_entity_ids(er.async_get(hass), value)
        result[key] = value
    return result


@callback
def async_normalize(hass: HomeAssistant, target: Any) -> dict[str, Any]:
    """Return a target dict ready to be resolved.

    Anything which is not a mapping gives an empty target.
    """
    if not isinstance(target, Mapping):
        return {}
    result = _normalize_ids(hass, target)
    if (exclude := target.get(CONF_EXCLUDE)) is not None:
        if not isinstance(exclude, Mapping):
            raise ValueError("The exclude block of a target must be a mapping")
        if normalized := _normalize_ids(hass, exclude):
            result[CONF_EXCLUDE] = normalized
    return result


@callback
def async_resolve(
    hass: HomeAssistant,
    config: Mapping[str, Any],
    *,
    expand_group: bool = True,
    primary_entities_only: bool = True,
    domain: str | Iterable[str] | None = None,
) -> Resolved:
    """Resolve a normalized target."""
    selection = TargetSelection(dict(config))
    if not selection.has_any_target:
        return Resolved()

    selected = async_extract_referenced_entity_ids(
        hass, selection, expand_group, primary_entities_only=primary_entities_only
    )

    missing_entities: set[str] = set()
    if config.get(ATTR_ENTITY_ID) == ENTITY_MATCH_ALL:
        excluded = async_extract_excluded_entity_ids(hass, selection, expand_group)
        entities = set(hass.states.async_entity_ids()) - excluded
    else:
        entities = selected.referenced | selected.indirectly_referenced
        entity_reg = er.async_get(hass)
        missing_entities = {
            entity_id
            for entity_id in selected.referenced
            if hass.states.get(entity_id) is None
            and entity_reg.async_get(entity_id) is None
        }

    return Resolved(
        entities=filter_domain(entities, domain),
        devices=selected.referenced_devices - selected.missing_devices,
        areas=selected.referenced_areas - selected.missing_areas,
        missing_entities=missing_entities,
        missing_devices=selected.missing_devices,
        missing_areas=selected.missing_areas,
        missing_floors=selected.missing_floors,
        missing_labels=selected.missing_labels,
    )


def filter_domain(entity_ids: set[str], domain: str | Iterable[str] | None) -> set[str]:
    """Keep the entities of the given domain or domains."""
    if not domain:
        return entity_ids
    domains = {domain} if isinstance(domain, str) else set(domain)
    return {
        entity_id
        for entity_id in entity_ids
        if split_entity_id(entity_id)[0] in domains
    }


@callback
def async_explain(
    hass: HomeAssistant,
    config: Mapping[str, Any],
    *,
    expand_group: bool = True,
    primary_entities_only: bool = True,
) -> dict[str, Any]:
    """Explain what each item of a normalized target adds or removes."""
    explanation = async_explain_target(
        hass,
        TargetSelection(dict(config)),
        expand_group,
        primary_entities_only=primary_entities_only,
    )

    missing = async_resolve(hass, config, expand_group=expand_group).missing()
    if exclude := config.get(CONF_EXCLUDE):
        excluded = async_resolve(hass, exclude, expand_group=expand_group)
        for key, items in excluded.missing().items():
            missing[key] = sorted({*missing[key], *items})

    return {
        "includes": [
            {
                "type": include.type,
                "id": include.id,
                "entities": sorted(include.entities),
                "referenced_areas": sorted(include.referenced_areas),
                "referenced_devices": sorted(include.referenced_devices),
            }
            for include in explanation.includes
        ],
        "excludes": [
            {
                "type": exclude_item.type,
                "id": exclude_item.id,
                "removed": [
                    {
                        "type": removed.type,
                        "id": removed.id,
                        "entities": sorted(removed.entities),
                    }
                    for removed in exclude_item.removed
                ],
            }
            for exclude_item in explanation.excludes
        ],
        "missing": missing,
    }


def _union(configs: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Return the union of the ID keys of normalized targets."""
    found: dict[str, dict[str, None]] = {}
    everything = False
    for config in configs:
        for key in TARGET_KEYS:
            if (value := config.get(key)) is None or value == ENTITY_MATCH_NONE:
                continue
            if key == ATTR_ENTITY_ID and value == ENTITY_MATCH_ALL:
                everything = True
                continue
            items = [value] if isinstance(value, str) else value
            found.setdefault(key, {}).update(dict.fromkeys(items))

    result: dict[str, Any] = {key: list(items) for key, items in found.items()}
    if everything:
        result[ATTR_ENTITY_ID] = ENTITY_MATCH_ALL
    return result


@callback
def async_merge(hass: HomeAssistant, *targets: Any) -> dict[str, Any]:
    """Return a target which targets everything the given targets do."""
    configs = [async_normalize(hass, target) for target in targets]
    if any(CONF_EXCLUDE in config for config in configs):
        raise ValueError(
            "Targets with an exclude block cannot be merged. Merge them without"
            " it, then apply exclude_from_target to the result"
        )
    return _union(configs)


@callback
def async_exclude(hass: HomeAssistant, target: Any, excluded: Any) -> dict[str, Any]:
    """Return the target with more items in its exclude block."""
    config = async_normalize(hass, target)
    addition = async_normalize(hass, excluded)
    if CONF_EXCLUDE in addition:
        raise ValueError("What to exclude cannot have an exclude block of its own")
    if addition.get(ATTR_ENTITY_ID) == ENTITY_MATCH_ALL:
        raise ValueError("All entities cannot be excluded")

    result = _union([config])
    if not result:
        return {}
    if exclude := _union([config.get(CONF_EXCLUDE, {}), addition]):
        result[CONF_EXCLUDE] = exclude
    return result


@callback
def async_is_group(hass: HomeAssistant, entity_id: Any) -> bool:
    """Return True if the entity is a group of other entities."""
    if not isinstance(entity_id, str):
        return False
    if entity_id.startswith(group.ENTITY_PREFIX):
        return True
    if entity_id in group.get_group_entities(hass):
        return True
    source = entity_sources(hass).get(entity_id)
    return source is not None and source["domain"] == _GROUP_DOMAIN
