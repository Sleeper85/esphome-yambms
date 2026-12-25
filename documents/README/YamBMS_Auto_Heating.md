# Auto Heating

[![Badge License: GPLv3](https://img.shields.io/badge/License-GPLv3-brightgreen.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Badge Version](https://img.shields.io/github/v/release/Sleeper85/esphome-yambms?include_prereleases&color=yellow&logo=DocuSign&logoColor=white)](https://github.com/Sleeper85/esphome-yambms/releases/latest)

When to use: your batteries stand in a cold place, and the BMS blocks charging at low temperature (most LFP BMS block below about `5°C`). In winter the sun is then up before the packs can take a charge.

`Auto Heating` switches a heater per battery from the main `YamBMS` node. It can pre-heat a pack so it is warm when the charge period starts, or keep it warm while it charges, discharges or all the time. The heater can be:

- a **heating pad** on a heater node: an ESP32 relay board on the multi-node RS485 bus (`heater_node_modbus_server.yaml`), or
- any **ESPHome switch**, e.g. the heater output of the BMS itself.

## Modes

Each battery has a `Heating mode`:

| Mode | Heats |
|---|---|
| `Off` | never |
| `Pre-heat` | once a day, before the charge start |
| `Pre-heat + charge` | pre-heat, then keep warm while the pack charges |
| `On charge` | keep warm while the pack charges |
| `On discharge` | keep warm while the pack discharges |
| `Always` | keep warm |

**Keep warm** is a thermostat on the pack's **min** temperature: the heater goes on below `Heating target temperature - Heating hysteresis` and off at the target.

**Charging** means the pack current is above `+Heating current threshold`. It also counts while the pack is blocked by the cold (`charging allowed` off and below the target) and the YamBMS total current is above the threshold: a blocked pack draws no current itself, so it would otherwise never count as charging. **Discharging** means the pack current is below `-Heating current threshold`. Both must hold for `60s` before they count.

Once a pack counts as charging, it does so until the current has stayed below `0.5A` for `5min` (substitutions `auto_heating_charge_end_current` and `auto_heating_charge_end_hold_ms`), so a charge current that changes with clouds and loads does not switch the heater on and off. During these 5 minutes the heater can run from the battery, also below `Heating min SoC`.

> [!IMPORTANT]
> A heater powered from the battery pulls the measured current down: a pad on the battery bus is shared by all packs (one pack can take most of it), and a heater inside the BMS only shows on its own pack's BMS current, not on the shunts. Set `Heating current threshold` above the largest share a heater can take from one pack, e.g. `3A` for `2A` pads. Otherwise a pack that just counts as charging can drop below `0.5A` as soon as its heater starts, and `On charge` / `Pre-heat + charge` keep switching on and off. `On discharge` does not suit battery-powered heaters: once on, the heater makes the pack discharge and keeps itself on until the target is reached.

## Pre-heating

The charge start comes from outside, typically Home Assistant using the solar forecast: it writes `Heating charge start hour` (`0-23`) once a day, or `-1` when no charge is expected today (pre-heating is skipped). If nothing was written today, `Heating fallback hour` is used, so pre-heating also works without HA.

While the pack's min temperature `T` is below the target, the start is planned as

```
start = charge start - (target - T) / Heating rate - Heating start margin
```

capped at `Heating max duration` before the charge start. The plan is recalculated every cycle until it starts, so it moves earlier while the pack cools overnight.

State per battery (`Heating status`):

- `Planned`: a start is planned (`Heating planned start`).
- `Heating`: running. A pre-heat still running at the charge start continues.
- `Done`: target reached, `Heating max duration` over, overheat, or the heater was switched off by someone else (see [Switch heater](#switch-heater)). No new pre-heat today.
- `Idle`: nothing to do (at target, charge period started, SoC below the limit, no charge today). A running pre-heat returns to `Idle` if the SoC or charge start condition fails.

`Done` is reset at midnight and whenever `Heating charge start hour` is written. The state and the start time are stored, so a reboot of the main node neither restarts the max duration nor repeats a finished pre-heat. Without a valid time (SNTP), nothing is planned; the keep-warm modes still work.

## Safety

- **Overheat:** the heater is off while the pack's **max** temperature is at or above `Heating overheat limit` (status `Overheat`).
- **Min SoC:** no heating below `Heating min SoC` (YamBMS SoC), except while the pack charges.
- **Offline:** the heater is off if the BMS data or the heater is not available (status `Offline`).
- **Heater node watchdog:** if the main node stops polling a heater node, the node switches its pads off by itself after its `Modbus timeout`.

## Settings

These entities belong to the `YamBMS` device:

- `Auto Heating`: enables or disables the function (default `off`). Off switches the heaters off.
- `Heating charge start hour`: `-1..23`, written by HA (default `10`).
- `Heating fallback hour`: used if the charge start was not written today (default `10`).
- `Heating start margin`: added to the planned heating time (default `30 min`).
- `Heating max duration`: max time of one pre-heat (default `4 h`).
- `Heating min SoC`: default `20%`.
- `Heating current threshold`: default `1 A`.
- `Heating charge start`: today's charge start (timestamp), and `Heating charge start source` (`HA`, `Fallback`, `No charge today`, `No time`).

These entities belong to each heated `BMS` device:

- `Heating mode`: default `Off`.
- `Heating target temperature`: on the min temperature (default `10°C`).
- `Heating hysteresis`: default `1 K`.
- `Heating rate`: how fast the heater warms the pack, measure it once (default `2 K/h`).
- `Heating overheat limit`: on the max temperature (default `15°C`).
- `Heating status`: `Off`, `Idle`, `Planned`, `Heating`, `Done`, `Manual`, `Overheat`, `Offline`.
- `Heating reason`: why, e.g. `Start 06:45, 3.2 h`, `Keep warm (charging)`, `SoC below limit`.
- `Heating planned start`: timestamp of the planned pre-heat, empty if none.
- `Heater`: the actual state of the heater.

## Heater types

### Heating pad on a heater node

A heater node is an ESP32 relay board on the multi-node RS485 bus, Modbus address `15<n>` (`151-159`). Its node YAML includes the board, the Modbus server role, one `heater_node_modbus_server.yaml` and one `heater_pad.yaml` per pad:

```YAML
packages:
  device_board: !include packages/board/board_ESP32_Relay-Board-4CH.yaml

  modbus: !include
    file: packages/board/board_options_itf_modbus.yaml
    vars:
      modbus_role: 'server'
      modbus_uart_id: 'uart_esp_1'

  # Heater node 1: Modbus address 151
  heater_node: !include
    file: packages/heater/heater_node_modbus_server.yaml
    vars:
      heater_node_id: '1'
      heater_pad_count: '2' # number of heater_pad includes below

  heater_pad1: !include
    file: packages/heater/heater_pad.yaml
    vars:
      pad_id: '1'
      pad_name: 'Pad 1'
      pad_pin: ${relay_pin_1}
  heater_pad2: !include
    file: packages/heater/heater_pad.yaml
    vars:
      pad_id: '2'
      pad_name: 'Pad 2'
      pad_pin: ${relay_pin_2}
```

Each pad has a `<pad> mode` select on the heater node: `Auto` follows Auto Heating, `Enabled` / `Disabled` force the relay (shown as `Manual` on the main node). `Enabled time limit` returns an `Enabled` pad to `Auto` after that time. The main node writes the pad request again whenever the read-back differs, e.g. after a reboot of the node.

Heater node register map v1 (FC03/FC04 read, FC06/FC16 write):

| Address | Access | Content |
|---|---|---|
| `0x0000-0x000F` | R/W | Pad 1-16 request: 0 off, 1 on (used in mode Auto) |
| `0x0010-0x001F` | R | Pad 1-16 mode: 0 Disabled, 1 Enabled, 2 Auto |
| `0x0020` | R | Relay state, bit N-1 = pad N |
| `0x0021` | R | Pad count |
| `0x0022` | R | Status flags: bit0 HA API connected, bit1 WiFi connected, bit2 watchdog tripped |
| `0x0023` | R | Watchdog timeout (s) |
| `0x0024-0x0025` | R | Uptime (s), U_DWORD |
| `0x0026` | R | Register map version |

Registers of pads that are not present read 0 and reject writes. Every access feeds the watchdog; when it expires, all requests are cleared.

### Switch heater

Any ESPHome switch, e.g. the BMS heater (Basen: `bms<id>_heating`). On a multi-node setup the BMS node exposes it on register `36` (`bms_modbus_server_heating_switch.yaml`, included by the Basen package) and the main node controls it with `bms_combine_modbus_client_heating_switch.yaml`.

Auto Heating only switches off a heater it switched on itself, because a BMS may heat on its own (Basen heats while charging). If the switch goes off for `30s` while Auto Heating wants it on (e.g. the Basen heater guard on the warmest sensor), the pre-heat ends as `Done` and the thermostat waits for the next cold phase.

> [!TIP]
> The Basen heater guard acts on the **warmest** sensor (`Heating off temperature`), Auto Heating on the **coldest**. Set the target a little below the guard, e.g. `9°C` with a guard of `10°C`.

## Configuration

The global part is included by `yambms.yaml`. On the main `YamBMS` node, add per heater node one `heater_node_modbus_client.yaml`, and per heated battery one heater package:

```YAML
  # Heater node 1 (Modbus 151)
  heater_node1: !include
    file: packages/heater/heater_node_modbus_client.yaml
    vars:
      heater_node_id: '1'
      heater_node_name: 'Heater node 1'

  # BMS 1 heated by pad 1 of heater node 1
  auto_heating1: !include
    file: packages/bms/bms_options_auto_heating_pad.yaml
    vars:
      bms_id: '1'
      heater_node_id: '1'
      heater_pad: '1'

  # BMS 3 heated by its own BMS heater (remote BMS node)
  bms3_heating_switch: !include
    file: packages/bms/bms_combine_modbus_client_heating_switch.yaml
    vars:
      bms_id: '3'
  auto_heating3: !include
    file: packages/bms/bms_options_auto_heating_switch.yaml
    vars:
      bms_id: '3'
      switch_id: 'bms3_heating'
```

### Home Assistant

HA only has to write the charge start hour, e.g. at the first forecast update of the day and whenever the forecast changes:

```YAML
action: number.set_value
target:
  entity_id: number.yambms_heating_charge_start_hour
data:
  value: "{{ 9 if states('sensor.energy_production_today') | float(0) >= 15 else -1 }}"
```
