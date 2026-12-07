"""Logitech Z906 IR Proxy integration."""

from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.components.infrared import DOMAIN as INFRARED_DOMAIN
from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry
from homeassistant.const import CONF_ENTITY_ID, CONF_NAME, Platform
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.typing import ConfigType

from .const import (
    CONF_EMITTER_ENTITY_ID,
    CONF_INITIAL_MUTE_STATE,
    CONF_INITIAL_POWER_STATE,
    CONF_SOURCES,
    DOMAIN,
    UNIQUE_ID_PREFIX,
    Z906_COMMANDS,
    Z906_SOURCE_COMMANDS,
)
from .ir import async_send_nec as async_send_nec_command
from .ir import async_send_z906 as async_send_z906_command
from .ir import parse_int

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.MEDIA_PLAYER, Platform.BUTTON]


def _infrared_entity_id(value: str) -> str:
    """Validate an infrared entity ID."""
    entity_id = cv.entity_id(value)
    if entity_id.split(".", 1)[0] != INFRARED_DOMAIN:
        raise vol.Invalid("Entity must be an infrared entity")
    return entity_id


SEND_NEC_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_ENTITY_ID): _infrared_entity_id,
        vol.Required("address"): vol.All(parse_int, vol.Range(min=0, max=0xFFFF)),
        vol.Required("command"): vol.All(parse_int, vol.Range(min=0, max=0xFF)),
        vol.Optional("modulation", default=38000): vol.All(
            vol.Coerce(int), vol.Range(min=30000, max=60000)
        ),
        vol.Optional("repeat_count", default=0): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=5)
        ),
    }
)

SEND_Z906_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_ENTITY_ID): _infrared_entity_id,
        vol.Required("command"): vol.In(list(Z906_COMMANDS)),
        vol.Optional("repeat_count", default=0): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=5)
        ),
    }
)

DOMAIN_CONFIG_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_EMITTER_ENTITY_ID): _infrared_entity_id,
        vol.Optional(CONF_INITIAL_MUTE_STATE): vol.In(("on", "off")),
        vol.Optional(CONF_INITIAL_POWER_STATE): vol.In(("on", "off")),
        vol.Optional(CONF_NAME): cv.string,
        vol.Optional(CONF_SOURCES): vol.Schema(
            {vol.Optional(command): cv.string for command in Z906_SOURCE_COMMANDS}
        ),
    }
)

CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Any(None, DOMAIN_CONFIG_SCHEMA),
    },
    extra=vol.ALLOW_EXTRA,
)


def _resolve_emitter(hass: HomeAssistant, call: ServiceCall) -> str:
    """Return the emitter to use: the explicit one, or the only configured one."""
    if (entity_id := call.data.get(CONF_ENTITY_ID)) is not None:
        return entity_id

    emitters = {
        entry.data[CONF_EMITTER_ENTITY_ID]
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.data.get(CONF_EMITTER_ENTITY_ID)
    }
    if len(emitters) == 1:
        return next(iter(emitters))

    raise ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="emitter_required",
    )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up Z906 IR services and import YAML configuration."""
    _LOGGER.info("Setting up %s", DOMAIN)
    domain_config = config.get(DOMAIN) or {}

    async def async_send_nec(call: ServiceCall) -> None:
        """Send a generic NEC / extended NEC command."""
        await async_send_nec_command(
            hass,
            _resolve_emitter(hass, call),
            call.data["address"],
            call.data["command"],
            call.data["modulation"],
            repeat_count=call.data["repeat_count"],
            context=call.context,
        )

    async def async_send_z906(call: ServiceCall) -> None:
        """Send a Logitech Z906 command."""
        await async_send_z906_command(
            hass,
            _resolve_emitter(hass, call),
            call.data["command"],
            repeat_count=call.data["repeat_count"],
            context=call.context,
        )

    if not hass.services.has_service(DOMAIN, "send_nec"):
        hass.services.async_register(
            DOMAIN,
            "send_nec",
            async_send_nec,
            schema=SEND_NEC_SCHEMA,
        )
    if not hass.services.has_service(DOMAIN, "send_z906"):
        hass.services.async_register(
            DOMAIN,
            "send_z906",
            async_send_z906,
            schema=SEND_Z906_SCHEMA,
        )
    _LOGGER.info("Registered %s service actions", DOMAIN)

    if DOMAIN in config:
        _LOGGER.info("Found YAML configuration for %s; importing config entry", DOMAIN)
        hass.async_create_task(
            hass.config_entries.flow.async_init(
                DOMAIN,
                context={"source": SOURCE_IMPORT},
                data=domain_config,
            )
        )
    else:
        _LOGGER.info("No YAML configuration found for %s", DOMAIN)

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Logitech Z906 from a config entry."""
    _LOGGER.info("Setting up %s config entry %s", DOMAIN, entry.entry_id)
    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        _LOGGER.exception("Failed to forward %s platforms", DOMAIN)
        raise

    _LOGGER.info("Forwarded %s platforms: %s", DOMAIN, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Logitech Z906 config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate entries created before 1.2.0 to the entry-id based identifiers."""
    if entry.version > 1:
        return False

    if entry.minor_version < 2:
        _LOGGER.info("Migrating %s config entry %s to 1.2", DOMAIN, entry.entry_id)
        old_to_new = {
            "logitech_z906_receiver": f"{entry.entry_id}_media_player",
            "logitech_z906_level": f"{entry.entry_id}_level",
        }

        @callback
        def _migrate_unique_id(
            registry_entry: er.RegistryEntry,
        ) -> dict[str, str] | None:
            if (new_unique_id := old_to_new.get(registry_entry.unique_id)) is None:
                return None
            return {"new_unique_id": new_unique_id}

        await er.async_migrate_entries(hass, entry.entry_id, _migrate_unique_id)

        dev_reg = dr.async_get(hass)
        if device := dev_reg.async_get_device(
            identifiers={(DOMAIN, "logitech_z906")}
        ):
            dev_reg.async_update_device(
                device.id, new_identifiers={(DOMAIN, entry.entry_id)}
            )

        emitter = entry.data.get(CONF_EMITTER_ENTITY_ID)
        hass.config_entries.async_update_entry(
            entry,
            unique_id=f"{UNIQUE_ID_PREFIX}_{emitter}" if emitter else entry.unique_id,
            minor_version=2,
        )

    return True
