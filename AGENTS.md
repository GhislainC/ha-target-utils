# Instructions for coding agents

Home Assistant custom integration with template functions, an action, a
trigger, a condition and a sensor around target dicts (entity, device, area, floor, label, exclude).

[CONTRIBUTING.md](CONTRIBUTING.md) applies to you too: read it before changing
anything.

## Layout

In `custom_components/target_utils/`:

- `resolver.py`: prepare target dicts and shape what Home Assistant resolves.
- `template_ext.py`: the template functions and their registration.
- `services.py` and `services.yaml`: the `target_utils.resolve` action.
- `sensor.py`: the target sensors.
- `trigger.py` and `triggers.yaml`: the `target_utils.entities_changed` trigger.
- `condition.py` and `conditions.yaml`: the `target_utils.entities_in_state`
  condition.
- `tracker.py`: follow what a target selects, for the sensors, the trigger and
  the condition.
- `config_flow.py`, `const.py`.

The documentation site is in `docs/`, with its navigation in `zensical.toml`.

## Commands

```shell
uv run pytest                                   # all tests
uv run pytest tests/test_template.py -k NAME   # some tests
uv run prek run --all-files                     # lint, format, type check
uv run --group docs zensical build --clean --strict   # documentation
uv run python -m scripts.demo start             # a throwaway Home Assistant
```

Always go through `uv run`, never a global Python or `pip`. The tests and `prek`
must pass before you say the work is done. Say what you did not run.

## Guides

Read the guide before doing what it covers. They are agent skills, in
`.claude/skills/` (`.agents/skills/` is the same folder).

- [Test in Home Assistant](.claude/skills/test-in-home-assistant/SKILL.md): the
  demo instance, a development instance, or a real installation.
- [Take screenshots](.claude/skills/take-screenshots/SKILL.md): for the
  documentation, the README or a pull request.
- [Follow up a pull request](.claude/skills/follow-up-pull-request/SKILL.md):
  checks and review comments.
- [Fix an upstream break](.claude/skills/fix-upstream-break/SKILL.md): the tests
  fail on a new Home Assistant.
- [Release](.claude/skills/release/SKILL.md): for the maintainer.
- [Update from the template](.claude/skills/update-from-template/SKILL.md): the
  files shared between integrations.

## A real Home Assistant

- Try a change in the demo instance first, which is yours to break.
- Someone's own installation, the one which runs their home: read from it only
  when they ask you to test there. Ask before each write: installing files,
  restarting, creating or changing anything.
- Stop only the processes which you started.

## Python and Home Assistant

- Python 3.14: `except A, B:` without parentheses is valid. Do not "fix" it.
- The code must work on both the oldest supported Home Assistant (`hacs.json`)
  and the one of `uv.lock`. Check APIs in the installed source, under `.venv`,
  rather than from memory.
- The integration is asynchronous: no blocking input or output in the event loop.
- Add no runtime requirement without the user's agreement.
- Comments say why, not what. Follow the style of the surrounding code.

## Do not

- Change `version` in `manifest.json`.
- Edit `uv.lock` by hand: `uv` writes it.
- Weaken, skip or delete a test to make it pass.
- Replace the commit SHA of a GitHub Action with a tag.
- Use the network in tests.

## Rules of this integration

- Targets are resolved by Home Assistant's own code, so that they mean what they
  mean in an action. Do not reimplement the resolution.
- Only `template_ext.py` relies on Home Assistant internals to add the template
  functions. Its failure must not take down the action and the sensors (see
  `__init__.py`).
- The template functions, their arguments, and the fields and response of the
  action are public: changing one is a breaking change.
- The action must only return entities which the user is allowed to read.
- Schemas use `probatio`, not `voluptuous`.
- Test a template function in each form it has (function, filter, test), and
  that templates render again when its result changes.

## Documentation

Follow *Documentation* in [CONTRIBUTING.md](CONTRIBUTING.md). In short:

- The README stays a short presentation. Details go in `docs/`.
- Write for beginners: the user interface first, then YAML.
- Run every example before stating its result. Do not invent output.
- Screenshots come from the demo instance, never from the user's.

## Shared files

The workflows, the guides, `scripts/demo/` (except the scenario and its
configuration) and most of the tooling come from
[ha-integration-template](https://github.com/GhislainC/ha-integration-template).
Before changing one, read the `update-from-template` guide.

**Improve the template, not only this repository**, when a new feature or a fix
would help every integration: a script, a check, a workflow, a guide, a rule.
Make it in the template, then bring it here. When you cannot (no access, or not
asked to push), say that it belongs there.

## Git and GitHub

- Never commit to `main`.
- Do not commit, push, open issues or pull requests, comment or publish a release
  unless the user asks for it.
- In a pull request, keep the sections of the template and report only the tests
  which were run.
- Tick exactly one box under *Type of change*, and in the checklist only what was
  done. Leave the box about reviewing the change to the person.
- Never invent a screenshot: say that one is missing.
