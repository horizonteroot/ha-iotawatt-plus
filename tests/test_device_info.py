"""The device is registered without dict-style access to ``DeviceInfo``.

Home Assistant 2026.12 turned ``DeviceInfo`` into a dataclass and logs a
deprecation warning for every dict-style read or write, which stops working
in 2027.12. The device keeps its identifiers, and its MAC connection when the
IoTaWatt reports one.

Older Home Assistant versions, where ``DeviceInfo`` is a TypedDict, log no
warning at all, so ``_StrictDeviceInfo`` stands in for the class as it will be
in 2027.12 and makes any dict-style access fail on every version.
"""

from __future__ import annotations

import logging
from types import SimpleNamespace
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from custom_components.iotawatt_plus import sensor
from custom_components.iotawatt_plus.const import DOMAIN

from .conftest import FakeIoTaWatt, setup_entry

UNIQUE_ID = "AA:BB:CC:DD:EE:FF"


class _StrictDeviceInfo:
    """Keyword arguments only: no item access, as ``DeviceInfo`` will be in 2027.12."""

    def __init__(self, **fields: Any) -> None:
        self.fields = fields


def _strict_device_info(monkeypatch: pytest.MonkeyPatch, device: dict[str, Any] | None) -> dict[str, Any]:
    """Build the device info of an entry whose IoTaWatt reported ``device``."""
    monkeypatch.setattr(sensor, "DeviceInfo", _StrictDeviceInfo)
    entry = SimpleNamespace(
        unique_id=UNIQUE_ID,
        entry_id="entry-id",
        title="IoTaWatt Plus",
        runtime_data=SimpleNamespace(
            device=SimpleNamespace(data=device),
            client=SimpleNamespace(host="http://iotawatt.local"),
        ),
    )
    return sensor._device_info(entry).fields


def _device(hass: HomeAssistant, entry_id: str) -> dr.DeviceEntry:
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry_id)
    assert len(devices) == 1
    return devices[0]


def _assert_no_device_info_warning(caplog: pytest.LogCaptureFixture) -> None:
    for record in caplog.records:
        message = record.getMessage()
        assert "DeviceInfo" not in message, message
        assert "deprecated" not in message, message
        assert "stop working" not in message, message


async def test_device_with_mac(
    hass: HomeAssistant, fake_iotawatt: FakeIoTaWatt, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    entry = await setup_entry(hass, fake_iotawatt)

    device = _device(hass, entry.entry_id)
    assert device.identifiers == {(DOMAIN, UNIQUE_ID)}
    assert device.connections == {(dr.CONNECTION_NETWORK_MAC, "aa:bb:cc:dd:ee:ff")}
    assert device.manufacturer == "IoTaWatt, Inc."
    assert device.model == "IoTaWatt"
    assert device.name == "IoTaWatt Plus"
    assert device.sw_version == "02_08_03"
    _assert_no_device_info_warning(caplog)


async def test_device_without_mac(
    hass: HomeAssistant,
    fake_iotawatt: FakeIoTaWatt,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    fake_iotawatt.mac = None
    entry = await setup_entry(hass, fake_iotawatt)

    device = _device(hass, entry.entry_id)
    assert device.identifiers == {(DOMAIN, UNIQUE_ID)}
    assert device.connections == set()
    assert device.sw_version == "02_08_03"
    # Every sensor still hangs from that one device
    assert hass.states.get("sensor.iotawatt_plus_grid").state == "1291.0"
    _assert_no_device_info_warning(caplog)


def test_connections_go_through_the_constructor(monkeypatch: pytest.MonkeyPatch) -> None:
    fields = _strict_device_info(monkeypatch, {"mac": UNIQUE_ID, "version": "02_08_03"})
    assert fields == {
        "identifiers": {(DOMAIN, UNIQUE_ID)},
        "connections": {(dr.CONNECTION_NETWORK_MAC, "aa:bb:cc:dd:ee:ff")},
        "manufacturer": "IoTaWatt, Inc.",
        "model": "IoTaWatt",
        "name": "IoTaWatt Plus",
        "sw_version": "02_08_03",
        "configuration_url": "http://iotawatt.local",
    }


@pytest.mark.parametrize("device", [{"version": "02_08_03"}, {"mac": None}, {"mac": ""}, {}, None])
def test_no_connections_without_mac(
    monkeypatch: pytest.MonkeyPatch, device: dict[str, Any] | None
) -> None:
    fields = _strict_device_info(monkeypatch, device)
    assert "connections" not in fields
    assert fields["identifiers"] == {(DOMAIN, UNIQUE_ID)}
