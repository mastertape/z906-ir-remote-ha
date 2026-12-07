# Changelog

All notable changes to this project will be documented in this file.

This project follows a simple Keep a Changelog-style format.

## [1.3.0] - 2026-12-07

### Added

- `z906_ir_remote_ha.assume_state` action: sets the assumed power, mute and
  source of the media player without sending an infrared command, for cases
  where the receiver changed outside the integration (e.g. its mains power was
  switched). Works with `target` or `entity_id` data.

## [1.2.1] - 2026-12-07

### Fixed

- Fixed a duplicate config entry after updating from 1.1.x with YAML
  configuration. The YAML import ran before the migration had updated the
  existing entry, so a second entry with the same unique ID was created and
  Home Assistant raised a repair about duplicate unique IDs. Existing
  duplicates must be removed once by hand: delete the newer entry (the one
  titled "Logitech Z906 via IR Proxy Transmitter") and keep the older one.

## [1.2.0] - 2026-12-07

### Fixed

- Fixed the UI setup form failing to load in current Home Assistant versions.
  The config flow used a custom validator that Home Assistant cannot serialize;
  it now uses selectors (thanks to @bkbilly, #4).

### Added

- Emitter availability tracking through Home Assistant's
  `InfraredEmitterConsumerEntity`; entities become unavailable with the emitter.
- Reconfigure flow, support for several receivers (one per emitter), and
  additional buttons: effect, next input, test, power toggle and mute toggle.
- English translations and a test suite run against current Home Assistant.

### Changed

- `infrared` is now a hard dependency in the manifest.
- Entity and device identifiers are based on the config entry. Existing
  installations are migrated automatically, keeping entity IDs and history.
- The `entity_id` of the `send_z906` and `send_nec` actions is optional when
  exactly one receiver is configured.
- YAML without `emitter_entity_id` still imports using the former default
  emitter, so existing YAML keeps working.

## [1.1.1] - 2026-06-24

### Changed

- Updated README installation and publication wording after the repository was
  accepted into the HACS default repository list.
- Kept custom-repository installation documented only as a fallback while HACS
  default repository data propagates.

### Unchanged

- No runtime behavior changed.
- Media player behavior, command mappings, source labels, services, and entity
  features remain unchanged.

## [1.1.0] - 2026-06-08

### Important for Home Assistant 2026.6.x

- Home Assistant 2026.6.x may not load older YAML-only releases of this
  integration reliably. If the integration is not imported, the
  `z906_ir_remote_ha` service domain is missing and automations that call
  `z906_ir_remote_ha.send_z906` may be reported as unknown actions.
- Existing users should update this integration to `1.1.0` or newer and restart
  Home Assistant. Existing `z906_ir_remote_ha:` YAML is imported into a config
  entry automatically.

### Fixed

- Fixed Home Assistant installations where the YAML-only setup path no longer
  reached `async_setup`, leaving `send_z906` and `send_nec` unavailable.

### Added

- Added a Home Assistant config flow for UI setup.
- Added YAML import into a config entry so existing `z906_ir_remote_ha:` YAML
  users do not need to reconfigure manually.
- Added config-entry setup and unload support for the media player and button
  platforms.
- Added startup logging for service registration, YAML import, config-entry
  setup, and platform forwarding.

### Changed

- Updated platform setup to use config entries as the primary runtime path.
- Changed `infrared` from a hard manifest dependency to an
  `after_dependencies` entry so the integration can still load while keeping
  the infrared helper integration available when configured.
- Enabled `config_flow` and `single_config_entry` in the manifest.
- Updated the integration manifest version to `1.1.0`.

### Unchanged

- The NEC command import fix from `1.0.1` is preserved.
- No IR command mappings changed.
- Media player behavior, source labels, services, entity unique IDs, and entity
  feature flags remain unchanged.

## [1.0.1] - 2026-06-05

### Fixed

- Fixed a Home Assistant startup failure with newer `infrared-protocols`
  versions where `NECCommand` is no longer exported from the top-level
  `infrared_protocols` package.
- Import `NECCommand` from `infrared_protocols.commands.nec`, matching the
  current library structure.

### Changed

- Relaxed the `infrared-protocols` runtime requirement from `==3.2.0` to
  `>=3.2.0`; the nested NEC command import path already exists in `3.2.0`.
- Updated the integration manifest version to `1.0.1`.

### Unchanged

- No runtime command behavior changed.
- Media player behavior, command mappings, source labels, services, and entity
  features remain unchanged.

## [1.0.0] - 2026-05-12

### Changed

- Clarified the opening README description to state immediately that the
  integration adds the Logitech Z906 as a Home Assistant `media_player`
  receiver entity.
- Marked the project as the first stable HACS submission release.
- Updated the integration manifest version to `1.0.0`.

### Unchanged

- No runtime behavior changed.
- Media player behavior, command mappings, source labels, services, and entity
  features remain unchanged.

## [0.5.5] - 2026-05-12

### Changed

- Documented the current HACS repository overview icon limitation for custom
  integrations that ship local brand images.
- Clarified that `home-assistant/brands` no longer accepts new custom
  integration brand PRs and that this repository already ships local neutral
  brand assets.
- Updated the integration manifest version to `0.5.5`.

### Unchanged

- No runtime behavior changed.
- Media player behavior, command mappings, source labels, services, and entity
  features remain unchanged.

## [0.5.4] - 2026-05-12

### Changed

- Restored the README logo using plain Markdown image syntax and a direct
  `raw.githubusercontent.com` URL so HACS renders the release README without
  resolving a relative image path through the Home Assistant frontend.
- Updated the integration manifest version to `0.5.4`.

### Unchanged

- No runtime behavior changed.
- Media player behavior, command mappings, source labels, services, and entity
  features remain unchanged.

## [0.5.3] - 2026-05-12

### Changed

- Updated README wording from beta-oriented language to HACS-ready custom
  repository language.
- Clarified that the repository is structured as a candidate for later HACS
  default-repository submission.
- Documented that HACS validation must pass without ignored checks before a
  default-repository PR.
- Renamed `Optional beta configuration` to `Optional configuration`.
- Removed the temporary HACS Action ignores for repository description and
  topics so the workflow reflects default-repository readiness once GitHub
  repository settings are completed.
- Updated the integration manifest version to `0.5.3`.

### Unchanged

- No runtime behavior changed.
- Media player behavior, command mappings, source labels, services, and entity
  features remain unchanged.

## [0.5.2] - 2026-05-12

### Changed

- Updated HACS display metadata to `Logitech Z906 IR Remote`.
- Added `@mastertape` as the public manifest code owner.
- Added the explicit runtime requirement `infrared-protocols==3.2.0`.
- Expanded `.gitignore` for common Python and Home Assistant development
  artifacts.
- Documented HACS custom-repository status and remaining HACS default-repository
  maintainer steps.
- Sorted `manifest.json` keys for Hassfest validation.
- Configured HACS validation to ignore repository settings that must be handled
  outside the repository: description and topics.

### Added

- Added a HACS validation GitHub Actions workflow.
- Added a Hassfest GitHub Actions workflow.
- Added neutral local brand images for Home Assistant/HACS custom integration
  display.

### Unchanged

- No runtime behavior changed.
- Media player behavior, command mappings, source labels, and services remain
  unchanged.

## [0.5.1] - 2026-05-11

### Added

- Added the Apache License, Version 2.0 as the explicit project license.
- Added README license documentation.
- Added README source attribution and acknowledgements for Home Assistant,
  ESPHome, Logitech Z906 IR-code community research, and device-behavior
  reverse-engineering references.

### Unchanged

- No runtime behavior changed.
- Media player behavior, command mappings, source labels, services, and entity
  features remain unchanged.

## [0.5.0] - 2026-05-11

### Added

- Added `MediaPlayerEntityFeature.NEXT_TRACK` to the receiver media player.
- Added `async_media_next_track()` to always send the stateless cyclic Logitech Z906 `effect` IR command.
- Added a stateless `button` entity for the Logitech Z906 `level` IR command.

### Unchanged

- No assumed effect state, `sound_mode`, or fake selectable sound-mode list was added.
- The low-level services and existing command mappings remain unchanged.

## [0.4.3] - 2026-05-11

### Changed

- Clarified that the XIAO IR Mate should be flashed from the ESPHome Ready-Made Projects page with the ESPHome IR/RF proxy firmware.
- Added the concrete Ready-Made Projects flow: choose `Infrared & radio frequency proxy`, pick `XIAO IR Mate`, and press `Connect`.
- Documented that the factory demo firmware is not enough because this integration requires a real Home Assistant `infrared.*` emitter entity.
- Added a note that source labels can be customized to match the user's connected devices, with assistant-compatibility caveats.

## [0.4.2] - 2026-05-11

### Changed

- Renamed the visible project/HACS/integration display name to `Logitech Z906 IR Proxy`.
- Kept the Home Assistant domain `z906_ir_remote_ha` unchanged for backward compatibility with existing YAML, services, and entity history.

## [0.4.1] - 2026-05-11

### Changed

- Improved README hardware/setup documentation with official ESPHome IR/RF proxy references.
- Clarified that the integration is transport-agnostic and targets any compatible Home Assistant `infrared.*` emitter entity.
- Documented the Seeed Studio XIAO IR Mate with official ESPHome IR/RF proxy firmware as the tested reference emitter, not as a hard dependency.
- Distinguished the official ESPHome IR/RF proxy firmware from the older Seeed factory slot-based firmware.

## [0.4.0] - 2026-05-11

### Changed

- Changed media player power and mute to explicit commanded-state semantics.
- `turn_on`, `turn_off`, `mute`, and `unmute` now always transmit their toggle IR command when explicitly requested.
- The stored assumed state is updated to the commanded target state after transmission.
- This prevents voice commands from being silently ignored after state drift or routine mains-power cuts.

## [0.3.1] - 2026-05-11

### Changed

- Corrected documentation for Logitech Z906 behavior after mains power loss.
- Removed the incorrect statement that the stock Z906 restores the previous on/off state after mains power is restored.
- Documented that a stock Z906 returns physically off / in standby after mains power is restored, based on user testing and independent reverse-engineering notes.
- Documented possible optimistic Home Assistant power-state drift after mains restoration.
- Documented manual recovery with the existing low-level `z906_ir_remote_ha.send_z906` service and `power_toggle` command.
- Added this changelog and linked it from the README.

### Unchanged

- No runtime media player behavior changed.
- Optimistic power and mute remain intentional media player features.
- Existing low-level services remain unchanged.

## [0.3.0] - 2026-05-11

### Added

- Added optimistic media player power support with `turn_on` and `turn_off`.
- Added optimistic media player mute support with `volume_mute`.
- Added restored assumed power, mute, and selected-source state.
- Added `initial_power_state` YAML option for first boot before state restore exists.
- Added `initial_mute_state` YAML option for first boot before state restore exists.

## [0.2.0] - 2026-05-11

### Added

- Added a real `media_player` receiver entity for the Logitech Z906.
- Added source selection through the known direct input IR commands.
- Added relative volume up/down support through the media player entity.
- Added assistant-compatible default source names:
  - `INPUT 1`
  - `INPUT 2`
  - `OPTICAL 1`
  - `OPTICAL 2`
  - `COAX 1`
  - `AUX 1`
- Added optional YAML customization for media player name, emitter entity, and source labels.

## [0.1.0] - 2026-05-10

### Added

- Initial Home Assistant custom integration proof of concept.
- Added generic NEC / extended NEC service: `z906_ir_remote_ha.send_nec`.
- Added Logitech Z906 command service: `z906_ir_remote_ha.send_z906`.
- Used `infrared-protocols` to create NEC command objects.
- Sent commands through Home Assistant's official `infrared.async_send_command(...)` helper.
- Kept IR hardware replaceable through a selected `infrared.*` emitter entity.
- Preserved the Home Assistant 2026.4+ infrared architecture without ESPHome-specific command buttons or direct ESPHome service calls.
