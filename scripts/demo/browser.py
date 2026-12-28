"""Screenshots of the demo, signed in, with the installed Chrome or Chromium."""

import asyncio
from collections.abc import AsyncGenerator
import contextlib
import json
import time

from playwright.async_api import async_playwright  # ty: ignore[import-not-found]

from . import instance
from .client import Demo


class Page:
    """A page of the demo. `page` is the Playwright one, to click and to type.

    Find elements by role or text (`get_by_role`, `get_by_text`): they reach
    into the shadow DOM, and survive a change of layout.
    """

    def __init__(self, page, demo: Demo) -> None:
        self.page = page
        # The first load of a new instance is slow
        page.set_default_timeout(60_000)
        self.demo = demo

    async def go(self, path: str, text: str | None = None) -> None:
        """Open a page and wait until it shows a text."""
        await self.page.goto(self.demo.url + path)
        if text:
            await self.page.get_by_text(text).first.wait_for()
        await self.settle()

    async def settle(self, seconds: float = 3) -> None:
        """Let the cards, icons and animations finish."""
        await asyncio.sleep(seconds)

    async def save(self, name: str) -> None:
        path = instance.SHOTS / self.demo.lang / f"{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        await self.page.screenshot(path=path, animations="disabled")
        size = path.stat().st_size
        warning = "  <- over 500 kB" if size > 500_000 else ""
        print(f"{path.relative_to(instance.ROOT)} ({size // 1000} kB){warning}")


async def _launch(playwright):
    try:
        return await playwright.chromium.launch(channel="chrome")
    except Exception:
        try:
            return await playwright.chromium.launch()
        except Exception as error:
            raise SystemExit(
                "No browser. Install Google Chrome, or run "
                f"`{instance.VENV}/bin/playwright install chromium`"
            ) from error


@contextlib.asynccontextmanager
async def browse(
    demo: Demo,
    width: int,
    height: int,
    scheme: str = "light",
    storage: dict[str, str] | None = None,
) -> AsyncGenerator[Page]:
    """Open a signed-in browser. `storage` presets strings of localStorage."""
    tokens = {
        **demo.tokens,
        "hassUrl": demo.url,
        "clientId": f"{demo.url}/",
        "expires": int(time.time() * 1000) + 1_700_000,
    }
    values = {
        "hassTokens": json.dumps(tokens),
        "selectedLanguage": json.dumps(demo.lang),
        **(storage or {}),
    }
    script = "".join(
        f"localStorage.setItem({json.dumps(key)}, {json.dumps(value)});"
        for key, value in values.items()
    )
    async with async_playwright() as playwright:
        browser = await _launch(playwright)
        context = await browser.new_context(
            viewport={"width": width, "height": height},
            color_scheme=scheme,
            locale=demo.lang,
            timezone_id="Europe/Paris",
        )
        await context.add_init_script(script)
        try:
            yield Page(await context.new_page(), demo)
        finally:
            await browser.close()
