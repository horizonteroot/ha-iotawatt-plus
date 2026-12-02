"""An installation of 0.1.2 loads unchanged: no migration and no energy lost.

IoTaWatt Plus keeps no store of its own: what it learns over time is the
energy total of each channel, kept by Home Assistant's restore state with the
IoTaWatt time it was counted up to. ``tests/fixtures/compat_0_1_2`` holds a
config entry made by the config flow, the restore state of every sensor after
an hour of counting, and the entity and device registry entries, all written
by 0.1.2 with ``IOTAWATT_WRITE_COMPAT=1``. The current code must load them as
they are.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant, State
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import restore_state
from homeassistant.helpers.json import json_dumps
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    mock_restore_cache_with_extra_data,
)

from custom_components.iotawatt_plus import const
from custom_components.iotawatt_plus.const import DOMAIN

FIXTURE = Path(__file__).parent / "fixtures" / "compat_0_1_2"
SETTINGS = {
    "scan_interval": 5,
    "deadband": 10,
    "max_age": 60,
    "grid_series": "Grid",
    "energy_interval": 60,
    "device_interval": 5,
    "request_timeout": 4,
    "query_timeout": 10,
    "surplus_windows": "30, 60, 300",
    "channels": [],
    "bidirectional_channels": "Grid, PV1, PV2, Solar",
    "energy_exclude": ["Induction"],
}


def _read(name: str) -> Any:
    return json.loads((FIXTURE / name).read_text(encoding="utf-8"))


def _config(entry) -> dict[str, Any]:
    return {
        "entry_id": entry.entry_id,
        "domain": entry.domain,
        "title": entry.title,
        "unique_id": entry.unique_id,
        "version": entry.version,
        "minor_version": entry.minor_version,
        "data": dict(entry.data),
        "options": dict(entry.options),
    }


def _names(hass: HomeAssistant, entry_id: str) -> dict[str, Any]:
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry_id)
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry_id)
    return {
        "entities": sorted(
            [entity.entity_id, entity.unique_id, entity.platform, entity.disabled_by]
            for entity in entities
        ),
        "devices": sorted(
            [
                sorted(map(list, device.identifiers)),
                sorted(map(list, device.connections)),
                device.manufacturer,
                device.model,
            ]
            for device in devices
        ),
        "services": sorted(hass.services.async_services_for_domain(DOMAIN)),
    }


def _energy(hass: HomeAssistant, entry_id: str) -> dict[str, Any]:
    """Each energy sensor: its state and what it stores to restore."""
    result = {}
    for item in restore_state.async_get(hass).async_get_stored_states():
        entity = er.async_get(hass).async_get(item.state.entity_id)
        if entity is None or entity.config_entry_id != entry_id:
            continue
        if not entity.unique_id.split("_energy_")[1:]:
            continue
        result[item.state.entity_id] = {
            "state": item.state.state,
            "extra": json.loads(json_dumps(item.extra_data.as_dict())) if item.extra_data else None,
        }
    return result


@pytest.mark.skipif(not os.environ.get("IOTAWATT_WRITE_COMPAT"), reason="writes the fixture")
async def test_write_the_fixture(hass: HomeAssistant, fake_iotawatt) -> None:
    """Run once with the released version to write ``compat_0_1_2``."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: fake_iotawatt.host}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], SETTINGS)
    assert result["type"] is FlowResultType.CREATE_ENTRY, result
    entry = result["result"]
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    # An hour of energy, counted minute by minute.
    for _ in range(60):
        fake_iotawatt.now += 60
        await entry.runtime_data.energy.async_refresh()
        await hass.async_block_till_done()
    energy = _energy(hass, entry.entry_id)
    assert energy and all(item["extra"]["device_time"] for item in energy.values())
    restored = [
        json.loads(json_dumps(item.as_dict()))
        for item in restore_state.async_get(hass).async_get_stored_states()
        if (e := er.async_get(hass).async_get(item.state.entity_id)) is not None
        and e.config_entry_id == entry.entry_id
    ]
    FIXTURE.mkdir(parents=True, exist_ok=True)
    payloads = {
        "config_entry.json": _config(entry),
        "restore_state.json": {"device_now": fake_iotawatt.now, "states": restored},
        "energy.json": energy,
        "names.json": _names(hass, entry.entry_id),
    }
    for name, payload in payloads.items():
        (FIXTURE / name).write_text(
            json.dumps(payload, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
            encoding="utf-8",
        )


async def _load(hass: HomeAssistant, fake, down: int = 0) -> tuple[MockConfigEntry, dict[str, Any]]:
    """Start with the saved entry and restore state, ``down`` s after the save."""
    config = _read("config_entry.json")
    saved = _read("restore_state.json")
    fake.now = saved["device_now"] + down
    mock_restore_cache_with_extra_data(
        hass, [(State.from_dict(item["state"]), item["extra_data"] or {}) for item in saved["states"]]
    )
    # The fixture's host was the simulated IoTaWatt of that run; this one
    # listens on another port. Nothing else of the entry is touched.
    data = {**config["data"], CONF_HOST: fake.host}
    entry = MockConfigEntry(**{**config, "data": data})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    return entry, {**config, "data": data}


async def test_entry_and_energy_of_0_1_2_load_unchanged(hass: HomeAssistant, fake_iotawatt) -> None:
    config = _read("config_entry.json")
    entry, loaded = await _load(hass, fake_iotawatt)

    # 1. No migration and no reconfiguration...
    assert _config(entry) == loaded
    assert set(config["data"]) == set(loaded["data"])
    # ... and every key is still one the code reads.
    known = {
        value for name, value in vars(const).items() if name.startswith("CONF_") and isinstance(value, str)
    } | {CONF_HOST}
    assert set(config["data"]) - known == set()
    assert set(config["options"]) - known == set()

    # 2. The same entity IDs, unique IDs, device and services.
    assert _names(hass, entry.entry_id) == _read("names.json")

    # 3. The energy totals come back as they were, with the IoTaWatt time
    # they were counted up to.
    expected = _read("energy.json")
    for entity_id, item in expected.items():
        assert hass.states.get(entity_id).state == item["state"], entity_id
    assert _energy(hass, entry.entry_id) == expected


async def test_energy_logged_while_stopped_is_added(hass: HomeAssistant, fake_iotawatt) -> None:
    """Home Assistant was stopped ten minutes: each total adds exactly the
    energy the IoTaWatt logged since the time it was saved with."""
    entry, _ = await _load(hass, fake_iotawatt, down=600)
    await entry.runtime_data.energy.async_refresh()
    await hass.async_block_till_done()
    expected = _read("energy.json")
    energy = _energy(hass, entry.entry_id)
    assert set(energy) == set(expected)
    for entity_id, item in energy.items():
        before = expected[entity_id]["extra"]
        after = item["extra"]
        assert after["device_time"] >= before["device_time"] + 590, entity_id
        series = er.async_get(hass).async_get(entity_id).unique_id.split("_energy_")[1]
        gap = fake_iotawatt.wh(series, before["device_time"], after["device_time"])
        assert after["native_value"] == pytest.approx(before["native_value"] + gap), entity_id
