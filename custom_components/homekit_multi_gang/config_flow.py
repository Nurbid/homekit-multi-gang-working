"""Set up one independent multi-service HomeKit bridge per config entry."""

from __future__ import annotations

import socket
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import network
from homeassistant.const import CONF_NAME, CONF_PORT
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector

from .const import (
    CONF_ADDRESS, CONF_ENTITIES, CONF_MEMBERS, DEFAULT_PORT,
    DOMAIN, SUPPORTED_DOMAINS,
)
from .model import members_from_names, validate_address, validate_entities, validate_name


def _friendly_name(hass: HomeAssistant, entity_id: str) -> str:
    state = hass.states.get(entity_id)
    name = state.name.strip() if state and state.name else ""
    return name or entity_id.partition(".")[2]


def _members_for(hass: HomeAssistant, entities: list[str], existing: dict[str, str] | None = None):
    names = []
    for entity in entities:
        if existing and entity in existing:
            names.append(existing[entity])
        else:
            names.append(_friendly_name(hass, entity))
    return members_from_names(entities, names)


def _selected_entities(hass: HomeAssistant, entities: list[str]) -> list[str]:
    entities = validate_entities(entities)
    if any(hass.states.get(entity) is None for entity in entities):
        raise ValueError("invalid_entity")
    return entities


def _text_field(placeholder: str = "", *, numeric: bool = False) -> selector.TextSelector:
    """Text input whose placeholder is a hint, not a submitted value.

    Core 2026.12 accepts no placeholder key on the text selector, but the
    bundled frontend reads ``selector.text.placeholder``. A numeric field uses
    that hint too. An optional number selector would show its default both as
    the value and as the placeholder.
    """
    config: dict[str, Any] = {}
    if numeric:
        config["type"] = selector.TextSelectorType.NUMBER
    field = selector.TextSelector(config)
    if placeholder:
        field.config = {**field.config, "placeholder": placeholder}
    return field


def _submitted_setup(user_input: dict[str, Any]) -> dict[str, Any]:
    """Flatten the optional network section into the setup fields."""
    configuration = user_input.get("configuration") or {}
    if not isinstance(configuration, dict):
        configuration = {}
    return {
        CONF_NAME: user_input.get(CONF_NAME, ""),
        CONF_ENTITIES: user_input.get(CONF_ENTITIES) or [],
        CONF_PORT: configuration.get(CONF_PORT, user_input.get(CONF_PORT)),
        CONF_ADDRESS: configuration.get(CONF_ADDRESS, user_input.get(CONF_ADDRESS, "")),
    }


def _chosen_port(raw_port: Any, automatic: int) -> int:
    """Use the suggested port when the field is left blank."""
    if raw_port in (None, ""):
        return automatic
    try:
        chosen = int(raw_port)
    except (TypeError, ValueError):
        raise ValueError("cannot_bind") from None
    if not 1024 <= chosen <= 65535:
        raise ValueError("cannot_bind")
    return chosen


def _can_bind(address: str, port: int) -> bool:
    """Check the address is local and the requested port is free; setup rechecks."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind((address, port))
    except OSError:
        return False
    return True


class MultiGangConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Select the gangs. Apple Home starts with each entity's friendly name."""

    VERSION = 1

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
        submitted = _submitted_setup(user_input) if user_input else {}
        if user_input is not None:
            try:
                name = validate_name(str(submitted[CONF_NAME]))
                entities = _selected_entities(self.hass, submitted[CONF_ENTITIES])
                if any(entry.title.casefold() == name.casefold() for entry in entries):
                    raise ValueError("duplicate_name")
                chosen_port = _chosen_port(submitted[CONF_PORT], port)
                if chosen_port in used_ports:
                    raise ValueError("port_in_use")
                supplied = str(submitted.get(CONF_ADDRESS) or "").strip()
                try:
                    ip = validate_address(supplied or await network.async_get_source_ip(self.hass))
                except (ValueError, OSError) as err:
                    raise ValueError("invalid_address") from err
                if not await self.hass.async_add_executor_job(_can_bind, ip, chosen_port):
                    raise ValueError("cannot_bind")
                members = _members_for(self.hass, entities)
            except ValueError as err:
                errors["base"] = str(err)
            else:
                return self.async_create_entry(
                    title=name,
                    data={CONF_NAME: name, CONF_PORT: chosen_port, CONF_ADDRESS: supplied, CONF_MEMBERS: members},
                )

        try:
            detected = validate_address(await network.async_get_source_ip(self.hass))
        except (ValueError, OSError):
            detected = ""
        name_marker: dict[str, Any] = {}
        if submitted.get(CONF_NAME):
            name_marker["description"] = {"suggested_value": submitted[CONF_NAME]}
        port_marker: dict[str, Any] = {}
        if submitted.get(CONF_PORT) not in (None, ""):
            port_marker["description"] = {"suggested_value": submitted[CONF_PORT]}
        address_marker: dict[str, Any] = {}
        if submitted.get(CONF_ADDRESS):
            address_marker["description"] = {"suggested_value": submitted[CONF_ADDRESS]}
        schema = vol.Schema({
            vol.Required(CONF_NAME, **name_marker): _text_field("Aircon Zones, Power Strip"),
            vol.Required(CONF_ENTITIES, description={"suggested_value": submitted.get(CONF_ENTITIES, [])}):
                selector.EntitySelector(selector.EntitySelectorConfig(domain=list(SUPPORTED_DOMAINS), multiple=True)),
            vol.Required("configuration"): section(vol.Schema({
                vol.Optional(CONF_PORT, **port_marker): _text_field(str(port), numeric=True),
                vol.Optional(CONF_ADDRESS, **address_marker): _text_field(detected),
            })),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)


class MultiGangOptionsFlow(config_entries.OptionsFlow):
    """Edit the gang list on an existing bridge without discarding its pairing."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        current = [member["entity_id"] for member in self.config_entry.data[CONF_MEMBERS]]
        if user_input is not None:
            try:
                entities = _selected_entities(self.hass, user_input[CONF_ENTITIES])
                existing = {member["entity_id"]: member["name"] for member in self.config_entry.data[CONF_MEMBERS]}
                members = _members_for(self.hass, entities, existing)
            except ValueError as err:
                errors["base"] = str(err)
            else:
                if members != [dict(member) for member in self.config_entry.data[CONF_MEMBERS]]:
                    data = dict(self.config_entry.data)
                    data[CONF_MEMBERS] = members
                    self.hass.config_entries.async_update_entry(self.config_entry, data=data)
                return self.async_create_entry(title="", data={})
        schema = vol.Schema({
            vol.Required(CONF_ENTITIES, description={"suggested_value": current}):
                selector.EntitySelector(selector.EntitySelectorConfig(domain=list(SUPPORTED_DOMAINS), multiple=True)),
        })
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
