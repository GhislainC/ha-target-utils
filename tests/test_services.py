"""Test the resolve action."""

from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import UnknownUser
import pytest
from pytest_homeassistant.common import MockUser
import voluptuous as vol

from .common import add_area, add_entity
from .conftest import setup_integration


async def _resolve(hass: HomeAssistant, data: dict, **kwargs: object) -> dict:
    return await hass.services.async_call(
        "target_utils",
        "resolve",
        data,
        blocking=True,
        return_response=True,
        **kwargs,
    )


async def test_resolve(hass: HomeAssistant) -> None:
    """The action returns what the target selects."""
    await setup_integration(hass)
    area = add_area(hass, "Kitchen")
    add_entity(hass, "ceiling", area_id=area)
    add_entity(hass, "plug", domain="switch", area_id=area)

    response = await _resolve(
        hass, {"area_id": area, "entity_id": ["light.gone"], "domain": "light"}
    )

    assert response["entities"] == ["light.ceiling", "light.gone"]
    assert response["areas"] == [area]
    assert response["devices"] == []
    assert response["missing"]["entities"] == ["light.gone"]


@pytest.mark.parametrize(
    "data", [{}, {"exclude": {"entity_id": "light.a"}}, {"domain": "light"}]
)
async def test_resolve_needs_a_target(hass: HomeAssistant, data: dict) -> None:
    """A target is required."""
    await setup_integration(hass)

    with pytest.raises(vol.Invalid):
        await _resolve(hass, data)


async def test_resolve_permissions(
    hass: HomeAssistant, hass_read_only_user: MockUser
) -> None:
    """Entities the user cannot read are left out."""
    await setup_integration(hass)
    hass_read_only_user.mock_policy(
        {"entities": {"entity_ids": {"light.allowed": True}}}
    )

    response = await _resolve(
        hass,
        {"entity_id": ["light.allowed", "light.denied"]},
        context=Context(user_id=hass_read_only_user.id),
    )

    assert response["entities"] == ["light.allowed"]
    assert response["missing"]["entities"] == ["light.allowed"]


async def test_resolve_unknown_user(hass: HomeAssistant) -> None:
    """An unknown user gets nothing."""
    await setup_integration(hass)

    with pytest.raises(UnknownUser):
        await _resolve(
            hass, {"entity_id": "light.a"}, context=Context(user_id="nobody")
        )
