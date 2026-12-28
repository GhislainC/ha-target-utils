---
name: fix-upstream-break
description: Fix the tests failing on a new Home Assistant beta or release. Use for an issue titled "Tests fail on Home Assistant X", opened by the daily "New Home Assistant" workflow, or before raising the version of the tests.
---

# Fix an upstream break

The issue names the version. Reproduce with exactly it:

```shell
uv run --isolated --no-project --python 3.14 \
  --with 'pytest-homeassistant[bluetooth]==VERSION' pytest
```

1. Check that the same tests pass with `uv run pytest`, to separate an upstream
   change from a fault already here.
2. Find the change in Home Assistant itself: compare the installed sources of
   both versions, then read the pull request or the developer blog. Do not guess
   from the error message.
3. Fix so that the code works on **both** the oldest supported version
   (`hacs.json`) and the new one. Never skip or weaken a test.
4. If that is impossible, raising the oldest supported version is the
   maintainer's choice, and a breaking change for some users.
5. Run the tests on the three versions: oldest, `uv.lock`, new. For what tests do
   not show, start the demo with `--ha-version VERSION`
   (see `test-in-home-assistant`).

A version with an open issue is not tested again: closing the issue starts that
again the next day. To test now:
`gh workflow run homeassistant.yaml -f version=VERSION`.
