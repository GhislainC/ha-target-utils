---
name: take-screenshots
description: Take or update the screenshots of the documentation, the README or a pull request, from the demo instance. Use when the interface changes, when a page needs an image, or when a pull request with a visible change needs screenshots.
---

# Take screenshots

Always from the demo instance, never from a real installation: no personal names,
addresses or devices.

```shell
uv run python -m scripts.demo start
uv run python -m scripts.demo shots            # all, into .demo/shots/<language>/
uv run python -m scripts.demo shots NAME       # one
uv run python -m scripts.demo shots --apply    # also copy them into docs/
uv run python -m scripts.demo stop
```

Take them on the Home Assistant of `uv.lock`, the default: the scenario may not
fit the interface of another version.

It uses the installed Google Chrome, else the Chromium of Playwright
(`.demo/venv/bin/playwright install chromium`).

**Look at every image** before using it: a loading spinner, an error toast or a
cut-off dialog is easy to miss. Apply only the images which changed for a reason:
dates and versions differ at each run.

## Add an image

In `scripts/demo/scenario.py`, write a function and add it to `SHOTS`:

```python
async def dashboard(demo: Demo) -> None:
    await demo.dashboard("demo", "Demo", [{"type": "markdown", "content": "Hi"}])
    async with browse(demo, 600, 400) as page:
        await page.go("/demo/0", "Hi")   # waits for this text
        await page.save("dashboard")
```

- Click and fill by role or text (`page.page.get_by_role(...)`), never at
  coordinates.
- Choose the smallest window which shows the subject, so that the text stays
  readable in the documentation.
- Give one function per image, and set up in it what it shows.

## In the documentation

- The file goes in `docs/images/`, or `docs/<language>/images/`, under 500 kB,
  one image per language.
- Give it an alternative text which says what it shows.
- Build the documentation in strict mode: it fails on a missing image.
- An image of the README needs a full `https://raw.githubusercontent.com/…` URL,
  which HACS can display.

## In a pull request

Do not commit the images of a pull request. Take them, then give the person the
files to drop into the description on GitHub. An agent never invents a
screenshot: if one is missing, say so.
