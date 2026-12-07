# Changelog

## [1.2.7] - 2026-12-07

### Changed
- **Manual defrost is now a button** instead of a switch. The pump clears the flag itself right after the cycle starts, so a switch always read "off". The old `Manual defrost` switch from 1.2.6 is removed; delete the leftover (unavailable) switch entity in the entity registry. The safety clear after *Defrost out time* + 2 minutes is kept.

## [1.2.6] - 2026-12-07

### Added
- **Manual defrost switch** — config register 5 (`config_sys2`) bit 0, the "mandatory defrosting" (P0) function of the wired controller. Only this one bit is written (read-modify-write); the other bits of the register are never touched. The switch switches itself off again after *Defrost out time* + 2 minutes if the pump has not cleared the flag by then.

## [1.2.5] - 2026-12-05

### Fixed
- **Time zone sent to the pump** — the timestamp in the auth handshake carried a hard-coded time zone of `2`. It now carries the UTC offset (in whole hours) of the time zone configured in Home Assistant, so it follows daylight saving time.

### Added
- **Dutch translation** (`translations/nl.json`).
- **Options flow texts** — the "change password" options screen had no title, description or field label; these are now in `strings.json` and the English and Dutch translations.

## [1.2.4] - 2026-12-05

### Fixed
- **Climate deprecation warnings** — Home Assistant warned that the climate entity uses the deprecated `temperature_unit`, `current_temperature` and `target_temperature` (removed in 2027.11). The entity now provides `native_temperature_unit`, `native_current_temperature` and `native_target_temperature`, and falls back to the old names on older Home Assistant versions.

### Changed
- **HACS compliance** — fixed `hacs.json` (invalid keys and minimum version, now 2024.1.0), added `iot_class`, `issue_tracker` and `codeowners` to the manifest, added an MIT license and a GitHub Actions workflow running HACS and hassfest validation.

## [1.2.3] - 2026-10-17

### Fixed
- **A wrong password showed up as a cryptic parse error.** With a wrong password the pump still completes the auth handshake, but answers every command with cmd `0xf3`, code 7. That reply is now reported as "pump rejected the request (code 7) — wrong password?".

## [1.2.2] - 2026-10-17

