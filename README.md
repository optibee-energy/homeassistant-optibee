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
   address, e.g. `https://192.168.1.50/app/io.optibee.home-assistant`.)
3. Paste the pairing token from step 1 and submit.

Each gateway shows its own name (model and serial), so several OptiBee gateways
on the same network stay easy to tell apart.

## Install

Both ways need a free GitHub account: Home Assistant asks you to connect it with a
code the first time.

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

## Security

- The pairing token lets its holder read and control the gateway. Treat it like
  a password.
- Gateways use a self-signed certificate that this integration does not verify
  yet. Use it only on a network you trust, and check the gateway address before
  you paste the token.
- If the gateway stops answering and is announced at another address, Home
  Assistant asks before it uses the new one. Confirm only if the address really
  changed.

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
