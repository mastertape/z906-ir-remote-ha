"""Button platform for stateless Logitech Z906 IR commands."""

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.components.infrared import InfraredEmitterConsumerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .config import build_config
from .const import CONF_EMITTER_ENTITY_ID
from .entity import Z906IrEntity
from .ir import build_z906_command

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class Z906ButtonEntityDescription(ButtonEntityDescription):
    """Describes a Logitech Z906 IR button entity."""

    command_name: str


BUTTON_DESCRIPTIONS: tuple[Z906ButtonEntityDescription, ...] = (
    Z906ButtonEntityDescription(
        key="level", translation_key="level", command_name="level"
    ),
    Z906ButtonEntityDescription(
        key="effect", translation_key="effect", command_name="effect"
    ),
    Z906ButtonEntityDescription(
        key="input_next", translation_key="input_next", command_name="input_next"
    ),
    Z906ButtonEntityDescription(
        key="test", translation_key="test", command_name="test"
    ),
    Z906ButtonEntityDescription(
        key="power_toggle",
        translation_key="power_toggle",
        command_name="power_toggle",
    ),
    Z906ButtonEntityDescription(
        key="mute", translation_key="mute", command_name="mute"
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Logitech Z906 stateless command buttons from a config entry."""
    async_add_entities(
        [Z906Button(entry, description) for description in BUTTON_DESCRIPTIONS]
    )


class Z906Button(Z906IrEntity, InfraredEmitterConsumerEntity, ButtonEntity):
    """Stateless button for a Logitech Z906 IR command."""

    entity_description: Z906ButtonEntityDescription

    def __init__(
        self,
        entry: ConfigEntry,
        description: Z906ButtonEntityDescription,
    ) -> None:
        """Initialize the Logitech Z906 button."""
        super().__init__(entry, unique_id_suffix=description.key)
        config = build_config(entry.data)
        self._infrared_emitter_entity_id = config[CONF_EMITTER_ENTITY_ID]
        self.entity_description = description

    @override
    async def async_press(self) -> None:
        """Send the stateless IR command."""
        await self._send_command(
            build_z906_command(self.entity_description.command_name)
        )
