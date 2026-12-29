# Target sensor

A sensor which follows a target. Its state is the number of entities the target
selects, and its `entity_id` attribute lists them. It follows changes of areas,
devices, labels and groups, so it can be used in dashboards and as a trigger. A
sensor never counts itself, even when its target includes it.

## Add a sensor

1. Go to *Settings > Devices & services > Target Utils*.
2. Select **Add target sensor**.
3. Give it a name, pick a target, and submit.

![The form of a target sensor, with a name, a floor as target and the domain light](images/target-sensor-form.png)

The fields have the same meaning as those of the [action](action.md#fields). To
change a sensor later, select the cog next to it.

The sensor counts the entities **selected** by the target, whatever their state.
To count those which are on:

```jinja
{{ state_attr('sensor.ground_floor_lights', 'entity_id')
   | select('is_state', 'on') | list | count }}
```

## Get told when the selection changes

To know which entities joined or left, without a sensor, use the
[trigger](trigger.md). With a sensor, the automation gets the whole list:
for a sensor named *Night lights*, this one reports each change of the entities it
selects, for example when you give the label to one more light:

```yaml
alias: Tell me when the night lights change
triggers:
  - trigger: state
    entity_id: sensor.night_lights
    attribute: entity_id
actions:
  - action: persistent_notification.create
    data:
      title: Night lights
      message: >
        {{ state_attr('sensor.night_lights', 'entity_id') | join(', ') }}
```

The recorder keeps the state of the sensor, not the `entity_id` attribute.
