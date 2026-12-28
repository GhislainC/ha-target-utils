"""Talk to the demo instance, as its demo account."""

import asyncio
import json
import re
from typing import Any

import aiohttp
import yaml

from . import instance

USERNAME = "demo"
PASSWORD = "demo-password"


class DemoError(Exception):
    """The demo instance refused a request."""


def yaml_blocks(page: str) -> list[Any]:
    """Return the YAML examples of a page of the documentation, such as
    `en/dashboards.md`, to set up what a screenshot shows."""
    text = (instance.ROOT / "docs" / page).read_text(encoding="utf-8")
    blocks = []
    for indent, block in re.findall(r"^( *)```yaml\n(.*?)^\1```", text, re.M | re.S):
        source = "\n".join(line.removeprefix(indent) for line in block.splitlines())
        # Examples with tags, such as !include, are not data
        if "!" not in source.split("\n")[0]:
            blocks.append(yaml.safe_load(source))
    return blocks


class Demo:
    """The running demo instance."""

    def __init__(self, session: aiohttp.ClientSession, port: int) -> None:
        self.session = session
        self.port = port
        self.url = f"http://127.0.0.1:{port}"
        self.lang = "en"
        self.tokens: dict[str, Any] = {}

    async def _token(self, data: dict[str, str]) -> dict[str, Any]:
        data = {**data, "client_id": f"{self.url}/"}
        async with self.session.post(f"{self.url}/auth/token", data=data) as r:
            if r.status != 200:
                raise DemoError(f"Login failed, try `reset`: {await r.text()}")
            return await r.json()

    async def sign_in(self) -> None:
        """Create the account on a new instance, else use the saved token. Then
        finish the onboarding, which an earlier start may have left halfway."""
        client_id = f"{self.url}/"
        async with self.session.get(f"{self.url}/api/onboarding") as r:
            # The view is gone once a restart follows the onboarding
            steps = await r.json() if r.status == 200 else []
        done = {step["step"] for step in steps if step["done"]}
        if steps and "user" not in done:
            user = {
                "client_id": client_id,
                "name": "Demo",
                "username": USERNAME,
                "password": PASSWORD,
                "language": "en",
            }
            async with self.session.post(
                f"{self.url}/api/onboarding/users", json=user
            ) as r:
                code = (await r.json())["auth_code"]
            self.tokens = await self._token(
                {"grant_type": "authorization_code", "code": code}
            )
            instance.TOKEN.touch(mode=0o600)
            instance.TOKEN.write_text(json.dumps(self.tokens))
        else:
            if not instance.TOKEN.exists():
                raise DemoError("No token for this instance: run `reset`, then `start`")
            saved = json.loads(instance.TOKEN.read_text())
            fresh = await self._token(
                {
                    "grant_type": "refresh_token",
                    "refresh_token": saved["refresh_token"],
                }
            )
            self.tokens = {**saved, **fresh}
        answers = {"integration": {"client_id": client_id, "redirect_uri": client_id}}
        for step in ("core_config", "analytics", "integration"):
            if steps and step not in done:
                await self.api("POST", f"/api/onboarding/{step}", answers.get(step))

    async def request(self, method: str, path: str, body: Any = None) -> str:
        headers = {"Authorization": f"Bearer {self.tokens['access_token']}"}
        async with self.session.request(
            method, self.url + path, json=body, headers=headers
        ) as r:
            text = await r.text()
            if r.status >= 400:
                raise DemoError(f"{method} {path}: {r.status} {text}")
            return text

    async def api(self, method: str, path: str, body: Any = None) -> Any:
        """Call the REST API and read its JSON answer."""
        text = await self.request(method, path, body)
        return json.loads(text) if text else None

    async def ws(self, command: str, **data: Any) -> Any:
        """Call a WebSocket command and return its result."""
        async with self.session.ws_connect(
            f"{self.url}/api/websocket", max_msg_size=0
        ) as socket:
            await socket.receive_json()
            await socket.send_json(
                {"type": "auth", "access_token": self.tokens["access_token"]}
            )
            await socket.receive_json()
            await socket.send_json({"id": 1, "type": command, **data})
            while (message := await socket.receive_json()).get("id") != 1:
                pass
        if not message["success"]:
            raise DemoError(f"{command}: {message['error']}")
        return message["result"]

    async def wait_for(self, entity_id: str, seconds: int = 60) -> dict[str, Any]:
        """Wait until an entity has a state, and return it."""
        for _ in range(seconds * 2):
            for state in await self.api("GET", "/api/states"):
                if state["entity_id"] == entity_id and state["state"] != "unavailable":
                    return state
            await asyncio.sleep(0.5)
        raise DemoError(f"{entity_id} did not appear")

    async def add_integration(self, domain: str, *steps: dict[str, Any]) -> None:
        """Add an integration through its config flow, unless it is there."""
        if await self.ws("config_entries/get", domain=domain):
            return
        flow = await self.api(
            "POST", "/api/config/config_entries/flow", {"handler": domain}
        )
        for data in steps or ({},):
            flow = await self.api(
                "POST", f"/api/config/config_entries/flow/{flow['flow_id']}", data
            )
        if flow["type"] != "create_entry":
            raise DemoError(f"{domain} was not added: {flow}")

    async def dashboard(self, path: str, title: str, cards: list[dict]) -> None:
        """Create or replace a dashboard of one view."""
        existing = await self.ws("lovelace/dashboards/list")
        if not any(dashboard["url_path"] == path for dashboard in existing):
            await self.ws(
                "lovelace/dashboards/create",
                url_path=path,
                title=title,
                mode="storage",
                # It would show in every other screenshot
                show_in_sidebar=False,
            )
        await self.ws(
            "lovelace/config/save",
            url_path=path,
            config={"views": [{"title": title, "cards": cards}]},
        )
