"""Config flow for Logitech Z906 IR Remote."""

from __future__ import annotations

from typing import Any, override

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.infrared import (
    DOMAIN as INFRARED_DOMAIN,
    async_get_emitters,
)
from homeassistant.const import CONF_NAME
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .const import (
    CONF_EMITTER_ENTITY_ID,
    CONF_INITIAL_MUTE_STATE,
    CONF_INITIAL_POWER_STATE,
    CONF_SOURCES,
    DEFAULT_INITIAL_MUTE_STATE,
    DEFAULT_INITIAL_POWER_STATE,
    DEFAULT_NAME,
    LEGACY_DEFAULT_EMITTER,
    UNIQUE_ID_PREFIX,
    DOMAIN,
    Z906_SOURCE_COMMANDS,
)

SOURCE_FIELD_PREFIX = "source_"


def _source_field(command: str) -> str:
    """Return the config-flow field name for a source command."""
    return f"{SOURCE_FIELD_PREFIX}{command}"


def _schema(
    emitter_entity_ids: list[str], defaults: dict[str, Any] | None = None
) -> vol.Schema:
    """Return the config-flow data schema."""
    defaults = defaults or {}
    sources = defaults.get(CONF_SOURCES, {})
    default_emitter = defaults.get(CONF_EMITTER_ENTITY_ID)
    if default_emitter not in emitter_entity_ids:
        default_emitter = emitter_entity_ids[0]

    schema: dict[Any, Any] = {
        vol.Optional(
            CONF_NAME, default=defaults.get(CONF_NAME, DEFAULT_NAME)
        ): TextSelector(),
        vol.Required(
            CONF_EMITTER_ENTITY_ID,
            default=default_emitter,
        ): EntitySelector(
            EntitySelectorConfig(
                domain=INFRARED_DOMAIN,
                include_entities=emitter_entity_ids,
            )
        ),
        vol.Optional(
            CONF_INITIAL_POWER_STATE,
            default=defaults.get(
                CONF_INITIAL_POWER_STATE, DEFAULT_INITIAL_POWER_STATE
            ),
        ): SelectSelector(
            SelectSelectorConfig(
                options=["on", "off"],
                mode=SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Optional(
            CONF_INITIAL_MUTE_STATE,
            default=defaults.get(CONF_INITIAL_MUTE_STATE, DEFAULT_INITIAL_MUTE_STATE),
        ): SelectSelector(
            SelectSelectorConfig(
                options=["on", "off"],
                mode=SelectSelectorMode.DROPDOWN,
            )
        ),
    }

    for command, label in Z906_SOURCE_COMMANDS.items():
        schema[
            vol.Optional(_source_field(command), default=sources.get(command, label))
        ] = TextSelector()

    return vol.Schema(schema)


def _normalize_input(user_input: dict[str, Any]) -> dict[str, Any]:
    """Normalize UI or YAML-import input into config entry data."""
    sources = dict(user_input.get(CONF_SOURCES, {}))
    for command in Z906_SOURCE_COMMANDS:
        field = _source_field(command)
        if field in user_input:
            sources[command] = user_input[field]

    return {
        CONF_NAME: user_input.get(CONF_NAME, DEFAULT_NAME),
        CONF_EMITTER_ENTITY_ID: user_input[CONF_EMITTER_ENTITY_ID],
        CONF_INITIAL_POWER_STATE: user_input.get(
            CONF_INITIAL_POWER_STATE, DEFAULT_INITIAL_POWER_STATE
        ),
        CONF_INITIAL_MUTE_STATE: user_input.get(
            CONF_INITIAL_MUTE_STATE, DEFAULT_INITIAL_MUTE_STATE
        ),
        CONF_SOURCES: sources,
    }


class Z906ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a Logitech Z906 IR Remote config flow."""

    VERSION = 1
    MINOR_VERSION = 2

    def _build_title(self, data: dict[str, Any]) -> str:
        """Build a descriptive config entry title."""
        ent_reg = er.async_get(self.hass)
        emitter_id = data[CONF_EMITTER_ENTITY_ID]
        entry = ent_reg.async_get(emitter_id)
        emitter_name = (
            entry.name or entry.original_name or emitter_id if entry else emitter_id
        )
        return f"{data[CONF_NAME]} via {emitter_name}"

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle manual setup from the UI."""
        emitter_entity_ids = async_get_emitters(self.hass)
        if not emitter_entity_ids:
            return self.async_abort(reason="no_emitters")

        if user_input is not None:
            return await self._async_create_or_update_entry(_normalize_input(user_input))

        return self.async_show_form(
            step_id="user",
            data_schema=_schema(emitter_entity_ids),
        )

    @override
    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle reconfiguration of an existing config entry."""
        emitter_entity_ids = async_get_emitters(self.hass)
        if not emitter_entity_ids:
            return self.async_abort(reason="no_emitters")

        reconfigure_entry = self._get_reconfigure_entry()
        if user_input is not None:
            data = _normalize_input(user_input)
            return self.async_update_reload_and_abort(
                reconfigure_entry,
                data=data,
                title=self._build_title(data),
            )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_schema(emitter_entity_ids, defaults=dict(reconfigure_entry.data)),
        )

    async def async_step_import(
        self, user_input: dict[str, Any]
    ) -> config_entries.ConfigFlowResult:
        """Import YAML configuration."""
        user_input = {CONF_EMITTER_ENTITY_ID: LEGACY_DEFAULT_EMITTER, **user_input}
        data = _normalize_input(user_input)
        # The YAML import runs during async_setup, before async_migrate_entry has
        # given a pre-1.2 entry its new unique_id. Without this guard the import
        # would not see that entry and create a duplicate with the same unique_id.
        for entry in self._async_current_entries(include_ignore=False):
            if (
                entry.minor_version < 2
                and entry.data.get(CONF_EMITTER_ENTITY_ID, LEGACY_DEFAULT_EMITTER)
                == data[CONF_EMITTER_ENTITY_ID]
            ):
                return self.async_abort(reason="already_configured")
        return await self._async_create_or_update_entry(data)

    async def _async_create_or_update_entry(
        self, data: dict[str, Any]
    ) -> config_entries.ConfigFlowResult:
        """Create a config entry or update it from YAML import."""
        await self.async_set_unique_id(
            f"{UNIQUE_ID_PREFIX}_{data[CONF_EMITTER_ENTITY_ID]}"
        )
        self._abort_if_unique_id_configured(updates=data)

        return self.async_create_entry(title=self._build_title(data), data=data)
