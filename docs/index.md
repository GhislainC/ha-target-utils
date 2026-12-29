# Target Utils

Template functions, an action, a trigger, a condition and a sensor
for Home Assistant
[targets](https://www.home-assistant.io/docs/scripts/perform-actions/#targeting-areas-and-devices).

## What is a target?

When you turn off "all the lights of the first floor, except the bathroom", you
give Home Assistant a **target**. In YAML, it looks like this:

```yaml
target:
  floor_id: first_floor
  exclude:
    area_id: bathroom
```

A target can list entities (`entity_id`), devices (`device_id`), areas
(`area_id`), floors (`floor_id`) and labels (`label_id`), and leave some of them
out with `exclude`.

Actions accept targets, but templates cannot tell which entities a target
selects. **Target Utils answers that question**, with Home Assistant's own code,
so a target means here exactly what it means in an action.

![The template editor showing the entities selected by three targets](images/template.png)

## What you get

| | Use it to |
|---|---|
| [Template functions](template-functions.md) | list, filter, combine and explain targets in any template |
| [Resolve action](action.md) | get the same answer in an automation or script, without templates |
| [Target sensor](target-sensor.md) | follow a target on a dashboard or in a trigger |
| [Trigger](trigger.md) | start an automation when entities join or leave a target |
| [Condition](condition.md) | test how many entities of a target are in a state |
| [Recipes](recipes.md) | copy complete, working examples |

## Start here

1. [Install the integration](installation.md). It takes a few minutes.
2. Follow your [first steps](first-steps.md).

Requires Home Assistant 2026.11.0 or later.
