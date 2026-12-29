# OptiBee Home Assistant Integration

Native Home Assistant custom integration for OptiBee Energy Gateways.

OptiBee appears as an Energy Gateway / Hub. Device Twins exported by the
OptiBee gateway appear as Home Assistant devices, and useful capabilities appear
as sensors, binary sensors, switches, numbers and selects.

## Status

Beta. Works with OptiBee Energy gateways on your local network.

- Zeroconf discovery: `_optibee._tcp.local.`
- Config flow: supported
- Push updates: WebSocket stream from the OptiBee adapter
- Install: Home Assistant Marketplace or HACS, as a custom repository
- Pairing: paste the token shown in the Home Assistant app logs on the gateway

## Setup

Setup has two sides: enable the adapter on your OptiBee gateway, then add the
integration in Home Assistant.

### 1. On the OptiBee gateway

1. Open the OptiBee web interface and sign in.
2. Go to **Apps** and install / start **Home Assistant** (if it is not
   already running).
3. Open that app's **Logs** tab and find the line:

   ```
   HA pairing token: xxxxxxxxxxxxxxxxxxxxxxxx
   ```

   Copy the code after `HA pairing token:`. It stays the same across restarts,
   so you only need to do this once. (If the line has scrolled out of view,
   restart the app from its page to print it again.)

### 2. In Home Assistant

