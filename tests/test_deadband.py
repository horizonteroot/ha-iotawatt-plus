"""When a power reading is stored, which is when automations see it."""

from homeassistant.core import HomeAssistant

from .conftest import FakeIoTaWatt, setup_entry

GRID = "sensor.iotawatt_plus_grid"


async def _read(hass: HomeAssistant, entry, fake: FakeIoTaWatt, grid: int) -> str:
    fake.grid = grid
    await entry.runtime_data.power.async_refresh()
    await hass.async_block_till_done()
    return hass.states.get(GRID).state


async def test_default_deadband_skips_small_changes(
    hass: HomeAssistant, fake_iotawatt: FakeIoTaWatt
) -> None:
    entry = await setup_entry(hass, fake_iotawatt)
    # The first reading after setup is always stored
    assert await _read(hass, entry, fake_iotawatt, 1291) == "1291.0"
    assert await _read(hass, entry, fake_iotawatt, 1300) == "1291.0"  # 9 W: not stored
    assert await _read(hass, entry, fake_iotawatt, 1301) == "1301.0"  # 10 W: stored


async def test_zero_deadband_stores_every_change(
    hass: HomeAssistant, fake_iotawatt: FakeIoTaWatt
) -> None:
    entry = await setup_entry(hass, fake_iotawatt, deadband=0)
    seen = []
    hass.bus.async_listen(
        "state_changed",
        lambda event: seen.append(event.data["new_state"].state)
        if event.data["entity_id"] == GRID
        else None,
    )
    for grid in (1292, 1293, 1291, 1290):
        assert await _read(hass, entry, fake_iotawatt, grid) == f"{grid}.0"
    assert seen == ["1292.0", "1293.0", "1291.0", "1290.0"]
