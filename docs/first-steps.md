# First steps

This page tries Target Utils without changing anything in your home.

## Open the template editor

Go to *Settings > Tools > Template* (*Developer tools* in some versions). What
you type on the left is evaluated at once on the right.

## Find your IDs

A target uses IDs, not names: the area *Living room* usually has the ID
`living_room`. These templates list yours:

```jinja
{{ floors() }}
{{ areas() }}
{{ labels() }}
```

## Resolve a target

Replace `ground_floor` with one of your floors, or use `area_id` with one of your
areas:

```jinja
{{ resolve_target({'floor_id': 'ground_floor'}, domain='light') }}
```

In the example house of this documentation, the result is:

```text
['light.kitchen_ceiling', 'light.living_room_ceiling', 'light.living_room_lamp']
```

![Three templates and their results in the template editor](images/template.png)

## Use it in an action

The same list can be the target of an action:

```yaml
- action: light.turn_off
  target:
    entity_id: >
      {{ resolve_target({'floor_id': 'ground_floor'}, domain='light')
         | select('is_state', 'on') | list }}
```

This turns off the lights of the floor which are on. The
[recipes](recipes.md) build on this.
