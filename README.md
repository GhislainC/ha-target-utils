# Target Utils

[![Coverage](https://codecov.io/gh/GhislainC/ha-target-utils/graph/badge.svg)](https://codecov.io/gh/GhislainC/ha-target-utils)

Template functions, an action and a sensor around Home Assistant
[target](https://www.home-assistant.io/docs/scripts/perform-actions/#targeting-areas-and-devices)
dictionaries (`entity_id`, `device_id`, `area_id`, `floor_id`, `label_id` and
`exclude`).

Targets are resolved by Home Assistant's own code, so they mean here exactly what
they mean in an action.

Requires Home Assistant 2026.11.0 or later.

<!-- ha-marketplace:exclude-start -->

## Installation

[![Open this repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=GhislainC&repository=ha-target-utils&category=integration)

Use this button to open the repository in HACS, and download **Target Utils**.
Or, by hand, unzip `target_utils.zip` from the
[latest release](https://github.com/GhislainC/ha-target-utils/releases/latest)
into `custom_components/target_utils` in your configuration folder.

<!-- ha-marketplace:exclude-end -->

## Setup

1. Add this to `configuration.yaml` (see [why](#why-the-package)):

   ```yaml
   homeassistant:
     packages:
       target_utils:
         target_utils:
   ```

2. Restart Home Assistant.
3. Go to *Settings > Devices & services > Add integration* and pick
   **Target Utils**.

### Why the package

Home Assistant has no official way for a custom integration to add template
functions. Without the package, Target Utils loads after automations, scripts and
template entities have checked their templates. At each start, those which use a
**filter** (`target | resolve_target`) or the **test** form of `in_target`
(`x is in_target(target)`) are then rejected and disabled, even though they work in
the developer tools and after a reload.

The package makes Home Assistant load Target Utils while it reads the
configuration, before any template is checked.

Without it, only use the forms which are checked later:

| Works without the package | Needs the package |
|---|---|
| `resolve_target(target)` | `target \| resolve_target` |
| `in_target('light.a', target)` | `'light.a' is in_target(target)` |
| `reject('is_group')`, `select('is_group')` | |

## Template functions

| Function | Result |
|---|---|
| `resolve_target(target)` | entity IDs the target selects, sorted |
| `target_devices(target)` | device IDs the target reaches |
| `target_areas(target)` | area IDs the target reaches |
| `in_target(entity_id, target)` | is the entity selected? Also a test |
| `is_group(entity_id)` | is the entity a group? Also a test |
| `merge_targets(target, ...)` | a target selecting everything the others do |
| `exclude_from_target(target, excluded)` | the target with a bigger `exclude` block |
| `explain_target(target)` | what each item adds or removes, and what is missing |

All but `is_group` and `in_target` are also filters.

`resolve_target`, `in_target` and `explain_target` accept:

- `expand_group` (default `true`): replace a targeted group by its members.
- `primary_entities_only` (default `true`): skip configuration and diagnostic
  entities of targeted devices, areas and floors.

`resolve_target` also accepts `domain`, a domain or a list of domains:

```jinja
{{ resolve_target(target, domain='light') }}
```

### Behaviour to know

- A value which is not a dictionary resolves to nothing. An invalid entity ID is
  an error.
- Only *directly* targeted groups are expanded, not those found through an area,
  floor or label. As in actions, group helpers made in the UI (a light group, for
  instance) stay one entity: pass the result to `expand()` to open them.
- `entity_id: all` is about entities. Devices and areas come from the other keys.
- `merge_targets` refuses targets with an `exclude` block, because different
  exclusions cannot be combined. Merge first, then use `exclude_from_target`.
- `reject` and `select` return generators: add `| list` before `count`.
- As with `area_entities`, moving a device to another area does not by itself
  render a template again. Use a [target sensor](#target-sensor) for that.
- The functions are not available in limited templates (some triggers).

## Action `target_utils.resolve`

```yaml
- action: target_utils.resolve
  target:
    floor_id: first
    exclude:
      area_id: bathroom
  data:
    domain: light
  response_variable: resolved
```

The response holds `entities`, `devices`, `areas` and `missing` (referenced items
which do not exist). Entities the user is not allowed to read are left out.

## Target sensor

*Settings > Devices & services > Target Utils > Add target sensor.*

Its state is the number of entities the target selects, and its `entity_id`
attribute lists them. It follows changes of areas, devices, labels and groups, so
it can be used in dashboards and as an automation trigger.

## Recipes

Turn off only the lights which are on:

```yaml
- variables:
    on_lights: >
      {{ resolve_target(target, domain='light')
         | select('is_state', 'on') | list }}
- if: "{{ on_lights | count > 0 }}"
  then:
    - action: light.turn_off
      target:
        entity_id: "{{ on_lights }}"
```

Light the room being cleaned and darken the rest of the floor, ignoring groups:

```yaml
- variables:
    room:
      area_id: "{{ states('sensor.vacuum_area') }}"
    lights_on: >
      {{ resolve_target(room, domain='light') | reject('is_group') | list }}
    lights_off: >
      {{ resolve_target({'floor_id': 'second'}, domain='light')
         | reject('is_group') | reject('in', lights_on) | list }}
```

Only react to entities of a blueprint's target:

```yaml
conditions:
  - "{{ in_target(trigger.entity_id, target) }}"
```

## Contributing

Bug reports, ideas and pull requests are welcome: see
[CONTRIBUTING.md](CONTRIBUTING.md).
