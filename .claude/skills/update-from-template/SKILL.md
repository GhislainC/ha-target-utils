---
name: update-from-template
description: Keep the files shared between integrations in step with ha-integration-template, with Copier. Use before changing a workflow, a guide, scripts/demo or other tooling, or to bring template changes into this repository.
---

# Update from the template

`.copier-answers.yml` says which template and version this repository follows.

## Where a change belongs

Ask of each new feature or fix: would another integration want it? If so, it
goes to the template, even when it was found here and no other repository has
asked. A copy kept here helps one repository and drifts from the others.

- **In the template**, if the other integrations should have it: workflows,
  guides, `scripts/demo/` (not the scenario), tooling, the general parts of
  `AGENTS.md` and `CONTRIBUTING.md`.
- **Here only**, for this integration: its code, tests, documentation,
  `pyproject.toml`, the demo scenario and configuration, and its own parts of
  shared files (rules in `AGENTS.md`, footer of the release notes, issue forms).

A local change to a shared file is kept by updates, but must then be maintained
here.

## Bring the template's changes here

From a branch, with nothing uncommitted:

```shell
uvx copier update --defaults
git status
git grep -nE '^(<<<<<<<|>>>>>>>)'     # conflicts to resolve
```

- Keep this repository's parts when resolving.
- For a GitHub Action, keep the newer commit SHA and its version comment:
  Dependabot updates them in each repository.
- Run the tests and `prek`, then open a pull request.

Updates follow the tags of the template, not its `main`.

## Change the template

1. Clone it, and edit under `template/`. A file ending in `.jinja` is rendered,
   any other is copied as it is (workflows are).
2. Its CI generates sample integrations and checks them.
3. Once merged, tag it (`vX.Y.Z`), then update each integration.

When Dependabot raises an Action here, carry the SHA to the template.
