# Changelog

## 0.1.4

Restart Home Assistant after updating.

### Fixed
- Home Assistant 2026.12 no longer logs `'iotawatt_plus' sets DeviceInfo['connections']`, which would have stopped working in 2027.12. The device is registered exactly as before: same identifiers, and the same MAC connection when the IoTaWatt reports one.
- The integration loads on Home Assistant 2025.1 and 2025.2 again, the minimum version it declares. It needed 2025.3 since it imported `AddConfigEntryEntitiesCallback`.
- The help text of *Power polling interval* and the README no longer say that automations always see the latest reading. Automations see a reading when it is stored: when power changes by at least *Minimum change to store a value*, or once every *Store at least every*. Set the minimum change to 0 if they need every change.

### Added
- The manifest declares the category `energy.meters_monitoring` and the connectivity `network`, so the Home Assistant Marketplace can list the integration under energy meters and show that it reaches the device over the local network.
- Installation instructions for the Home Assistant Marketplace (Home Assistant 2026.11 or newer), with a button that opens the repository in it, and a button that starts the setup. The HACS instructions stay for older versions.

### Changed
- The tests also run on the latest stable Home Assistant and on the latest Home Assistant beta, every day, with the official `pytest-homeassistant` package. Older versions are still tested with `pytest-homeassistant-custom-component`.
- `strings.json` is removed: custom integrations only use `translations/`, which holds the same texts.

Entities, unique IDs, names, settings and polling intervals do not change.

## 0.1.3

### Changed
- The project moves to a new repository, github.com/horizonteroot/ha-iotawatt-plus, with its history starting here. The integration is the same: the domain (`iotawatt_plus`), the settings, the entities and their unique IDs, the device and the energy totals do not change, so an installation of 0.1.2 carries on as it was.
- New compatibility test: a config entry and the energy totals saved by 0.1.2 load unchanged, with no migration, the same entities and device, and no energy lost.

## 0.1.2

### Fixed
- Energy totals no longer go back to 0 when Home Assistant restarts or the integration reloads. They are restored, the energy logged while Home Assistant was down is added, and from then on new energy is added window by window.
- Energy of bidirectional channels (Grid, PV1, PV2, Solar by default, and always the grid channel) uses `state_class: total` instead of `total_increasing`, which Home Assistant warned about. Their totals keep the sign and are never reset. Consumption channels ignore negative energy.
- Energy no longer depends on the IoTaWatt clock being in sync with Home Assistant's: windows are timed with the IoTaWatt's own clock.
  If that clock is corrected backwards (for example when NTP is enabled), energy pauses until it catches up instead of being counted twice.
- Fewer timeouts: requests to the IoTaWatt are never sent in parallel, and a failed request is retried once.
- An isolated failed reading no longer makes the sensors unavailable: they keep their last value until it is older than *Store at least every*. Failures are logged as debug, then as a warning after 3 in a row, and recovery as info.
- A power sensor whose value did not change while the IoTaWatt was unreachable now becomes available again when it answers.

### Added
- Options *Bidirectional channels*, *Channels without energy sensor* and *Datalog request timeout* (10 s by default, for `/query`).

## 0.1.1

### Added
- Icon and logos for Home Assistant and HACS.
- `scripts/smoke_test.py` to check the API client against a real IoTaWatt.

### Removed
- The unused `free_heap` diagnostic field.

## 0.1.0

First public release.
