# Contributing

Bug reports, ideas and pull requests are welcome, in English.

## Issues

Use the [issue forms](https://github.com/GhislainC/ha-target-utils/issues/new/choose).
Before writing a large change, open an issue to discuss it.

Report a security problem privately, with
[*Report a vulnerability*](https://github.com/GhislainC/ha-target-utils/security/advisories/new),
not in an issue.

## Set up and check

With [uv](https://docs.astral.sh/uv/), which creates the environment on the
first run:

```shell
uv run pytest
uv run ruff check
uv run ruff format
uv run ty check
```

To see which lines the tests do not cover:

```shell
uv run pytest --cov --cov-report=term-missing
```

[prek](https://github.com/j178/prek) runs the linters, the formatter and the type
checker before each commit:

```shell
uv run prek install
uv run prek run --all-files
```

These tests use the Home Assistant version of `uv.lock`. Pull requests are also
tested on the oldest supported one, the `homeassistant` value of
[hacs.json](hacs.json). To do the same, put that value in place of `VERSION`:

```shell
uv run --isolated --no-project --python 3.14 \
  --with "pytest-homeassistant[bluetooth]==VERSION" pytest
```

The tests also run on each new Home Assistant beta and release, and an issue is
opened if they fail.

To try a change in a running Home Assistant:

```shell
uv run python -m scripts.demo start
```

## Guides

Step by step, for people and for coding agents:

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

## What a change needs

- One subject per pull request.
- A feature or a fix which would help every integration (a script, a check, a
  workflow, a guide) goes to the
  [template](https://github.com/GhislainC/ha-integration-template), not
  only here.
- A test for each fix or new feature.
- The documentation updated when the behaviour changes (see below).
- New or changed texts in `strings.json`, in `translations/en.json` (an
  identical copy) and in `translations/fr.json`, all under
  `custom_components/target_utils/`.
- The `version` of `manifest.json` left at `0.0.0`: releasing sets it.

## Documentation

The full documentation is in [docs/](docs/) and is published at
<https://ghislainc.github.io/ha-target-utils/> when a release is
published, so that it describes what users can install. The README is only a
short presentation: the main features, the installation and links.

A correction which cannot wait for a release is published by running the
*Documentation* workflow by hand on `main`. That publishes everything on `main`,
including what is not released yet.

To preview it while writing, or to build it as the checks do:

```shell
uv run --group docs zensical serve
uv run --group docs zensical build --clean --strict
```

Write for someone who has just started with Home Assistant:

- Say what something is for before how it works, and explain a term the first
  time it is used.
- Show the way through the user interface first, then YAML.
- Give complete examples which can be pasted, and run them before documenting
  their result.
- Use clear, short sentences, and headings which say what the reader wants to do.
- Give every image an alternative text, and never rely on colour alone.
- Take screenshots from the demo instance: never show personal names,
  addresses or devices. Keep each image under 500 kB, in `docs/images/`.
- A new page is added to `nav` in [zensical.toml](zensical.toml).

## Pull requests

Pull requests are squash merged. The title becomes the commit title and a line of
the release notes, so say what changes for users. The description stays on the
pull request: fill in the template, with screenshots of a visible change.

Each pull request has one label, which sets its section in the release notes and
the next version: `breaking-change` or `enhancement` (minor version), `bug`,
`documentation`, `maintenance` or `dependencies` (patch version), or
`skip-changelog`. The box ticked under *Type of change* sets it. Only maintainers
can edit labels, and a label which they set wins over the box.

The `checks` and `labels` checks must pass before merging.

CodeRabbit reviews the pull requests which change code, tests or workflows. For
a change too small to need it, put `@coderabbitai ignore` alone on a line of the
description. A comment `@coderabbitai review` asks for a review.

Codecov reports coverage when Python files or `pyproject.toml` change.

## AI-assisted contributions

You may use AI tools. The person who submits the change must have reviewed,
understood and tested it, and answers the review. An agent does not open issues
or pull requests, or post comments, unless that person asks for it.

The instructions for coding agents are in [AGENTS.md](AGENTS.md).

## Releasing

For the maintainer. Release Drafter keeps a draft release up to date. Publishing
it is the release: a workflow writes the version of the tag in `manifest.json`
and attaches the zip which HACS installs, and another publishes the
documentation.

## Licence

Contributions are under the [MIT licence](LICENSE) of this repository.
