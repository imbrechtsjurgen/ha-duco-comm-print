# Duco Ventilation - Home Assistant Integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)

Home Assistant integration for the **Duco DucoBox Focus** with **Communication Print** (local polling, no cloud).

## Features

- 🌡️ **Sensors**: Temperature, CO2, Humidity, actual/target fan speed, state, mode, error per room
- 🔄 **Operation state select**: AUTO / AUT1 / AUT2 / AUT3 / MAN1 / MAN2 / MAN3 / EMPT / CNT1-3 / MAN1-3x2 / MAN1-3x3
- 💨 **Overrule slider**: Set manual fan % per node (0 = auto, 1-100 = override)
- 🚀 **Boost button**: Instantly set a room to 100% + MAN3 state
- ❌ **Clear Overrule button**: Restore node to 255 overrule + AUTO state
- 🔁 **Node Reset button**: Request device reset per node (hidden by default)
- 📊 **Board diagnostics**: IP, MAC, uptime, firmware via board_info
- 🔁 **Board Reboot button**: Restart the Communication Print

## Requirements

- Duco DucoBox Focus with **Communication Print** installed
- Communication Print reachable on your local network (default: `192.168.100.11`)
- Home Assistant 2023.1 or newer

## Installation via HACS

1. Open **HACS** → **Integrations** → **⋮** → **Custom repositories**
2. Add: `https://github.com/yourusername/duco_ventilation` — Category: **Integration**
3. Search for **"Duco Ventilation"** and install
4. Restart Home Assistant

## Manual Installation

Copy `custom_components/duco_ventilation/` to `config/custom_components/` and restart HA.

## Configuration

**Settings → Devices & Services → Add Integration → "Duco Ventilation"**  
Enter IP address (default: `192.168.100.11`).

## Complete API Reference

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `GET /nodelist` | Read | List all node IDs |
| `GET /nodeinfoget?node={id}` | Read | Full node status (temp, CO2, RH, state, mode, ovrl, ...) |
| `GET /nodeconfigget?node={id}` | Read | Editable config per node (with Val/Min/Max/Inc) |
| `GET /nodeconfigset?node={id}&para={key}&value={val}` | Write | Set a config parameter |
| `GET /nodesetoperstate?node={id}&value={state}` | Write | Set operation state |
| `GET /nodesetoverrule?node={id}&value={val}` | Write | Set overrule (0-100 or 255=auto) |
| `GET /nodesetparent?node={id}&parent={val}` | Write | Set parent node |
| `GET /nodesetasso?node={id}&asso={val}` | Write | Set node association |
| `GET /nodereset?node={id}` | Write | Request device reset |
| `GET /nodeloaddefaults?node={id}` | Write | Load factory defaults |
| `GET /nodeshow?node={id}&value={0\|1}` | Write | Toggle show flag |
| `GET /nodesetlinkmode?node={id}&value={0\|1}` | Write | Toggle link mode |
| `GET /board_info` | Read | Board serial, MAC, IP, uptime, swversion |
| `GET /boardreset` | Write | Reboot the Communication Print |
| `GET /boxconfigget` | Read | Box configuration |
| `GET /boxconfigset?mod={m}&para={p}&value={v}` | Write | Set box config |
| `GET /ecoconfigget` | Read | ECO configuration |
| `GET /ecoconfigset?mod={m}&para={p}&value={v}` | Write | Set ECO config |
| `GET /ipconfigget` | Read | IP configuration |
| `GET /ipconfigset?mod={m}&para={p}&value_A={a}...` | Write | Set IP config |

All write endpoints return `"SUCCESS"` or an error string.

### Operation States
`AUTO`, `AUT1`, `AUT2`, `AUT3`, `MAN1`, `MAN2`, `MAN3`, `EMPT`, `CNT1`, `CNT2`, `CNT3`, `MAN1x2`, `MAN2x2`, `MAN3x2`, `MAN1x3`, `MAN2x3`, `MAN3x3`

### Overrule Values
`0–100` = manual override %, `255` = no override (auto)

## Entities per Node

| Entity | Type | Notes |
|--------|------|-------|
| `{room} Temperature` | Sensor | °C |
| `{room} CO2` | Sensor | ppm, CO2 nodes only |
| `{room} Humidity` | Sensor | %, RH nodes only |
| `{room} Ventilation Actual` | Sensor | Current fan % |
| `{room} Ventilation Target` | Sensor | Target fan % |
| `{room} State` | Sensor | Current state |
| `{room} Mode` | Sensor | AUTO or MANU |
| `{room} Error` | Sensor | Error code |
| `{room} Firmware Version` | Sensor | Disabled by default |
| `{room} Serial Number` | Sensor | Disabled by default |
| `{room} Operation State` | Select | Set state |
| `{room} Overrule` | Number | 0=auto, 1-100=override % |
| `{room} Boost` | Button | 100% + MAN3 |
| `{room} Clear Overrule` | Button | 255 + AUTO |
| `{room} Node Reset` | Button | Disabled by default |
