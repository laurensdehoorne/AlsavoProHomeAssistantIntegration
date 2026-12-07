"""Button entities for Alsavo Pro one-shot actions."""
from datetime import timedelta

from homeassistant.components.button import ButtonEntity
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import AlsavoProDataCoordinator, AlsavoProEntity
from .AlsavoPyCtrl import AlsavoPro
from .const import DOMAIN

# The pump normally clears the manual-defrost flag itself as soon as the cycle
# starts. As a safety net the flag is cleared here after "Defrost out time"
# (the maximum length of a defrost cycle) plus a margin for the 60 s poll, so
# it can never stay set and trigger another cycle later.
AUTO_CLEAR_MARGIN_MIN = 2


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator: AlsavoProDataCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([AlsavoProManualDefrostButton(coordinator)])


class AlsavoProManualDefrostButton(AlsavoProEntity, CoordinatorEntity, ButtonEntity):
    """Starts a forced defrost cycle (config_sys2 / register 5, bit 0)."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:snowflake-melt"

    def __init__(self, coordinator: AlsavoProDataCoordinator):
        super().__init__(coordinator)
        self._coordinator = coordinator
        self._data_handler: AlsavoPro = coordinator.data_handler
        self._auto_clear_cancel = None

    @property
    def name(self) -> str:
        return f"{DOMAIN}_{self._data_handler.name}_Manual defrost"

    @property
    def unique_id(self) -> str:
        return f"{self._data_handler.unique_id}_manual_defrost_button"

    async def async_press(self) -> None:
        await self._data_handler.set_manual_defrost(True)
        self._coordinator.schedule_followup_refresh()
        self._schedule_auto_clear()

    def _schedule_auto_clear(self) -> None:
        self._cancel_auto_clear()
        minutes = (self._data_handler.defrost_out_time or 12) + AUTO_CLEAR_MARGIN_MIN

        async def _auto_clear(_now):
            self._auto_clear_cancel = None
            if self._data_handler.is_manual_defrost:
                await self._data_handler.set_manual_defrost(False)
                self._coordinator.schedule_followup_refresh()

        self._auto_clear_cancel = async_call_later(
            self.hass, timedelta(minutes=minutes), _auto_clear
        )

    def _cancel_auto_clear(self) -> None:
        if self._auto_clear_cancel is not None:
            self._auto_clear_cancel()
            self._auto_clear_cancel = None

    async def async_will_remove_from_hass(self) -> None:
        self._cancel_auto_clear()
