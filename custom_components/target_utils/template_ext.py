"""Template functions, and their registration.

Home Assistant has no hook for third party template functions. This module is the
only one relying on its internals to add them.
"""

from collections.abc import Callable, Iterable, Mapping
from functools import wraps
from typing import Any

from homeassistant.const import ATTR_ENTITY_ID, CONF_EXCLUDE, ENTITY_MATCH_ALL
from homeassistant.core import HomeAssistant, callback, split_entity_id
from homeassistant.helpers import group
from homeassistant.helpers.target import TargetSelection
from homeassistant.helpers.template import (
    _ENVIRONMENT,
    _ENVIRONMENT_LIMITED,
    _ENVIRONMENT_STRICT,
    TemplateEnvironment,
)
from homeassistant.helpers.template.extensions.base import (
    BaseTemplateExtension,
    TemplateFunction,
)
from homeassistant.helpers.template.render_info import RenderInfo, render_info_cv

from . import resolver

_PATCH_MARKER = "_target_utils_patched"


def _collecting_render_info() -> RenderInfo | None:
    """Return the render info of the render in progress, if any."""
    render_info = render_info_cv.get()
    return render_info if render_info is not None and render_info.collecting else None


def _track_group(hass: HomeAssistant, render_info: RenderInfo, entity_id: str) -> None:
    """Re-render when an entity which is, or may become, a group changes."""
    if hass.states.get(entity_id) is None:
        render_info.entities.add(entity_id)  # type: ignore[attr-defined]
        if "." in entity_id:
            render_info.domains_lifecycle.add(  # type: ignore[attr-defined]
                split_entity_id(entity_id)[0]
            )
    if resolver.async_is_group(hass, entity_id):
        render_info.entities.add(entity_id)  # type: ignore[attr-defined]


def _track_target(
    hass: HomeAssistant, config: Mapping[str, Any], expand_group: bool
) -> None:
    """Record what the resolution of a target depends on."""
    if (render_info := _collecting_render_info()) is None:
        return

    selection = TargetSelection(dict(config))
    if not selection.has_any_target:
        return

    if config.get(ATTR_ENTITY_ID) == ENTITY_MATCH_ALL:
        render_info.all_states_lifecycle = True

    if not expand_group:
        return

    targeted = [selection.entity_ids]
    if CONF_EXCLUDE in config and selection.exclude is not None:
        targeted.append(selection.exclude.entity_ids)
    for entity_ids in targeted:
        for entity_id in group.expand_entity_ids(hass, entity_ids, include_groups=True):
            _track_group(hass, render_info, entity_id)


class TargetUtilsExtension(BaseTemplateExtension):
    """Template functions working on target dicts."""

    def __init__(self, environment: TemplateEnvironment) -> None:
        """Initialize the extension."""

        def define(name: str, func: Callable[..., Any], **kinds: bool) -> Any:
            return TemplateFunction(
                name,
                func,
                as_global=True,
                requires_hass=True,
                limited_ok=False,
                **kinds,
            )

        super().__init__(
            environment,
            functions=[
                define("resolve_target", self.resolve_target, as_filter=True),
                define("target_devices", self.target_devices, as_filter=True),
                define("target_areas", self.target_areas, as_filter=True),
                define("explain_target", self.explain_target, as_filter=True),
                define("merge_targets", self.merge_targets, as_filter=True),
                define("exclude_from_target", self.exclude_from_target, as_filter=True),
                define("in_target", self.in_target, as_test=True),
                define("is_group", self.is_group, as_test=True),
            ],
        )

    def _resolve(
        self,
        target: Any,
        expand_group: bool = True,
        primary_entities_only: bool = True,
        domain: str | Iterable[str] | None = None,
    ) -> resolver.Resolved:
        config = resolver.async_normalize(self.hass, target)
        _track_target(self.hass, config, expand_group)
        return resolver.async_resolve(
            self.hass,
            config,
            expand_group=expand_group,
            primary_entities_only=primary_entities_only,
            domain=domain,
        )

    def resolve_target(
        self,
        target: Any,
        expand_group: bool = True,
        primary_entities_only: bool = True,
        domain: str | Iterable[str] | None = None,
    ) -> list[str]:
        """Return the entity IDs a target selects."""
        return sorted(
            self._resolve(target, expand_group, primary_entities_only, domain).entities
        )

    def target_devices(self, target: Any) -> list[str]:
        """Return the device IDs a target reaches."""
        return sorted(self._resolve(target).devices)

    def target_areas(self, target: Any) -> list[str]:
        """Return the area IDs a target reaches."""
        return sorted(self._resolve(target).areas)

    def in_target(
        self,
        entity_id: Any,
        target: Any,
        expand_group: bool = True,
        primary_entities_only: bool = True,
    ) -> bool:
        """Return True if the entity is selected by the target."""
        entities = self._resolve(target, expand_group, primary_entities_only).entities
        return isinstance(entity_id, str) and entity_id.lower() in entities

    def explain_target(
        self,
        target: Any,
        expand_group: bool = True,
        primary_entities_only: bool = True,
    ) -> dict[str, Any]:
        """Explain what each item of a target adds or removes."""
        config = resolver.async_normalize(self.hass, target)
        _track_target(self.hass, config, expand_group)
        return resolver.async_explain(
            self.hass,
            config,
            expand_group=expand_group,
            primary_entities_only=primary_entities_only,
        )

    def merge_targets(self, *targets: Any) -> dict[str, Any]:
        """Return the union of targets."""
        return resolver.async_merge(self.hass, *targets)

    def exclude_from_target(self, target: Any, excluded: Any) -> dict[str, Any]:
        """Return the target with more items in its exclude block."""
        return resolver.async_exclude(self.hass, target, excluded)

    def is_group(self, entity_id: Any) -> bool:
        """Return True if the entity is a group."""
        if isinstance(entity_id, str) and (render_info := _collecting_render_info()):
            _track_group(self.hass, render_info, entity_id)
        return resolver.async_is_group(self.hass, entity_id)


def patch_environment_class() -> None:
    """Add the extension to the environments created from now on.

    Called on import: with the package described in the README, this happens
    while the configuration loads, before any template of it is compiled.
    """
    original = TemplateEnvironment.__init__
    if getattr(original, _PATCH_MARKER, False):
        return

    @wraps(original)
    def patched_init(
        self: TemplateEnvironment,
        hass: HomeAssistant | None,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        original(self, hass, *args, **kwargs)
        if hass is not None:
            self.add_extension(TargetUtilsExtension)

    setattr(patched_init, _PATCH_MARKER, True)
    TemplateEnvironment.__init__ = patched_init  # type: ignore[method-assign]


@callback
def async_register(hass: HomeAssistant) -> bool:
    """Add the functions to the environments which do not have them yet.

    Return True if there was one: templates may have been compiled without them.
    """
    patch_environment_class()
    late = False
    # Environments already in use keep their templates, so extend them in place
    for key in (_ENVIRONMENT, _ENVIRONMENT_LIMITED, _ENVIRONMENT_STRICT):
        environment = hass.data.get(key)
        if environment is not None and "resolve_target" not in environment.filters:
            environment.add_extension(TargetUtilsExtension)
            late = True
    return late
