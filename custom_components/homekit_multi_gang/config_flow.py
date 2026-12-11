"""Set up one independent multi-service HomeKit bridge per config entry."""

from __future__ import annotations

import socket
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import network
from homeassistant.const import CONF_NAME, CONF_PORT
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from .const import (
    CONF_ADDRESS, CONF_ENTITIES, CONF_LABELS, CONF_MEMBERS, DEFAULT_PORT,
    DOMAIN, SUPPORTED_DOMAINS,
)
from .model import members_from_labels, validate_address, validate_entities, validate_name


def _selected_entities(hass: HomeAssistant, entities: list[str]) -> list[str]:
    entities = validate_entities(entities)
    if any(hass.states.get(entity) is None for entity in entities):
        raise ValueError("invalid_entity")
    return entities


def _can_bind(address: str, port: int) -> bool:
    """Check the address is local and the requested port is free; setup rechecks."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind((address, port))
    except OSError:
        return False
    return True


class MultiGangConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Two steps: select entities, then confirm their Apple Home labels."""

    VERSION = 1
    _draft: dict[str, Any]

    @staticmethod
    @callback
    def async_get_options_flow(_config_entry: config_entries.ConfigEntry) -> config_entries.OptionsFlow:
        """Open the gang editor for an existing bridge."""
        return MultiGangOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        entries = self._async_current_entries()
        used_ports = {entry.data[CONF_PORT] for entry in entries}
        port = next((p for p in range(DEFAULT_PORT, 65536) if p not in used_ports), DEFAULT_PORT)
        if user_input is not None:
            try:
                name = validate_name(user_input[CONF_NAME])
                entities = _selected_entities(self.hass, user_input[CONF_ENTITIES])
                if any(entry.title.casefold() == name.casefold() for entry in entries):
                    raise ValueError("duplicate_name")
                chosen_port = int(user_input[CONF_PORT])
                if chosen_port in used_ports:
                    raise ValueError("port_in_use")
                supplied = user_input.get(CONF_ADDRESS, "").strip()
                try:
                    ip = validate_address(supplied or await network.async_get_source_ip(self.hass))
                except (ValueError, OSError) as err:
                    raise ValueError("invalid_address") from err
                if not await self.hass.async_add_executor_job(_can_bind, ip, chosen_port):
                    raise ValueError("cannot_bind")
            except ValueError as err:
                errors["base"] = str(err)
            else:
                self._draft = {CONF_NAME: name, CONF_ENTITIES: entities, CONF_PORT: chosen_port,
                               CONF_ADDRESS: supplied}
                return await self.async_step_labels()

        default = user_input or {}
        schema = vol.Schema({
            vol.Required(CONF_NAME, default=default.get(CONF_NAME, "Zones")): str,
            vol.Required(CONF_ENTITIES, description={"suggested_value": default.get(CONF_ENTITIES, [])}):
                selector.EntitySelector(selector.EntitySelectorConfig(domain=list(SUPPORTED_DOMAINS), multiple=True)),
            vol.Required(CONF_PORT, default=default.get(CONF_PORT, port)):
                vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535)),
            vol.Optional(CONF_ADDRESS, default=default.get(CONF_ADDRESS, "")): str,
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_labels(self, user_input: dict[str, Any] | None = None):
        entities = self._draft[CONF_ENTITIES]
        errors: dict[str, str] = {}
        defaults = [self.hass.states.get(entity).name if self.hass.states.get(entity)
                    else entity.partition(".")[2] for entity in entities]
        labels = "\n".join(defaults)
        if user_input is not None:
            labels = user_input[CONF_LABELS]
            try:
                members = members_from_labels(entities, labels)
                # Catch collisions with another config flow completed in the meantime.
                entries = self._async_current_entries()
                if any(entry.data[CONF_PORT] == self._draft[CONF_PORT] for entry in entries):
                    return self.async_abort(reason="port_in_use")
                if any(entry.title.casefold() == self._draft[CONF_NAME].casefold() for entry in entries):
                    return self.async_abort(reason="duplicate_name")
            except ValueError as err:
                errors["base"] = str(err)
            else:
                data = {key: value for key, value in self._draft.items() if key != CONF_ENTITIES}
                data[CONF_MEMBERS] = members
                return self.async_create_entry(title=data[CONF_NAME], data=data)
        return self.async_show_form(
            step_id="labels",
            data_schema=vol.Schema({vol.Required(CONF_LABELS, default=labels):
                selector.TextSelector(selector.TextSelectorConfig(multiline=True))}),
            description_placeholders={"entities": ", ".join(entities)},
            errors=errors,
        )


class MultiGangOptionsFlow(config_entries.OptionsFlow):
    """Edit the gang list on an existing bridge without discarding its pairing."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        current = [member["entity_id"] for member in self.config_entry.data[CONF_MEMBERS]]
        if user_input is not None:
            try:
                self._entities = _selected_entities(self.hass, user_input[CONF_ENTITIES])
            except ValueError as err:
                errors["base"] = str(err)
            else:
                return await self.async_step_labels()
        schema = vol.Schema({
            vol.Required(CONF_ENTITIES, description={"suggested_value": current}):
                selector.EntitySelector(selector.EntitySelectorConfig(domain=list(SUPPORTED_DOMAINS), multiple=True)),
        })
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)

    async def async_step_labels(self, user_input: dict[str, Any] | None = None):
        entities = self._entities
        errors: dict[str, str] = {}
        names = {member["entity_id"]: member["name"] for member in self.config_entry.data[CONF_MEMBERS]}
        defaults = []
        for entity in entities:
            if entity in names:
                defaults.append(names[entity])
            else:
                state = self.hass.states.get(entity)
                defaults.append(state.name if state and state.name else entity.partition(".")[2])
        labels = "\n".join(defaults)
        if user_input is not None:
            labels = user_input[CONF_LABELS]
            try:
                members = members_from_labels(entities, labels)
            except ValueError as err:
                errors["base"] = str(err)
            else:
                if members != [dict(member) for member in self.config_entry.data[CONF_MEMBERS]]:
                    data = dict(self.config_entry.data)
                    data[CONF_MEMBERS] = members
                    self.hass.config_entries.async_update_entry(self.config_entry, data=data)
                return self.async_create_entry(title="", data={})
        return self.async_show_form(
            step_id="labels",
            data_schema=vol.Schema({vol.Required(CONF_LABELS, default=labels):
                selector.TextSelector(selector.TextSelectorConfig(multiline=True))}),
            description_placeholders={"entities": ", ".join(entities)},
            errors=errors,
        )
