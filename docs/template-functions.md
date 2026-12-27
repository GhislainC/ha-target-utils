# Template functions

The results below come from an example house with two floors:

| Floor | Area | Entities |
|---|---|---|
| `ground_floor` | `living_room` | `light.living_room_ceiling`, `light.living_room_lamp` (label `night`), `switch.tv_plug` |
| `ground_floor` | `kitchen` | `light.kitchen_ceiling`, `switch.coffee_maker` |
| `first_floor` | `bedroom` | `light.bedroom_ceiling`, `light.bedside_lamp` (label `night`) |
| `first_floor` | `bathroom` | `light.bathroom_mirror` |

The group `group.evening_lights` holds the living room lamp and the bedside lamp.

A *function* is written `name(x)`, a *filter* `x | name`, and a *test*
`x is name`. Filters and the `is in_target` test need
[the package](installation.md#why-the-package).

| Function | Result | Also a |
|---|---|---|
| [`resolve_target`](#resolve_target) | entity IDs the target selects, sorted | filter |
| [`target_devices`](#target_devices-and-target_areas) | device IDs the target reaches | filter |
| [`target_areas`](#target_devices-and-target_areas) | area IDs the target reaches | filter |
| [`in_target`](#in_target) | is the entity selected? | test |
| [`is_group`](#is_group) | is the entity a group? | test |
| [`merge_targets`](#merge_targets) | a target selecting everything the others do | filter |
| [`exclude_from_target`](#exclude_from_target) | the target with a bigger `exclude` block | filter |
| [`explain_target`](#explain_target) | what each item adds or removes, and what is missing | filter |

## `resolve_target`

`resolve_target(target, expand_group=true, primary_entities_only=true, domain=none)`

```jinja
{{ resolve_target({'area_id': 'living_room'}) }}
```

```text
['light.living_room_ceiling', 'light.living_room_lamp', 'switch.tv_plug']
```

`domain` keeps one domain, or a list of domains:

```jinja
{{ {'floor_id': 'ground_floor'} | resolve_target(domain=['light', 'switch']) }}
```

```text
['light.kitchen_ceiling', 'light.living_room_ceiling', 'light.living_room_lamp', 'switch.coffee_maker', 'switch.tv_plug']
```

`exclude` removes items:

```jinja
{{ resolve_target({'floor_id': 'first_floor', 'exclude': {'area_id': 'bathroom'}}) }}
```

```text
['light.bedroom_ceiling', 'light.bedside_lamp']
```

## Common options

`resolve_target`, `in_target` and `explain_target` accept:

`expand_group` (default `true`)
:   Replace a targeted group by its members. With `false`,
    `resolve_target({'entity_id': 'group.evening_lights'}, expand_group=false)`
    gives `['group.evening_lights']` instead of the two lamps.

`primary_entities_only` (default `true`)
:   Skip the configuration and diagnostic entities of targeted devices, areas and
    floors. With `false`, the living room also gives
    `sensor.living_room_lamp_signal_strength`.

## `target_devices` and `target_areas`

```jinja
{{ target_areas({'floor_id': 'ground_floor'}) }}
{{ target_devices({'area_id': 'kitchen'}) }}
```

```text
['kitchen', 'living_room']
['5bcdec89058e561a7fdd16abec19cd1b', '74861bf17191172e8e5f3b95387a6064']
```

## `in_target`

`in_target(entity_id, target, expand_group=true, primary_entities_only=true)`

```jinja
{{ in_target('light.bedside_lamp', {'label_id': 'night'}) }}
{{ 'light.kitchen_ceiling' is in_target({'label_id': 'night'}) }}
```

```text
True
False
```

## `is_group`

```jinja
{{ is_group('group.evening_lights') }}
{{ ['group.evening_lights', 'light.kitchen_ceiling'] | reject('is_group') | list }}
```

```text
True
['light.kitchen_ceiling']
```

## `merge_targets`

```jinja
{{ merge_targets({'area_id': 'kitchen'}, {'label_id': 'night'}) }}
```

```text
{'area_id': ['kitchen'], 'label_id': ['night']}
```

Targets with an `exclude` block are refused, because different exclusions cannot
be combined. Merge first, then use `exclude_from_target`.

## `exclude_from_target`

```jinja
{{ exclude_from_target({'floor_id': 'first_floor'}, {'entity_id': 'light.bedside_lamp'}) }}
```

```text
{'floor_id': ['first_floor'], 'exclude': {'entity_id': ['light.bedside_lamp']}}
```

## `explain_target`

Useful when a target does not select what you expect. Here, the area `garage`
does not exist:

```jinja
{{ explain_target({'area_id': ['kitchen', 'garage'],
                   'exclude': {'entity_id': 'switch.coffee_maker'}}) }}
```

The result, laid out as YAML and with shortened device IDs:

```yaml
includes:
  - type: area
    id: garage
    entities: []
    referenced_areas: [garage]
    referenced_devices: []
  - type: area
    id: kitchen
    entities: [light.kitchen_ceiling, switch.coffee_maker]
    referenced_areas: [kitchen]
    referenced_devices: [5bcdec…, 74861b…]
excludes:
  - type: entity
    id: switch.coffee_maker
    removed:
      - type: area
        id: kitchen
        entities: [switch.coffee_maker]
missing:
  entities: []
  devices: []
  areas: [garage]
  floors: []
  labels: []
```
