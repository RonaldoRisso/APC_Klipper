# APC_Klipper

USB UPS monitoring for Klipper printers using Mainsail, with optional Telegram alerts and live status queries.

**Experimental community edition.** The original implementation was tested with the APC BZ1500PBI-BR (USB 051d:c812, protocol model 190) on an MKS Pi running Debian-based Linux. This community adaptation has not yet been tested end-to-end on a separate installation. Other models and Fluidd are not verified.

## Features

- Read-only USB UPS telemetry: mains/battery status, input and output voltage, estimated active power, battery voltage, estimated battery charge, and apparent load (VA / 1500 VA).
- Repositionable Mainsail dashboard panel with native collapse and layout controls.
- Optional Telegram notifications for power loss/restoration, USB communication loss/restoration, and estimated battery thresholds (30% and 15%).
- Telegram /status and persistent status-query button.
- No automatic shutdown, no UPS power commands, and no modification of Mainsail frontend files.

## Installation

Requirements: Debian/Ubuntu/Armbian, systemd, Nginx with http_sub_module, Python 3, Git, sudo, and an existing Mainsail/Klipper/Moonraker installation. Install while the printer is idle. Stop other UPS serial monitors manually. Do not install alongside APC_Voron.

```bash
git clone https://github.com/RonaldoRisso/APC_Klipper.git
cd APC_Klipper
bash install.sh
```

Default Nginx site: /etc/nginx/sites-available/mainsail. For a nonstandard deployment, use MAINSAIL_NGINX_SITE=/absolute/path bash install.sh and the same environment variable for subsequent update and removal. Only a single server block is supported.

## First-use configuration (required for dashboard)

Add this harmless placeholder to printer.cfg, then restart Klipper while idle:

```ini
[gcode_macro APC_KLIPPER]
description: Visual anchor for APC UPS panel
gcode:
    G4 P0
```

1. In Mainsail interface settings, create a macro group named exactly **APC_UPS**.
2. Add only the macro APC_KLIPPER to that group.
3. Enable it in standby, printing and paused states.
4. Enable the group in the dashboard layout for each desired screen size.
5. Refresh the browser (Ctrl+F5).

The telemetry is embedded inside this group's native card. Drag the group in the layout settings to move the UPS panel. If the group is hidden, the panel is hidden too; monitoring and Telegram continue.

## First-use Telegram configuration (optional)

Each installation uses its own Telegram bot token and numeric chat ID. No personal credentials are supplied.

1. Create your own bot using @BotFather and /newbot.
2. Open a conversation with your bot and send /start.
3. Obtain your own numeric chat ID (for example via @userinfobot).
4. When the installer asks whether to configure Telegram, answer s or y, then enter your token and chat ID. The token prompt is hidden.

You may also configure it later:

```bash
cd ~/APC_Klipper
bash configure-telegram.sh
```

Credentials are stored locally at /etc/apc-klipper/telegram.json with restricted permissions. They are not committed to Git. Do not publish your token. Send /status or tap the persistent Consultar status button. Responses are restricted to the configured chat. No inbound port forwarding is required. Internet loss can delay or lose notifications; the queue is bounded and held in RAM.

## Optional PW OFF shortcut (advanced)

Disabled by default. Only use this feature if your printer already has a correctly configured and tested native Mainsail output control labeled exactly PW OFF. The project does not create or configure GPIO pins. This manual control may immediately cut printer power; it is not a UPS shutdown command.

Keep the Miscellaneous panel enabled. To opt in on the current browser, open developer tools (F12), select Console and enter:

```javascript
localStorage.setItem('apc-klipper.enable-power','true'); location.reload()
```

Disable it with:

```javascript
localStorage.removeItem('apc-klipper.enable-power'); location.reload()
```

The shortcut is hidden when the original control is absent or unavailable. Confirmation is required before forwarding a click. Do not test during printing or with heaters active.

## Update, diagnostics and removal

```bash
cd ~/APC_Klipper
bash update.sh
```

```bash
systemctl status apc-klipper apc-klipper-telegram --no-pager
cat /run/apc-klipper/status.json
sudo journalctl -u apc-klipper -n 50 --no-pager
```

Test Telegram:

```bash
sudo -u apc-klipper /usr/bin/python3 /opt/apc-klipper/telegram_notify.py --test
```

Uninstall:

```bash
cd ~/APC_Klipper
bash uninstall.sh
```

Remove the APC_UPS macro group and APC_KLIPPER macro manually if no longer needed. Telegram credentials remain locally; optionally remove /etc/apc-klipper after uninstalling. Refresh Mainsail.

## Limitations and safety

Telemetry is not a calibrated power meter or battery management system. Battery percentage is voltage-derived and can vary abruptly under load or charging. Do not rely on it for safety-critical or automated shutdown decisions. USB loss reports OFFLINE. The dashboard uses DOM integration rather than an official plugin API; future Mainsail changes may require adjustments.

## License and credits

GPL-2.0-or-later; see LICENSE. APC protocol formulas adapted from [Network UPS Tools microsol-apc.h](https://github.com/networkupstools/nut/blob/master/drivers/microsol-apc.h), Copyright (C) 2004 Silvino B. Magalhaes, 2019 Roberto Panerai Velloso, 2021 Ygor A. S. Regados.

Independent community project; not affiliated with APC, Klipper, Mainsail or NUT. Contributions and compatibility reports welcome. Never include credentials or private configuration in issues.
