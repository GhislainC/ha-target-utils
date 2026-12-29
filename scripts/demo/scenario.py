"""What the demo sets up, and the screenshots of the documentation."""

from . import instance
from .browser import browse
from .client import Demo, yaml_blocks

PORT = 8124
# The first one is the language of the demo between screenshots
LANGUAGES = ["en"]

TARGET_SENSORS = {
    "Ground floor lights": {"floor_id": ["ground_floor"]},
    "Night lights": {"label_id": ["night"]},
}
# What the card of the dashboard lists: whatever was tried in the demo before
LIGHTS_ON = [
    "light.bedside_lamp",
    "light.kitchen_ceiling",
    "light.living_room_lamp",
]
TEMPLATE = """{{ resolve_target({'floor_id': 'ground_floor'}, domain='light') }}

{{ resolve_target({'label_id': 'night'}) }}

{{ in_target('light.bedside_lamp', {'area_id': 'bedroom'}) }}
"""


async def setup(demo: Demo) -> None:
    """Add the integration, its target sensors and a dashboard with the card of
    the recipes. Run at each start, so it must be repeatable."""
    await demo.add_integration("target_utils")
    entry = (await demo.ws("config_entries/get", domain="target_utils"))[0]
    existing = await demo.ws(
        "config_entries/subentries/list", entry_id=entry["entry_id"]
    )
    titles = {subentry["title"] for subentry in existing}
    for name, target in TARGET_SENSORS.items():
        if name in titles:
            continue
        flow = await demo.api(
            "POST",
            "/api/config/config_entries/subentries/flow",
            {"handler": [entry["entry_id"], "target"]},
        )
        await demo.api(
            "POST",
            f"/api/config/config_entries/subentries/flow/{flow['flow_id']}",
            {
                "name": name,
                "target": target,
                "domain": ["light"],
                "expand_group": True,
                "primary_entities_only": True,
            },
        )
    # The card of the recipes, so that the screenshot shows what a reader pastes
    recipes = (instance.ROOT / "docs" / "recipes.md").read_text(encoding="utf-8")
    section = recipes.split("## List the lights on in a dashboard")[1]
    content = section.split("```jinja\n")[1].split("```")[0]
    cards = [{"type": "markdown", "content": content}]
    await demo.dashboard("demo-house", "House", cards)


async def set_language(demo: Demo) -> None:
    """Prepare the instance for the screenshots of a language."""


async def template(demo: Demo) -> None:
    storage = {"panel-dev-template-template": TEMPLATE}
    async with browse(demo, 1200, 560, storage=storage) as page:
        await page.go("/config/developer-tools/template", "Template editor")
        await page.save("template")


async def dashboard_card(demo: Demo) -> None:
    await demo.api("POST", "/api/services/light/turn_off", {"entity_id": "all"})
    await demo.api("POST", "/api/services/light/turn_on", {"entity_id": LIGHTS_ON})
    async with browse(demo, 600, 300) as page:
        await page.go("/demo-house/0", "lights on downstairs")
        await page.save("dashboard-card")


async def target_sensor_form(demo: Demo) -> None:
    async with browse(demo, 1280, 860) as page:
        await page.go(
            "/config/integrations/integration/target_utils", "Ground floor lights"
        )
        await page.page.get_by_role("button", name="Change target sensor").first.click()
        await page.page.get_by_text("Primary entities only").wait_for()
        await page.settle()
        await page.save("target-sensor-form")


async def trigger_editor(demo: Demo) -> None:
    example = yaml_blocks("trigger.md")[0]
    await demo.api("POST", "/api/config/automation/config/night_lights", example)
    try:
        async with browse(demo, 1000, 900) as page:
            await page.go(
                "/config/automation/edit/night_lights", "Entities of a target"
            )
            await page.page.get_by_text("Entities of a target").first.click()
            await page.settle()
            await page.save("trigger-editor")
    finally:
        await demo.api("DELETE", "/api/config/automation/config/night_lights")


async def condition_editor(demo: Demo) -> None:
    automation = {
        "alias": "Tell me when lights were left on",
        "triggers": [{"trigger": "time", "at": "00:00:00"}],
        "conditions": [yaml_blocks("condition.md")[0]],
        "actions": [],
    }
    await demo.api("POST", "/api/config/automation/config/lights_left", automation)
    try:
        await demo.api("POST", "/api/services/light/turn_off", {"entity_id": "all"})
        async with browse(demo, 1000, 1000) as page:
            await page.go("/config/automation/edit/lights_left", "Entities of a target")
            await page.page.get_by_text("Entities of a target").first.click()
            # Turned on with the editor open: its mark of the condition follows
            await demo.api(
                "POST", "/api/services/light/turn_on", {"entity_id": LIGHTS_ON}
            )
            await page.settle()
            await page.save("condition-editor")
    finally:
        await demo.api("DELETE", "/api/config/automation/config/lights_left")


# name of the image -> how to take it
SHOTS = {
    "template": template,
    "dashboard-card": dashboard_card,
    "target-sensor-form": target_sensor_form,
    "trigger-editor": trigger_editor,
    "condition-editor": condition_editor,
}