### Changed
- **Diagnostics for unparseable query responses** — when the pump answers a query without a status or config section, the error (shown as the config entry's retry reason) now includes the response command, length, parsed payload sub-types and the raw packet bytes. The full response is also logged at debug level.

## [1.2.1] - 2026-09-25

### Fixed
- **Offline tolerance was ignored** — entities went unavailable on the first failed poll instead of after 5 consecutive failures. Availability (and the Connectivity sensor) now follow the coordinator.
- **Toggling two register-4 settings quickly reverted the first** (e.g. both timer switches, or a switch then an HVAC mode change within the 5 s follow-up window). The cached config value is now updated immediately after a successful write.
- **Writes that got no ACK were reported as successful** — a timed-out `set_config` now raises and gets the usual re-auth + retry.
- **A poll running alongside a write could break both**, since the write tears down and re-handshakes the shared session. All pump I/O is now serialized.
- **Session left half-initialised when a poll timed out mid-handshake**, costing an extra failed round-trip on the next poll.
- **`InvalidStateError` in the UDP client** when a late or duplicate datagram arrived.
- **Error messages sensor failed with several alarms active** — HA's 255-character state limit is now respected; the full list is in the `error_message` attribute.
- **Changing the password in options had no effect until HA restarted** — the entry now reloads.
- **Alarm codes were decoded against the wrong bit layout.** The official Android app (v1.8) defines alarm words 1–3 as status registers 48–50 with a non-sequential code order: PP01–PP11 are in register **49**, EE16–EE21 are split across 48/49 and EE22–EE28 are in register 50. The error-messages sensor and Alarm binary sensor now use that layout.
- **Frost protection never fired** — it read register 50 bit `0x40` (EE28 in the app's table) instead of PP07 at register 49 bit `0x40`.

## [1.2.0] - 2026-06-16

### Added
- **`binary_sensor` platform** — three new binary sensors:
  - **Frost protection** (`device_class: cold`) — on when the pump's anti-freeze protection (PP07) is active. Reads alarm register 50 bit `0x40`, matching this firmware's register layout.
  - **Connectivity** (`device_class: connectivity`) — stays available to report `off` when the pump goes offline.
  - **Alarm** (`device_class: problem`) — on when any alarm is active, with the decoded message in the `error_message` attribute.
- **Device registry grouping** — all entities (sensors, climate, numbers, switches, times, binary sensors) now attach to a single Alsavo Pro *device* via a shared `AlsavoProEntity` mixin, with manufacturer/model/serial and live HW/SW versions. Entity IDs and names are unchanged — entities just group under one device card.

## [1.1.0] - 2026-05-17

### Added
- **`number` platform** — five writeable installer settings, with min/max taken directly from the official Android app:
  - Defrost in temperature (-30 … 0 °C)
  - Defrost out temperature (2 … 30 °C)
  - Defrost in time (30 … 90 min)
  - Defrost out time (1 … 12 min)
  - Water temperature compensation (-9.0 … 9.0 °C, step 0.1)
- **`switch` platform** — three boolean flags on config register 4:
  - Timer on enabled
  - Timer off enabled
  - Pump continuous run (water circulation mode)
- **`time` platform** — daily timer schedule:
  - Timer on time (HH:MM)
  - Timer off time (HH:MM)
- HVAC modes are now device-type-aware: each Alsavo device type (FreqAll, Single, FixCh, FreqCh, FixAll) only exposes the modes its hardware supports
- 5-second follow-up refresh after every control command — UI reflects the settled pump state without waiting for the next 60 s poll

### Fixed
- **Set-target/mode/preset writes no longer silently dropped.** The pump only commits config writes on a freshly authenticated session; the persistent-session refactor briefly broke this by reusing a CSID/DSID across writes. Writes now always re-handshake; reads keep reusing the session.
- **`Cold over` sensor showed `65516` instead of `-20`.** The register is a signed 16-bit hysteresis offset but was being read as unsigned. Both `Hot over` and `Cold over` now use the signed interpretation.
- **First query after a write no longer wastes 2 s on a stale-packet retry.** The pump invalidates the session right after a config write; the integration now disconnects proactively so the follow-up read does a fast handshake instead of going through the bad-response → sleep → re-auth path.
- **Startup no longer fails permanently if the pump is briefly unreachable.** Up to 5 consecutive polling failures are tolerated before entities go unavailable.
- **Empty/truncated response packets no longer return zeros silently** — `query_all` now validates the response carries both a status and config section and raises `ConnectionError` otherwise.
- Pre-existing `_followup_cancel` `TypeError` on the second consecutive command (the handle was being called instead of `.cancel()`-ed).
- Follow-up refresh timer is now properly cancelled on config-entry unload, so reloading the integration mid-window no longer leaves a dangling timer firing against a torn-down coordinator.

### Changed
- Persistent UDP session across the 60 s poll interval (reads); fresh handshake per write. Reduces protocol overhead from ~56 ms per call to ~10 ms per call for reads.
- Dropped dead code: `AlsavoSocketCom.send_packet`, `AlsavoSocketCom.send`, `UDPClient.send`, `UDPClient.SimpleClientProtocol` — only the request/response path is used now.

## [1.0.5] - 2026-05-13

### Fixed
- Replaced deprecated `async_timeout` package with stdlib `asyncio.timeout` (HA 2024.x compatibility)
- Replaced deprecated `async_forward_entry_unload` (called twice) with `async_forward_entry_unloads` accepting a list
- Removed deprecated `CONNECTION_CLASS` from `ConfigFlow`
- Fixed `OptionsFlowHandler` constructor — HA no longer passes `config_entry`; moved `async_get_options_flow` as a `@staticmethod` inside `ConfigFlow`
- Fixed `MissingPasswordValue` exception being raised but never caught in `async_step_user`
- Replaced `asyncio.get_event_loop()` (deprecated in Python 3.10+) with `asyncio.get_running_loop()` in `UDPClient`
- Fixed absolute import `from custom_components.alsavopro.const import ...` to relative `from .const import ...`
- Renamed `async_add_devices` to `async_add_entities` in sensor setup
- Replaced bare `"°C"` strings with `UnitOfTemperature.CELSIUS` constant in sensor definitions
- Fixed log strings with double closing parentheses in `AlsavoPyCtrl`
- Removed unused imports (`CONF_PASSWORD`, `CONF_IP_ADDRESS`, `CONF_PORT`, `CONF_NAME`) from `climate.py`
- Fixed `manifest.json` version to match released version

## [1.0.4] - 2024

### Added
- Additional sensor entities (EEV opening, compressor speed, device status, min/max temperatures, manual settings)

## [1.0.3] - 2024

### Added
- Alarm code registers 48, 49, 50 with full error descriptions
- Error messages sensor aggregating all active alarm codes

## [1.0.2] - 2024

### Added
- Initial HACS release
- Climate entity with heat, cool, auto, and off modes
- Preset modes: Silent, Smart, Powerful
- Temperature sensors: water in, water out, ambient, cold pipe, heating pipe, IPM module, exhaust
- Config sensors: heating/cooling/auto target temperatures, power mode
- Compressor current, frequency, and fan speed sensors
