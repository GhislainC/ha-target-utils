# Condition: entities of a target in a state

A **condition** decides whether an automation goes on. This one counts the
entities of a target which are in a state, for example "at least two lights of
the ground floor are on".

Home Assistant's own conditions already test whether *any* or *all* entities of a
target are in a state. Use this one when the number matters.

## Add it to an automation

1. Go to *Settings > Automations & scenes* and open an automation.
2. Select **Add condition** and search for **Entities of a target in a state**.
3. Pick the target, the state, and how many entities are needed.

![The automation editor with the condition: at least 2 lights of the ground floor on](images/condition-editor.png)

## In YAML

At least two lights of the ground floor are on:

```yaml
condition: target_utils.entities_in_state
target:
  floor_id: ground_floor
options:
  domain: light
  state: "on"
  at_least: 2
```

No light is on:

```yaml
condition: target_utils.entities_in_state
target:
  floor_id: ground_floor
options:
  domain: light
  state: "on"
  at_least: 0
  at_most: 0
```

## Options

| Option | Default | Meaning |
|---|---|---|
| `state` | required | the state which counts, or a list of states |
| `at_least` | `1` | the lowest number of entities in these states |
| `at_most` | no limit | the highest number of them |
| `domain` | all | only count the entities of these domains |
| `expand_group` | `true` | replace a targeted group by its members |
| `primary_entities_only` | `true` | skip configuration and diagnostic entities of targeted devices, areas and floors |

Write states between quotes: YAML reads a bare `on` or `off` as true or false,
which the condition rejects.

To count *none*, set both `at_least` and `at_most` to `0`.

The target may have an `exclude` part, as in actions. `entity_id: all` is not
accepted. An entity which does not exist, or has no state, does not count.
