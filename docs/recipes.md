# Recipes

Each recipe is a complete example. Replace the floors, areas and entities with
yours ([how to find their IDs](first-steps.md#find-your-ids)). To use one, create
an automation in *Settings > Automations & scenes*, open the three-dot menu,
choose *Edit in YAML* and paste.

## Turn off only the lights which are on

```yaml
alias: Turn off the ground floor lights which are on
triggers:
  - trigger: time
    at: "23:30:00"
actions:
  - variables:
      on_lights: >
        {{ resolve_target({'floor_id': 'ground_floor'}, domain='light')
           | select('is_state', 'on') | list }}
  - if: "{{ on_lights | count > 0 }}"
    then:
      - action: light.turn_off
        target:
          entity_id: "{{ on_lights }}"
```

## Light the room being cleaned

Light the room a vacuum cleaner is in and darken the rest of the floor, ignoring
groups. `sensor.vacuum_area` stands for an entity whose state is an area ID. The
condition keeps the lights as they are when that state is not an area of the
floor, for example when the sensor is unavailable.

```yaml
alias: Light the room being cleaned
triggers:
  - trigger: state
    entity_id: sensor.vacuum_area
conditions:
  - "{{ states('sensor.vacuum_area') in floor_areas('ground_floor') }}"
actions:
  - variables:
      room:
        area_id: "{{ states('sensor.vacuum_area') }}"
      lights_on: >
        {{ resolve_target(room, domain='light') | reject('is_group') | list }}
      lights_off: >
        {{ resolve_target({'floor_id': 'ground_floor'}, domain='light')
           | reject('is_group') | reject('in', lights_on) | list }}
  - action: light.turn_on
    target:
      entity_id: "{{ lights_on }}"
  - action: light.turn_off
    target:
      entity_id: "{{ lights_off }}"
```

## Use a target in a blueprint

A blueprint can ask for a target and check whether an entity belongs to it. This
one switches off again what was left on for 30 minutes, except in the places you
choose. Save it as
`blueprints/automation/target_utils/switch_off_unless_kept.yaml`:

```yaml
blueprint:
  name: Switch off again, except where you want to keep it on
  domain: automation
  input:
    switches:
      name: Switches to watch
      selector:
        entity:
          domain: switch
          multiple: true
    keep_on:
      name: Keep these on
      selector:
        target:
      default: {}

triggers:
  - trigger: state
    entity_id: !input switches
    to: "on"
    for:
      minutes: 30

variables:
  keep_on: !input keep_on

conditions:
  - "{{ not in_target(trigger.entity_id, keep_on) }}"

actions:
  - action: switch.turn_off
    target:
      entity_id: "{{ trigger.entity_id }}"
```

## List the lights on in a dashboard

Add a *Markdown* card with this content:

```jinja
{% set lights = resolve_target({'floor_id': 'ground_floor'}, domain='light')
   | select('is_state', 'on') | list %}
**{{ lights | count }} lights on downstairs**

{% for light in lights %}
- {{ state_attr(light, 'friendly_name') }}
{% endfor %}
```

![A dashboard card listing two lights which are on](images/dashboard-card.png)

## Catch up a light which joins at night

When a light is added to the ground floor while the others are off for the night,
turn it off too:

```yaml
alias: Turn off a light which joins the ground floor at night
triggers:
  - trigger: target_utils.entities_changed
    target:
      floor_id: ground_floor
    options:
      domain: light
conditions:
  - "{{ trigger.added | count > 0 }}"
  - condition: time
    after: "23:30:00"
    before: "06:00:00"
actions:
  - action: light.turn_off
    target:
      entity_id: "{{ trigger.added }}"
mode: queued
```

## Close up when several lights were left on

At midnight, turn the ground floor off only if at least two lights are still on,
since a single one is likely kept on purpose:

```yaml
alias: Turn off the ground floor when several lights were left on
triggers:
  - trigger: time
    at: "00:00:00"
conditions:
  - condition: target_utils.entities_in_state
    target:
      floor_id: ground_floor
    options:
      domain: light
      state: "on"
      at_least: 2
actions:
  - action: light.turn_off
    target:
      floor_id: ground_floor
```

## Find what a target is missing

An area or label removed by mistake silently makes an automation do less. This
one tells you, when Home Assistant starts and every day at noon:

```yaml
alias: Report a target which points to something missing
triggers:
  - trigger: homeassistant
    event: start
  - trigger: time
    at: "12:00:00"
actions:
  - variables:
      target:
        area_id:
          - kitchen
          - garage
      missing: >
        {{ explain_target(target).missing.values() | sum(start=[]) }}
  - if: "{{ missing | count > 0 }}"
    then:
      - action: persistent_notification.create
        data:
          title: Missing from a target
          message: "{{ missing | join(', ') }}"
```
