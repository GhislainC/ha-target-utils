---
name: release
description: Publish a new version of the integration and check what the release produced. For the maintainer only; use when the maintainer asks to prepare, publish or check a release.
---

# Release

Publishing the draft which Release Drafter keeps up to date *is* the release.
**Only the maintainer decides it**: an agent publishes only when asked to, in so
many words.

## Before

```shell
gh release list
gh release view vX.Y.Z          # the draft: version and notes
```

- `main` is green, and the draft's notes are about what `main` contains.
- The version follows the labels: a breaking change or a feature is a minor
  version, the rest a patch. Fix a wrong label, not the notes.
- The tag is `vX.Y.Z` (a pre-release such as `v1.0.0-beta.1` publishes no
  documentation).

## Publish

On GitHub, edit the draft and press *Publish release*, or:

```shell
gh release edit vX.Y.Z --draft=false
```

Tags `v*` are protected: a published version cannot be moved or deleted.

## After

Two workflows start. Check both, and what they made:

```shell
gh run list --workflow release.yaml --limit 1
gh run list --workflow docs.yaml --limit 1
dir=$(mktemp -d)
gh release download vX.Y.Z --dir "$dir"
unzip -p "$dir"/*.zip manifest.json     # "version" is the tag without the v
```

The documentation site shows the new version. A tab which was already open keeps
the old number: use a private window.

If the zip is wrong, fix it on `main` and release a new patch version.
