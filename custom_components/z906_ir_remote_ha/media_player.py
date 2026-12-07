"""Media player platform for the Logitech Z906 IR receiver."""

from __future__ import annotations

from typing import override

import voluptuous as vol
from homeassistant.components.infrared import InfraredEmitterConsumerEntity
from homeassistant.components.media_player import (
    ATTR_INPUT_SOURCE,
    ATTR_MEDIA_VOLUME_MUTED,
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_platform
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .config import build_config
from .const import (
    CONF_EMITTER_ENTITY_ID,
    CONF_INITIAL_MUTE_STATE,
    CONF_INITIAL_POWER_STATE,
    CONF_SOURCES,
    DEFAULT_INITIAL_MUTE_STATE,
    DEFAULT_INITIAL_POWER_STATE,
    DOMAIN,
    Z906_SOURCE_COMMANDS,
)
from .entity import Z906IrEntity
from .ir import build_z906_command

PARALLEL_UPDATES = 1

SERVICE_ASSUME_STATE = "assume_state"
ASSUME_STATE_SCHEMA = {
    vol.Optional("power"): cv.boolean,
    vol.Optional("muted"): cv.boolean,
    vol.Optional(ATTR_INPUT_SOURCE): cv.string,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Logitech Z906 media player from a config entry."""
    async_add_entities([Z906MediaPlayer(entry)])
    entity_platform.async_get_current_platform().async_register_entity_service(
        SERVICE_ASSUME_STATE, ASSUME_STATE_SCHEMA, "async_assume_state"
    )


class Z906MediaPlayer(
    Z906IrEntity, InfraredEmitterConsumerEntity, RestoreEntity, MediaPlayerEntity
):
    """IR-only Logitech Z906 receiver media player."""

    _attr_name = None
    _attr_assumed_state = True
    _attr_device_class = MediaPlayerDeviceClass.RECEIVER
    _attr_supported_features = (
        MediaPlayerEntityFeature.NEXT_TRACK
        | MediaPlayerEntityFeature.SELECT_SOURCE
        | MediaPlayerEntityFeature.TURN_OFF
        | MediaPlayerEntityFeature.TURN_ON
        | MediaPlayerEntityFeature.VOLUME_MUTE
        | MediaPlayerEntityFeature.VOLUME_STEP
    )

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the Logitech Z906 media player."""
        super().__init__(entry, unique_id_suffix="media_player")
        config = build_config(entry.data)
        self._infrared_emitter_entity_id = config[CONF_EMITTER_ENTITY_ID]
        self._attr_state = _state_from_config(
            config.get(CONF_INITIAL_POWER_STATE, DEFAULT_INITIAL_POWER_STATE)
        )
        self._attr_is_volume_muted = _mute_from_config(
            config.get(CONF_INITIAL_MUTE_STATE, DEFAULT_INITIAL_MUTE_STATE)
        )

        source_labels = Z906_SOURCE_COMMANDS | config.get(CONF_SOURCES, {})
        self._source_to_command = {
            label: command for command, label in source_labels.items()
        }
        self._attr_source_list = list(self._source_to_command)
        self._attr_source: str | None = None

    @override
    async def async_added_to_hass(self) -> None:
        """Restore the last optimistic power, mute, and source state."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is None:
            return

        if last_state.state == MediaPlayerState.ON:
            self._attr_state = MediaPlayerState.ON
        elif last_state.state == MediaPlayerState.OFF:
            self._attr_state = MediaPlayerState.OFF

        restored_mute = last_state.attributes.get(ATTR_MEDIA_VOLUME_MUTED)
        if isinstance(restored_mute, bool):
            self._attr_is_volume_muted = restored_mute

        restored_source = last_state.attributes.get(ATTR_INPUT_SOURCE)
        if restored_source in (self._attr_source_list or []):
            self._attr_source = restored_source

    @override
    async def async_turn_on(self) -> None:
        """Turn on the receiver using optimistic power-toggle state."""
        await self._send_command(build_z906_command("power_toggle"))
        self._attr_state = MediaPlayerState.ON
        self.async_write_ha_state()

    @override
    async def async_turn_off(self) -> None:
        """Turn off the receiver using optimistic power-toggle state."""
        await self._send_command(build_z906_command("power_toggle"))
        self._attr_state = MediaPlayerState.OFF
        self.async_write_ha_state()

    @override
    async def async_mute_volume(self, mute: bool) -> None:
        """Mute or unmute using optimistic mute-toggle state."""
        await self._send_command(build_z906_command("mute"))
        self._attr_is_volume_muted = mute
        self.async_write_ha_state()

    def _command_for_source(self, source: str) -> str:
        """Return the IR command name for a source label or reject it."""
        if (command := self._source_to_command.get(source)) is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_source",
                translation_placeholders={
                    "invalid_source": source,
                    "valid_sources": ", ".join(self._attr_source_list or []),
                },
            )
        return command

    async def async_assume_state(
        self,
        power: bool | None = None,
        muted: bool | None = None,
        source: str | None = None,
    ) -> None:
        """Set the assumed state without sending an infrared command.

        The Z906 has no feedback channel, so the stored state is the only state
        there is. This lets automations correct it when something outside this
        integration changed the receiver, e.g. its mains power was switched.
        """
        if source is not None:
            self._command_for_source(source)
        if power is not None:
            self._attr_state = MediaPlayerState.ON if power else MediaPlayerState.OFF
        if muted is not None:
            self._attr_is_volume_muted = muted
        if source is not None:
            self._attr_source = source
        self.async_write_ha_state()

    @override
    async def async_select_source(self, source: str) -> None:
        """Select an input source using the Z906 direct input IR commands."""
        command = self._command_for_source(source)
        await self._send_command(build_z906_command(command))
        self._attr_source = source
        self.async_write_ha_state()

    @override
    async def async_volume_up(self) -> None:
        """Send volume up command."""
        await self._send_command(build_z906_command("volume_up"))

    @override
    async def async_volume_down(self) -> None:
        """Send volume down command."""
        await self._send_command(build_z906_command("volume_down"))

    @override
    async def async_media_next_track(self) -> None:
        """Send the cyclic next effect command."""
        await self._send_command(build_z906_command("effect"))


def _state_from_config(value: str) -> MediaPlayerState:
    """Convert an initial power state config value to a media player state."""
    return MediaPlayerState.ON if value == "on" else MediaPlayerState.OFF


def _mute_from_config(value: str) -> bool:
    """Convert an initial mute state config value to a media player mute flag."""
    return value == "on"
