# Target Utils

[![Release](https://img.shields.io/github/v/release/GhislainC/ha-target-utils)](https://github.com/GhislainC/ha-target-utils/releases/latest)
[![HACS](https://img.shields.io/badge/HACS-custom-41BDF5)](https://hacs.xyz/)
[![Validate](https://github.com/GhislainC/ha-target-utils/actions/workflows/validate.yaml/badge.svg?branch=main)](https://github.com/GhislainC/ha-target-utils/actions/workflows/validate.yaml)
[![Coverage](https://codecov.io/gh/GhislainC/ha-target-utils/graph/badge.svg)](https://codecov.io/gh/GhislainC/ha-target-utils)
[![Licence](https://img.shields.io/github/license/GhislainC/ha-target-utils)](LICENSE)

**Ask Home Assistant what a target selects.** "The lights of the first floor,
except the bathroom": actions understand it, and now your templates do too.

[**Documentation**](https://ghislainc.github.io/ha-target-utils/) ·
[First steps](https://ghislainc.github.io/ha-target-utils/first-steps/) ·
[Recipes](https://ghislainc.github.io/ha-target-utils/recipes/)

![The template editor showing the entities selected by three targets](https://raw.githubusercontent.com/GhislainC/ha-target-utils/main/docs/images/template.png)

## Features

- **[Template functions](https://ghislainc.github.io/ha-target-utils/template-functions/)**
  to list, filter, combine and explain targets.
- **[An action](https://ghislainc.github.io/ha-target-utils/action/)** giving the
  same answer to automations and scripts, without a template.
- **[A target sensor](https://ghislainc.github.io/ha-target-utils/target-sensor/)**
  following a target, set up from the user interface.
- **[A trigger](https://ghislainc.github.io/ha-target-utils/trigger/)** firing
  when entities join or leave a target.
- **[A condition](https://ghislainc.github.io/ha-target-utils/condition/)**
  counting the entities of a target in a state.
- **Same meaning as in actions:** targets are resolved by Home Assistant's own
  code, `exclude` included.

```yaml
- action: light.turn_off
  target:
    entity_id: >
      {{ resolve_target({'floor_id': 'ground_floor'}, domain='light')
         | select('is_state', 'on') | list }}
```

<!-- ha-marketplace:exclude-start -->

## Installation

Requires Home Assistant 2026.11.0 or later.

[![Open this repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=GhislainC&repository=ha-target-utils&category=integration)

1. Download **Target Utils** in HACS.
2. Add the
   [package](https://ghislainc.github.io/ha-target-utils/installation/#why-the-package)
   to `configuration.yaml`:

   ```yaml
   homeassistant:
     packages:
       target_utils:
         target_utils:
   ```

3. Restart, then add **Target Utils** in *Settings > Devices & services*.

[Full instructions](https://ghislainc.github.io/ha-target-utils/installation/),
also to install by hand.

## Why the package

Without it, automations which use a filter or the `is in_target` test are
disabled at each start:
[why the package](https://ghislainc.github.io/ha-target-utils/installation/#why-the-package).

<!-- ha-marketplace:exclude-end -->

## Contributing

Bug reports, ideas and pull requests are welcome: see
[CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[MIT](LICENSE).
