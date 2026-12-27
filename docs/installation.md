# Installation

Requires Home Assistant 2026.11.0 or later.

## 1. Download

=== "With HACS"

    [![Open this repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=GhislainC&repository=ha-target-utils&category=integration)

    Use this button to open the repository in
    [HACS](https://hacs.xyz/), and download **Target Utils**.

=== "By hand"

    Unzip `target_utils.zip` from the
    [latest release](https://github.com/GhislainC/ha-target-utils/releases/latest)
    into `custom_components/target_utils` in your configuration folder.

## 2. Add the package

Add this to `configuration.yaml`:

```yaml
homeassistant:
  packages:
    target_utils:
      target_utils:
```

If you already have a `homeassistant:` or `packages:` section, add to it instead
of writing a second one. [Why is this needed?](#why-the-package)

## 3. Restart and add the integration

1. Restart Home Assistant.
2. Go to *Settings > Devices & services > Add integration* and pick
   **Target Utils**.

Continue with your [first steps](first-steps.md).

## Why the package

Home Assistant has no official way for a custom integration to add template
functions. Without the package, Target Utils loads after automations, scripts and
template entities have checked their templates. At each start, those which use a
**filter** (`target | resolve_target`) or the **test** form of `in_target`
(`x is in_target(target)`) are then rejected and disabled, even though they work
in the template editor and after a reload.

The package makes Home Assistant load Target Utils while it reads the
configuration, before any template is checked.

Without it, only use the forms which are checked later:

| Works without the package | Needs the package |
|---|---|
| `resolve_target(target)` | `target | resolve_target` |
| `in_target('light.a', target)` | `'light.a' is in_target(target)` |
| `reject('is_group')`, `select('is_group')` | |

## Remove

1. In *Settings > Devices & services > Target Utils*, delete the integration.
2. Remove the package from `configuration.yaml`.
3. Remove **Target Utils** in HACS, or delete
   `custom_components/target_utils`.
4. Restart Home Assistant.

Templates, actions and automations which use Target Utils stop working.
