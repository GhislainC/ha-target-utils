# Trigger: entities of a target changed

A **trigger** is what starts an automation. This one starts it when entities join
or leave a target: you give a label to one more light, move a device to another
area, or add a member to a group.

It does not fire when an entity changes state. For that, use the triggers of
Home Assistant.

## Add it to an automation

1. Go to *Settings > Automations & scenes* and create an automation.
2. Select **Add trigger** and search for **Entities of a target changed**.
3. Pick the target: areas, devices, entities, floors or labels.

![The automation editor with the trigger, the label Night as target and the domain light](images/trigger-editor.png)

## In YAML

```yaml
alias: Tell me when the night lights change
triggers:
  - trigger: target_utils.entities_changed
    target:
      label_id: night
    options:
      domain: light
actions:
  - action: persistent_notification.create
    data:
      title: Night lights
      message: >
        Added: {{ trigger.added | join(', ') or 'none' }}.
        Removed: {{ trigger.removed | join(', ') or 'none' }}.
mode: queued
```

`mode: queued` handles every change when several come one after the other.

## What the automation receives

| Variable | Content |
|---|---|
| `trigger.added` | the entity IDs which the target now selects |
| `trigger.removed` | the entity IDs which it no longer selects |

Both are lists, sorted, and one of them is empty when entities only join or only
leave. A renamed entity is in both: its old ID leaves and its new one joins.

## Options

All are optional, with the meaning they have in the
[action](action.md#fields).

| Option | Default | Meaning |
|---|---|---|
| `domain` | all | only follow the entities of these domains |
| `expand_group` | `true` | replace a targeted group by its members |
| `primary_entities_only` | `true` | skip configuration and diagnostic entities of targeted devices, areas and floors |

The target may have an `exclude` part, as in actions. `entity_id: all` is not
accepted.

## What is not reported

- Changes made while the automation is off, or before Home Assistant has started.
  The trigger compares with what the target selected when it started to watch.
- A group which is being reloaded: the trigger waits for it to come back, and
  reports only what differs then. While a targeted group stays unavailable after
  a reload, nothing is reported for the whole target.
- The removal of an old-style group (`group:` in YAML), which looks like a
  reload. A group made in YAML without a `unique_id` is reported as leaving and
  joining again when it is reloaded.
