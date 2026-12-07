"""Tests for config flow, entities, services and migration."""

from __future__ import annotations

import probatio
import pytest
from homeassistant.config_entries import SOURCE_IMPORT, SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.z906_ir_remote_ha.const import (
    DOMAIN,
    LEGACY_DEFAULT_EMITTER,
)

from .conftest import FakeEmitter


async def _setup_entry(hass, emitter: FakeEmitter, **kwargs) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"name": "Logitech Z906", "emitter_entity_id": emitter.entity_id},
        **kwargs,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_user_flow_creates_entry(hass, emitter: FakeEmitter) -> None:
    """The setup form can be serialized and creates all entities."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    # Regression: a custom validator in the schema crashed the UI form.
    probatio.to_field_list(
        result["data_schema"], custom_serializer=cv.custom_serializer
    )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"emitter_entity_id": emitter.entity_id}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert len(hass.states.async_all("media_player")) == 1
    assert len(hass.states.async_all("button")) == 6


async def test_user_flow_aborts_without_emitters(hass) -> None:
    """Setup aborts when no infrared emitter exists."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_emitters"


async def test_import_without_emitter_uses_legacy_default(hass) -> None:
    """Old YAML without emitter_entity_id keeps working."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_IMPORT}, data={}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["emitter_entity_id"] == LEGACY_DEFAULT_EMITTER


async def test_entities_send_commands(hass, emitter: FakeEmitter) -> None:
    """Media player and buttons send the expected Z906 NEC commands."""
    await _setup_entry(hass, emitter)
    player = hass.states.async_all("media_player")[0].entity_id

    await hass.services.async_call(
        "media_player", "turn_off", {"entity_id": player}, blocking=True
    )
    await hass.services.async_call(
        "media_player",
        "select_source",
        {"entity_id": player, "source": "OPTICAL 1"},
        blocking=True,
    )
    level = next(
        s.entity_id for s in hass.states.async_all("button") if s.entity_id.endswith("level")
    )
    await hass.services.async_call(
        "button", "press", {"entity_id": level}, blocking=True
    )

    assert [c.command for c in emitter.sent] == [0x80, 0x0C, 0x0A]
    assert hass.states.get(player).state == "off"


async def test_service_uses_only_configured_emitter(hass, emitter: FakeEmitter) -> None:
    """entity_id is optional while exactly one emitter is configured."""
    await _setup_entry(hass, emitter)
    await hass.services.async_call(
        DOMAIN, "send_z906", {"command": "volume_up"}, blocking=True
    )
    assert [c.command for c in emitter.sent] == [0xAA]


async def test_service_requires_emitter_when_ambiguous(
    hass, emitter: FakeEmitter, second_emitter: FakeEmitter
) -> None:
    """With several emitters configured, entity_id must be given."""
    await _setup_entry(hass, emitter)
    entry2 = MockConfigEntry(
        domain=DOMAIN,
        data={"name": "Second", "emitter_entity_id": second_emitter.entity_id},
        unique_id=f"logitech_z906_{second_emitter.entity_id}",
    )
    entry2.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry2.entry_id)
    await hass.async_block_till_done()

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "send_z906", {"command": "level"}, blocking=True
        )
    await hass.services.async_call(
        DOMAIN,
        "send_z906",
        {"command": "level", "entity_id": second_emitter.entity_id},
        blocking=True,
    )
    assert [c.command for c in second_emitter.sent] == [0x0A]


async def test_migration_keeps_entities_and_device(hass, emitter: FakeEmitter) -> None:
    """Pre-1.2 entries keep entity IDs, history and device after migration."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"name": "Logitech Z906", "emitter_entity_id": emitter.entity_id},
        unique_id="logitech_z906",
        version=1,
        minor_version=1,
    )
    entry.add_to_hass(hass)

    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)
    device = dev_reg.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, "logitech_z906")}
    )
    player = ent_reg.async_get_or_create(
        "media_player", DOMAIN, "logitech_z906_receiver",
        config_entry=entry, device_id=device.id, suggested_object_id="logitech_z906",
    )
    button = ent_reg.async_get_or_create(
        "button", DOMAIN, "logitech_z906_level",
        config_entry=entry, device_id=device.id, suggested_object_id="logitech_z906_level",
    )

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.minor_version == 2
    assert entry.unique_id == f"logitech_z906_{emitter.entity_id}"
    assert ent_reg.async_get(player.entity_id).unique_id == f"{entry.entry_id}_media_player"
    assert ent_reg.async_get(button.entity_id).unique_id == f"{entry.entry_id}_level"
    assert dev_reg.async_get(device.id).identifiers == {(DOMAIN, entry.entry_id)}
    # No duplicate entities were created next to the migrated ones.
    assert len(hass.states.async_all("media_player")) == 1
    assert hass.states.get(player.entity_id) is not None
    assert len(hass.states.async_all("button")) == 6


async def test_yaml_import_does_not_duplicate_unmigrated_entry(
    hass, emitter: FakeEmitter
) -> None:
    """YAML import during startup must not duplicate a pre-1.2 entry."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"name": "Logitech Z906", "emitter_entity_id": emitter.entity_id},
        unique_id="logitech_z906",
        version=1,
        minor_version=1,
    )
    entry.add_to_hass(hass)

    assert await async_setup_component(
        hass, DOMAIN, {DOMAIN: {"emitter_entity_id": emitter.entity_id}}
    )
    await hass.async_block_till_done()

    entries = hass.config_entries.async_entries(DOMAIN)
    assert [e.entry_id for e in entries] == [entry.entry_id]
    assert entry.unique_id == f"logitech_z906_{emitter.entity_id}"


async def _setup_player(hass, emitter: FakeEmitter) -> str:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"name": "Logitech Z906", "emitter_entity_id": emitter.entity_id},
        unique_id=f"logitech_z906_{emitter.entity_id}",
        version=1,
        minor_version=2,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return hass.states.async_all("media_player")[0].entity_id


async def test_assume_state_sets_state_without_sending(
    hass, emitter: FakeEmitter
) -> None:
    """assume_state updates power, mute and source but sends no IR command."""
    player = await _setup_player(hass, emitter)

    await hass.services.async_call(
        DOMAIN,
        "assume_state",
        {"entity_id": player, "power": "on", "muted": True, "source": "OPTICAL 1"},
        blocking=True,
    )

    state = hass.states.get(player)
    assert state.state == "on"
    assert state.attributes["is_volume_muted"] is True
    assert state.attributes["source"] == "OPTICAL 1"
    assert emitter.sent == []

    await hass.services.async_call(
        DOMAIN, "assume_state", {"entity_id": player, "power": False}, blocking=True
    )
    assert hass.states.get(player).state == "off"
    assert emitter.sent == []


async def test_assume_state_rejects_unknown_source(
    hass, emitter: FakeEmitter
) -> None:
    """An unknown source is refused and leaves the state untouched."""
    player = await _setup_player(hass, emitter)
    before = hass.states.get(player)

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "assume_state",
            {"entity_id": player, "power": "on", "source": "NOPE"},
            blocking=True,
        )
    assert hass.states.get(player).state == before.state
