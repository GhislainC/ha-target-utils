# Resolve action

The action `target_utils.resolve` answers what a target selects, for automations
and scripts which would rather not write a template.

## Try it

Go to *Settings > Tools > Actions*, pick **Resolve target**, choose a target and
select *Perform action*.

## In YAML

```yaml
- action: target_utils.resolve
  target:
    floor_id: first_floor
    exclude:
      area_id: bathroom
  data:
    domain: light
  response_variable: resolved
```

`resolved` then holds (device IDs shortened):

```yaml
entities:
  - light.bedroom_ceiling
  - light.bedside_lamp
devices: [18a294…, d185b1…]
areas:
  - bedroom
missing:
  entities: []
  devices: []
  areas: []
  floors: []
  labels: []
```

Use it in the next steps, for example `{{ resolved.entities }}`.

## Fields

| Field | Default | Meaning |
|---|---|---|
| `domain` | all | only keep the entities of these domains |
| `expand_group` | `true` | replace a targeted group by its members |
| `primary_entities_only` | `true` | skip configuration and diagnostic entities of targeted devices, areas and floors |

`missing` lists the referenced items which do not exist. Entities the user is not
allowed to read are left out of the response.
