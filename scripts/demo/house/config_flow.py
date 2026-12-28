"""The house adds itself."""

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult


class DemoHomeConfigFlow(ConfigFlow, domain="demo_home"):
    async def async_step_import(self, data: dict[str, Any]) -> ConfigFlowResult:
        return self.async_create_entry(title="Demo home", data={})
