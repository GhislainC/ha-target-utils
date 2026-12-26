"""Test the template functions."""

import inspect

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import TemplateError
from homeassistant.helpers.event import (
    TrackTemplate,
    TrackTemplateResult,
    TrackTemplateResultInfo,
    async_track_template_result,
)
from homeassistant.helpers.template import Template, TemplateEnvironment
import pytest

from .common import add_area, add_entity, add_group, render
from .conftest import setup_integration


@pytest.fixture
async def area(hass: HomeAssistant) -> str:
    """Set up the integration and an area with a light and a switch."""
    await setup_integration(hass)
    area_id = add_area(hass, "Kitchen")
    add_entity(hass, "ceiling", area_id=area_id)
    add_entity(hass, "plug", domain="switch", area_id=area_id)
    return area_id


@pytest.mark.parametrize(
    "template",
    [
        "{{ resolve_target(target) }}",
        "{{ target | resolve_target }}",
    ],
)
async def test_resolve_target(hass: HomeAssistant, area: str, template: str) -> None:
    """The target resolves to sorted entity IDs."""
    assert render(hass, template, target={"area_id": area}) == [
        "light.ceiling",
        "switch.plug",
    ]


async def test_functions(hass: HomeAssistant, area: str) -> None:
    """Every function and test works."""
    target = {"area_id": area}

    assert render(
        hass, "{{ target | resolve_target(domain='light') }}", target=target
    ) == ["light.ceiling"]
    assert render(hass, "{{ target | target_areas }}", target=target) == [area]
    assert render(hass, "{{ target_devices(target) }}", target=target) == []
    assert render(hass, "{{ 'light.ceiling' is in_target(target) }}", target=target)
    assert render(hass, "{{ in_target('light.ceiling', target) }}", target=target)
    assert render(hass, "{{ 'light.no' is in_target(target) }}", target=target) is False
    assert (
        render(hass, "{{ target | explain_target }}", target=target)["includes"][0][
            "type"
        ]
        == "area"
    )
    assert render(
        hass,
        "{{ target | merge_targets({'entity_id': 'light.a'}) | resolve_target }}",
        target=target,
    ) == ["light.a", "light.ceiling", "switch.plug"]
    assert render(
        hass,
        "{{ target | exclude_from_target({'entity_id': 'switch.plug'})"
        " | resolve_target }}",
        target=target,
    ) == ["light.ceiling"]


async def test_is_group(hass: HomeAssistant, area: str) -> None:
    """Groups can be rejected from a list."""
    await add_group(hass, "light.group", ["light.ceiling"])

    assert render(
        hass, "{{ ['light.group', 'light.ceiling'] | reject('is_group') | list }}"
    ) == ["light.ceiling"]
    assert render(hass, "{{ is_group('light.group') }}")


@pytest.mark.parametrize("strict", [True, False])
async def test_environments_created_before_setup(
    hass: HomeAssistant, strict: bool
) -> None:
    """Environments already in use get the functions too."""
    template = Template("{{ resolve_target({'entity_id': 'light.a'}) }}", hass)
    # The package was imported by the tests: undo its registration for a moment
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(
            TemplateEnvironment,
            "__init__",
            inspect.unwrap(TemplateEnvironment.__init__),
        )
        with pytest.raises(TemplateError):
            template.async_render(strict=strict)

    await setup_integration(hass)

    assert template.async_render(strict=strict) == ["light.a"]
    assert Template(
        "{{ {'entity_id': 'light.a'} | resolve_target }}", hass
    ).async_render(strict=strict) == ["light.a"]


async def test_custom_log_environment(hass: HomeAssistant) -> None:
    """Environments made for one template have the functions."""
    await setup_integration(hass)
    template = Template("{{ {'entity_id': 'light.a'} | resolve_target }}", hass)

    assert template.async_render(log_fn=lambda level, msg: None) == ["light.a"]


async def test_limited_environment(hass: HomeAssistant) -> None:
    """The functions are refused in limited templates."""
    await setup_integration(hass)

    with pytest.raises(TemplateError, match="not supported in limited templates"):
        Template("{{ resolve_target({}) }}", hass).async_render(limited=True)


async def test_error(hass: HomeAssistant) -> None:
    """A broken target is a template error."""
    await setup_integration(hass)

    with pytest.raises(TemplateError, match="MultipleInvalid"):
        render(hass, "{{ resolve_target({'entity_id': 'nonsense'}) }}")


async def _track(
    hass: HomeAssistant, template: str
) -> tuple[list[object], TrackTemplateResultInfo]:
    results: list[object] = []

    @callback
    def handle_result(
        event: Event[EventStateChangedData] | None,
        updates: list[TrackTemplateResult],
    ) -> None:
        results.extend(update.result for update in updates)

    tracker = async_track_template_result(
        hass, [TrackTemplate(Template(template, hass), None)], handle_result
    )
    await hass.async_block_till_done()
    return results, tracker


async def test_tracks_all(hass: HomeAssistant) -> None:
    """Templates targeting all entities follow them."""
    await setup_integration(hass)
    hass.states.async_set("sensor.initial", "on")
    results, tracker = await _track(
        hass, "{{ resolve_target({'entity_id': 'all'}) | count }}"
    )

    hass.states.async_set("sensor.created", "on")
    await hass.async_block_till_done()

    assert results == [2]
    tracker.async_remove()


@pytest.mark.parametrize(
    ("template", "expected"),
    [
        ("{{ resolve_target({'entity_id': 'light.late'}) | count }}", 2),
        ("{{ 'light.one' is in_target({'entity_id': 'light.late'}) }}", True),
        ("{{ is_group('light.late') }}", True),
    ],
)
async def test_tracks_groups_loaded_later(
    hass: HomeAssistant, template: str, expected: object
) -> None:
    """Templates follow a group which loads after the first render."""
    await setup_integration(hass)
    results, tracker = await _track(hass, template)

    await add_group(hass, "light.late", ["light.one", "light.two"])

    assert results == [expected]
    tracker.async_remove()