1. Install this integration (see [Install](#install)), then restart Home Assistant.
2. Most gateways are discovered automatically: go to **Settings → Devices &
   services**; OptiBee appears under **Discovered** as
   **OptiBee Energy · &lt;your gateway&gt;**. Click **Add**. The gateway address is
   filled in for you.
   (No auto-discovery? Click **Add Integration → OptiBee** and enter the gateway
   address in this form:
   `https://<IP address of the gateway>/app/io.optibee.home-assistant`.)
3. Paste the pairing token from step 1 and submit.

Readings work right after pairing. To control devices from Home Assistant, allow it
on the gateway first: see [Control devices](#control-devices-from-home-assistant).

Each gateway shows its own name (model and serial), so several OptiBee gateways
on the same network stay easy to tell apart.

## Install

Marketplace and HACS need a free GitHub account: Home Assistant asks you to connect it
with a code the first time. Installing by hand needs no account.

### Home Assistant 2026.11 or newer: Marketplace

1. Go to **Settings → Marketplace** and select **Add from link**.
2. Enter `https://github.com/optibee-energy/homeassistant-optibee` and select **Add**.
3. Open OptiBee and install it.
4. Restart Home Assistant, then follow **Setup → In Home Assistant** above.

### Older Home Assistant (2025.1 to 2026.10): HACS

1. Open HACS, then the menu with the three dots → **Custom repositories**.
2. Enter `https://github.com/optibee-energy/homeassistant-optibee`, choose the type
   **Integration** and select **Add**.
3. Open OptiBee and download it.
4. Restart Home Assistant, then follow **Setup → In Home Assistant** above.

### By hand

1. Download `Source code (zip)` of the newest release from
   <https://github.com/optibee-energy/homeassistant-optibee/releases> and unpack
   it.
2. Copy the folder `custom_components/optibee` into the `custom_components`
   folder of your Home Assistant configuration folder. Create
   `custom_components` if it does not exist. The result is
   `<config>/custom_components/optibee/manifest.json`.
3. Restart Home Assistant, then follow **Setup → In Home Assistant** above.

## Control devices from Home Assistant

Reading works right after pairing. Controlling does not: the gateway owner has
to allow it first.

### Allow control on the gateway

1. Open the OptiBee web interface and sign in as the owner.
2. Go to **Settings → App and external access**.
3. Under **App tokens**, find **Home Assistant** and switch on **Control**. You
   can limit it to selected devices.
4. The gateway asks for your password again before it saves this.

**Control** covers most functions: chargers, heat pumps, plugs, lights, limits.
Settings of a battery or an inverter (for example the battery's operating mode
or its charge limits) need **Commissioning** on the same page, and only the
installer of the gateway can grant that.

Until then every switch, number and select of the integration answers with an
error; see [Troubleshooting](#troubleshooting). To take control away again,
switch **Control** off on the same page.

### A limit set from Home Assistant holds for 1 hour

Some controls are limits, for example the power limit of a charger or the
export limit of an inverter. The gateway accepts a limit only for a set time, so
that a device does not stay throttled when Home Assistant is switched off or an
automation stops.

- A limit you set from Home Assistant holds for **1 hour**. Then it ends by
  itself and the device goes back to what applied before.
- On some devices the number keeps showing the last value you set after the
  limit has ended. A charger, for example, has the sensor `charge_limit_active`
  that says whether a limit applies.
- To hold a limit for longer, set it again before the hour ends, for example
  with an automation that runs every 30 minutes.
- Switches and modes have no such time. They stay as you set them until
  somebody changes them.
- Home Assistant shows a limit as set after about 10 seconds. For about 90
  seconds after that, the gateway refuses another change to the same device
  with "the device is busy with another write". Try again then.

A grid operator's limit and the gateway's own safety limits come first. A
control that would break one of them is refused.

## What appears in Home Assistant

- **Readings** are read-only sensors and binary sensors: power, energy, state
  of charge, temperature, status.
- **Controls** are the functions the gateway can carry out on a device, such as
  a charger's power limit or a heat pump's operating mode.
- **Problem** is a binary sensor per device and one for the gateway. It is on
  while the gateway has an open alert; the alerts are in its attributes.

### Entities that start disabled

Home Assistant keeps the history of every enabled entity. To keep its database
small, these readings start disabled:

- voltage and grid frequency
- reactive power, reactive energy and apparent power
- power factor

To use one, open the device in Home Assistant, click **+N disabled entities**,
click the entity, open its **Settings** and click **Enable**.

The Home Assistant app on the gateway decides this. With an older app all
readings start enabled. An entity that Home Assistant already knows keeps its
setting.

### How much the database grows

A reading is written to the Home Assistant database when its value changes, at
most about every 10 seconds per entity. A value that does not change writes
nothing.

Measured on a gateway with 10 devices and 145 entities, one Home Assistant
each, at the same time: about 1,400 rows per hour with the readings above
disabled, 2,700 with all of them enabled. Before version 0.1.12 it was 15,400.

Fast readings such as grid power still write up to about 8,600 rows per entity
and day. If you do not need the history of an entity, disable it or exclude it
in the [recorder settings](https://www.home-assistant.io/integrations/recorder/).

## Privacy

The integration talks only to your gateway. It sends nothing to OptiBee, Beeker
or anybody else.

Some names and ids in Home Assistant contain the serial number of your gateway
or of a device:

- the gateway's name and the title of the integration entry, for example
  `OBEM400P-A1234XYZ`, and the entity id of the gateway's problem sensor
- the internal unique ids of all devices and entities. They also contain the id
  the gateway gave each device, which for some devices is built from its serial
  number or network address.

Check screenshots and the files under `.storage` before you post them. The
**Download diagnostics** file of this integration contains neither the address,
the serial number nor the token.

## Security

- The pairing token lets its holder read the gateway and, once you allowed it,
  control devices. Treat it like a password. It cannot be replaced in the web
  interface yet. To cut off access, switch off **Control** on the gateway or stop
  its Home Assistant app.
- Gateways use a self-signed certificate that this integration does not verify
  yet. Use it only on a network you trust, and check the gateway address before
  you paste the token.
- If the gateway stops answering and is announced at another address, Home
  Assistant asks before it uses the new one. Confirm only if the address really
  changed.

## Known limitations

- Some readings are named after the gateway's data point, for example
  `active_power_l1`, because the device has no better label for them.
- Controls with several values are missing, for example a battery's charge
  power together with its direction.
- See also [Security](#security): the gateway's certificate is not verified.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| The gateway is not under **Discovered** | Discovery needs both in the same network segment. Add the integration by hand with the gateway address. |
| "Could not reach the OptiBee gateway" | Check the address. It ends with `/app/io.optibee.home-assistant`. Check that the Home Assistant app on the gateway is running. |
| "That pairing token was not accepted" | Copy the token again. Copy only the code after `HA pairing token:`. |
| A control fails with "OptiBee refused this control: …" or "… returned 403 …" | The text names the reason. "lacks the control scope": allow **Control**, see [above](#allow-control-on-the-gateway). "does not cover the requested resource": **Control** is limited to devices and this one is not among them. "lacks the commission scope": a battery or inverter setting, which needs **Commissioning** from the installer. |
| A control fails with "the device is busy with another write" | The gateway is still working on the last change to this device. Try again after 90 seconds. |
| A limit went back to its old value after an hour | That is intended, see [above](#a-limit-set-from-home-assistant-holds-for-1-hour). |
| An entity is "unavailable" | The gateway has no valid value for it, usually because the device is offline. Look at the device in the OptiBee web interface. |

For anything else open an issue at
<https://github.com/optibee-energy/homeassistant-optibee/issues>. Attach the
diagnostics file: **Settings → Devices & services → OptiBee Energy**, three
dots, **Download diagnostics**.

## Update and remove

Update in Marketplace or HACS, or copy the new `custom_components/optibee` over
the old one. Restart Home Assistant afterwards. Entities keep their ids and
their history.

To remove the integration:

1. **Settings → Devices & services → OptiBee Energy**. Click the three dots
   next to your gateway and select **Delete**. Its devices and entities are
   deleted.
2. Remove **OptiBee** in Marketplace or HACS, or delete the folder
   `custom_components/optibee`.
3. Restart Home Assistant.
4. On the gateway, switch off **Control** for Home Assistant if you had allowed
   it.

## Versions

Releases follow the version in `manifest.json`. Each gateway app release is
tested against every integration version that is still in use, and against the
oldest and the current Home Assistant, so you can update the gateway and the
integration in any order. What changed is in the [changelog](CHANGELOG.md).

## Brand Images

`custom_components/optibee/brand/` ships the OptiBee icon and logo with the
integration. Home Assistant 2026.3 and newer prefer these local files over the
Home Assistant brands CDN, so the integration needs no entry
in the brands repository.

| File | Size | Used for |
| --- | --- | --- |
| `icon.png` / `icon@2x.png` | 256 / 512 px square | light theme icon |
| `dark_icon.png` / `dark_icon@2x.png` | 256 / 512 px square | dark theme icon |
| `logo.png` / `logo@2x.png` | 256 / 512 px tall | light theme logo |
| `dark_logo.png` / `dark_logo@2x.png` | 256 / 512 px tall | dark theme logo |

All of them show the OptiBee wordmark from the OptiBee logo kit; do not redraw or
recolor it.

## Repository Boundary

This repository contains only the Home Assistant client integration:

- `custom_components/optibee/`
- config flow and Zeroconf discovery
- local OptiBee API client
- Home Assistant device/entity mapping
- translations and HACS metadata

## License

The source code is under the [MIT license](LICENSE). The OptiBee and Beeker
names, icons and logos are not: see [TRADEMARKS.md](TRADEMARKS.md).
