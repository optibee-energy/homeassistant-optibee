# Changelog

## 0.1.12

- A reading that does not change no longer writes to the Home Assistant
  database. Measured on a gateway with 145 entities: 15,400 rows per hour
  before, 2,700 after, 1,400 with the readings of the next point disabled.
  The attribute `optibee_timestamp` is gone for this reason; use Home
  Assistant's own `last_reported`.
- Voltage, grid frequency, reactive and apparent power, reactive energy and
  power factor start disabled when the Home Assistant app on the gateway asks
  for it. Older apps do not. Entities you already have stay as they are.
- A control the gateway refuses shows the reason, for example that the owner
  has not allowed Control for Home Assistant yet.
- The README explains how to allow control, how long a limit holds, what is
  stored in the database, privacy, troubleshooting and removal.

## 0.1.11 (2026-12-25)

- Home Assistant no longer waits several minutes for this integration at every
  restart. Groups and automations were not ready until then.

Nothing changes for your devices, entities and history.

## 0.1.10 (2026-12-25)

- Installation steps for Home Assistant 2026.11 and newer, where HACS is now
  the built-in Marketplace.

The integration itself is unchanged from 0.1.9.

## 0.1.9 (2026-12-24)

First public release (beta).

- Finds OptiBee gateways on the local network and pairs with a token.
- Sensors, switches, numbers and selects for your devices, with live updates.

Needs Home Assistant 2025.1 or newer.
