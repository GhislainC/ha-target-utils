---
name: test-in-home-assistant
description: Try this integration in a running Home Assistant - the throwaway demo instance, a development instance, or a real installation. Use to check a change beyond the unit tests, to run a documentation example, to reproduce a bug, or when asked to test on a real Home Assistant.
---

# Test in Home Assistant

The unit tests come first (`uv run pytest`). This is for what they do not show:
the user interface, a restart, automations, live data.

## Choose the instance

| Instance | Use it for | May be changed |
|---|---|---|
| Demo (`scripts/demo`) | Almost everything | Freely |
| Development instance | A change next to other integrations | When its owner asks |
| Real installation | What only real devices or data show | Only with agreement, each time |

Use the demo unless there is a reason not to.

## Demo instance

A throwaway Home Assistant with a fictional house, running your working copy,
reachable from this computer only. Linux (or WSL) and `uv` are needed.

```shell
uv run python -m scripts.demo start     # http://127.0.0.1:<port>, demo / demo-password
uv run python -m scripts.demo status
uv run python -m scripts.demo logs -n 100
uv run python -m scripts.demo stop      # reset: also forget its configuration
```

The first start installs Home Assistant in `.demo/venv` and takes a few minutes.
`PORT` is in `scripts/demo/scenario.py`.

Try templates and actions without the browser:

```shell
echo "{{ states.light | map(attribute='entity_id') | list }}" \
  | uv run python -m scripts.demo render -
uv run python -m scripts.demo call light.turn_off '{"entity_id": "all"}'
uv run python -m scripts.demo call DOMAIN.ACTION '{...}' --response
```

`render` takes a file of several templates, separated by lines of `---`. The data
of `call` is flat: `entity_id`, `area_id` and other targets go beside the other
fields.

To test on another version, for instance the oldest supported one:

```shell
uv run python -m scripts.demo reset
uv run python -m scripts.demo start --ha-version VERSION
```

- A change to Python code needs `stop` then `start`.
- To add something to the house or to the setup, edit `scripts/demo/scenario.py`
  or `scripts/demo/configuration.yaml`, not the files in `.demo/`.
- `automations.yaml` to try is `.demo/config/automations.yaml`; reload with
  `call automation.reload`.
- Never remove the check which stops a demo reachable from the network, and never
  use port 8123, which is for a real or development instance.

## Development instance

A Home Assistant run from a checkout of its source, or any instance of your own
made for tests. From its folder, with the path of this repository:

1. If `config/custom_components/DOMAIN` exists, move it **out** of
   `custom_components`, or it is loaded too.
2. Link the working copy:
   `ln -s /path/to/this/repository/custom_components/DOMAIN config/custom_components/DOMAIN`
3. Restart Home Assistant. An agent asks the person to restart an instance which
   the agent did not start.
4. The integration shows version `0.0.0`, which is normal for unreleased code.

The instance runs whichever branch is checked out in this repository. Say so, and
put the previous copy back when done.

## Real installation

The Home Assistant which runs someone's home. Rules for an agent:

- Read states, logs, history and templates only when asked to test there.
- **Ask before each write**, saying what will change: copying files, restarting,
  creating, changing or deleting anything, running an action on a device.
- Make sure that there is a recent backup before installing.
- Never run an action which unlocks, opens, heats or sounds an alarm just to
  test.
- Remove the test automations, helpers and dashboards afterwards, and check that
  they are gone.
- Keep names, addresses and device lists out of the repository, issues and pull
  requests.

To install an unreleased version, copy `custom_components/DOMAIN` into
`/config/custom_components/DOMAIN` (keep the old folder elsewhere), then restart.
HACS overwrites it at the next update.

## Report

Say which instance and Home Assistant version were used, what was checked, and
what was **not**: a trigger fired by hand instead of waiting for its time, an
action replaced by a notification, a device which the demo does not have.
