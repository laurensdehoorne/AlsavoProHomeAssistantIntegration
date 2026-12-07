"""Switch entities for Alsavo Pro boolean flags in config register 4."""
from dataclasses import dataclass
from typing import Awaitable, Callable

from datetime import timedelta

from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import AlsavoProDataCoordinator, AlsavoProEntity
from .AlsavoPyCtrl import AlsavoPro
from .const import DOMAIN


@dataclass(frozen=True, kw_only=True)
class AlsavoSwitchSpec:
    key: str
    name: str
    icon: str
    getter: Callable[[AlsavoPro], bool]
    setter: Callable[[AlsavoPro, bool], Awaitable[None]]


SWITCH_SPECS: tuple[AlsavoSwitchSpec, ...] = (
    AlsavoSwitchSpec(
        key="timer_on_enabled",
        name="Timer on enabled",
        icon="mdi:timer-play-outline",
        getter=lambda dh: dh.is_timer_on_enabled,
        setter=lambda dh, v: dh.set_timer_on_enabled(v),
    ),
    AlsavoSwitchSpec(
        key="timer_off_enabled",
        name="Timer off enabled",
        icon="mdi:timer-stop-outline",
        getter=lambda dh: dh.is_timer_off_enabled,
        setter=lambda dh, v: dh.set_timer_off_enabled(v),
    ),
    AlsavoSwitchSpec(
        key="pump_run_mode",
        name="Pump continuous run",
        icon="mdi:pump",
        getter=lambda dh: dh.is_pump_run_mode_enabled,
        setter=lambda dh, v: dh.set_pump_run_mode_enabled(v),
    ),
    AlsavoSwitchSpec(
        key="manual_defrost",
        name="Manual defrost",
        icon="mdi:snowflake-melt",
        getter=lambda dh: dh.is_manual_defrost,
        setter=lambda dh, v: dh.set_manual_defrost(v),
    ),
)


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator: AlsavoProDataCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(AlsavoProSwitch(coordinator, spec) for spec in SWITCH_SPECS)


class AlsavoProSwitch(AlsavoProEntity, CoordinatorEntity, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: AlsavoProDataCoordinator, spec: AlsavoSwitchSpec):
        super().__init__(coordinator)
        self._coordinator = coordinator
        self._data_handler: AlsavoPro = coordinator.data_handler
        self._spec = spec
        self._attr_icon = spec.icon

    @property
    def name(self) -> str:
        return f"{DOMAIN}_{self._data_handler.name}_{self._spec.name}"

    @property
    def unique_id(self) -> str:
        return f"{self._data_handler.unique_id}_{self._spec.key}"

    @property
    def is_on(self) -> bool:
        return self._spec.getter(self._data_handler)

    async def async_turn_on(self, **_kwargs) -> None:
        await self._spec.setter(self._data_handler, True)
        self._coordinator.schedule_followup_refresh()
        if self._spec.key == "manual_defrost":
            self._schedule_auto_off()

    async def async_turn_off(self, **_kwargs) -> None:
        self._cancel_auto_off()
        await self._spec.setter(self._data_handler, False)
        self._coordinator.schedule_followup_refresh()

    # --- manual defrost safety: never leave the flag set ----------------------
    # A defrost cycle ends at the latest after "Defrost out time" minutes. If
    # the pump has not cleared the flag by then (plus a margin for the 60 s
    # poll), clear it ourselves so it cannot trigger another cycle later.
    AUTO_OFF_MARGIN_MIN = 2

    def _schedule_auto_off(self) -> None:
        self._cancel_auto_off()
        minutes = (self._data_handler.defrost_out_time or 12) + self.AUTO_OFF_MARGIN_MIN

        async def _auto_off(_now):
            self._auto_off_cancel = None
            if self._data_handler.is_manual_defrost:
                await self._spec.setter(self._data_handler, False)
                self._coordinator.schedule_followup_refresh()

        self._auto_off_cancel = async_call_later(
            self.hass, timedelta(minutes=minutes), _auto_off
        )

    def _cancel_auto_off(self) -> None:
        cancel = getattr(self, "_auto_off_cancel", None)
        if cancel is not None:
            cancel()
            self._auto_off_cancel = None

    async def async_will_remove_from_hass(self) -> None:
        self._cancel_auto_off()
