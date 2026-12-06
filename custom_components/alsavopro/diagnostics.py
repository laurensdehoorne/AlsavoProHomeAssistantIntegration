"""Diagnostics for Alsavo Pro: raw register dump (read-only)."""
from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_IP_ADDRESS, CONF_PASSWORD

from .const import DOMAIN, SERIAL_NO

TO_REDACT = {CONF_PASSWORD, CONF_IP_ADDRESS, SERIAL_NO}


async def async_get_config_entry_diagnostics(hass, entry):
    """Return the raw status and config registers of the pump."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "registers": coordinator.data_handler.dump_registers(),
    }
