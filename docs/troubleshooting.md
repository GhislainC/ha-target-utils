# Troubleshooting

## An automation is disabled after a restart

It uses a filter, or `x is in_target(target)`, and the package is missing. Add
[the package](installation.md#why-the-package) and restart.

## The functions are unknown in a trigger

Some templates, such as those of certain triggers, are *limited templates*. The
functions are not available there. Use them in conditions or actions instead.

## The log says the template functions are not available

Your version of Home Assistant is not supported for the template functions. The
action and the sensors keep working. Update Target Utils, and if that does not
help, [open an issue](https://github.com/GhislainC/ha-target-utils/issues/new/choose).

## A template does not update

As with `area_entities`, moving a device to another area does not by itself
render a template again. Use a [target sensor](target-sensor.md) for that.

## The result is not what I expected

[`explain_target`](template-functions.md#explain_target) shows what each item
adds or removes. Also check these:

- A value which is not a dictionary resolves to nothing:
  `resolve_target('light.kitchen_ceiling')` is `[]`. Write
  `resolve_target({'entity_id': 'light.kitchen_ceiling'})`.
- An invalid entity ID is an error.
- Only *directly* targeted groups are expanded, not those found through an area,
  floor or label. As in actions, group helpers made in the UI (a light group, for
  instance) stay one entity: pass the result to `expand()` to open them.
- `entity_id: all` is about entities. Devices and areas come from the other keys.
- `reject` and `select` return generators: add `| list` before `count`.
