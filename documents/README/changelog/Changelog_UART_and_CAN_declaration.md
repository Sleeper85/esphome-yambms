# UART and CAN declaration — breaking change

[![Badge License: GPLv3](https://img.shields.io/badge/License-GPLv3-brightgreen.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Badge Version](https://img.shields.io/github/v/release/Sleeper85/esphome-yambms?include_prereleases&color=yellow&logo=DocuSign&logoColor=white)](https://github.com/Sleeper85/esphome-yambms/releases/latest)
![GitHub stars](https://img.shields.io/github/stars/Sleeper85/esphome-yambms)
![GitHub forks](https://img.shields.io/github/forks/Sleeper85/esphome-yambms)
![GitHub watchers](https://img.shields.io/github/watchers/Sleeper85/esphome-yambms)

Since YamBMS 1.8.1, a package that needs a UART or a CAN bus declares it itself. You name the
interface once, in the `vars:` of the package that uses it, and there is no separate interface to
include in the *Board Options* section of your YAML any more.

This page explains what changed and why, and lists every key. For the step-by-step update of an
existing YAML, follow [Upgrade to YamBMS 1.8.1](Changelog_upgrade_to_YamBMS_1.8.1.md).

## Why it changed

Before 1.8.1, a UART was declared in two steps: a `board_options_itf_uart_*.yaml` include, then an
`!extend` of its baud rate. This had three problems:

- **Wrong speeds failed silently.** When two packages extended the same UART, the last one won
  without any message. An inverter link declared at 115200 could run at the 9600 of a BMS package
  on the same UART.
- **The default hid mistakes.** The UART file carried a fixed `115200`, which some packages only
  worked with because the value happened to suit them.
- **The WK2168 needed duplicate packages.** An expander channel cannot be extended like a native
  UART, so several packages had an `_expander` twin.

CAN had the same two-step layout, with the bit rate set per controller rather than per bus.

## UART

The package imports the UART named by its `*_uart_id` var. For example, a Junctek shunt:

```yaml
  shunt1: !include
    file: packages/shunt/shunt_combine_Junctek_KHF_UART.yaml
    vars:
      shunt_id: '1'
      shunt_name: 'Shunt 1'
      shunt_uart_id: 'uart_esp_1'
      shunt_uart_baud_rate: '115200'   # optional, this is the default
```

### UART ids

| Id | Interface | RX buffer | `uart_flow_control_pin` |
| --- | --- | --- | --- |
| `uart_esp_1` to `uart_esp_3` | Native ESP32 UART | 512 | supported |
| `uart_1` to `uart_6` | RPi Pico | 256 | ignored |
| `uart_spi_0` to `uart_spi_7` | WK2168 on SPI | — | ignored |
| `uart_i2c_0` to `uart_i2c_7` | WK2168 on I2C | — | ignored |

On a WK2168, channels `0` to `3` are on bridge 0 and `4` to `7` on bridge 1, like the PVbrain2
connectors.

### Baud rate keys

Each package keeps its own key. When it has a usual speed, the key is optional and that speed is
the default. When the speed depends on your installation, the key is required and validation
fails without it.

| Package | Key | Default |
| --- | --- | --- |
| RS485 link to the inverter (`yambms_rs485.yaml`) | `rs485_uart_baud_rate` | 9600 |
| Modbus bus (`board_options_itf_modbus.yaml`) | `modbus_baud_rate` | 19200 |
| JBD UART | `bms_uart_baud_rate` | 9600 |
| JK UART | `bms_uart_baud_rate` | 115200 |
| JK RS485 DISPLAY | `bms_uart_baud_rate` | 2400 |
| JK RS485 sniffer | `sniffer_uart_baud_rate` | 115200 |
| Ecoworthy | `ecoworthy_modbus_baud_rate` | 9600 |
| PACE | `pace_modbus_baud_rate` | required |
| EG4 LL-V2 | `eg4_modbus_baud_rate` | required |
| Seplos V1/V2 | `seplos_modbus_baud_rate` | required |
| Seplos V3 sniffer | `seplos_baud_rate` | required |
| BASEN | `basen_uart_baud_rate` | required |
| Junctek KHF | `shunt_uart_baud_rate` | 115200 |
| Victron SmartShunt (UART) | `shunt_uart_baud_rate` | 19200 |

`bms_uart_baud_rate`, `sniffer_uart_baud_rate` and `shunt_uart_baud_rate` are new: these packages
used to rely on the fixed value of the UART file.

### Rules

- **One package per UART.** Two packages on the same UART fail with `ID uart_esp_1 redefined`.
  Sharing a UART at two speeds has no valid meaning, so this is deliberate.
- **Do not set `uart_baud_rate` yourself.** It is internal to the UART file. Declared in a root
  `substitutions:` block, it would override every package of the node, defaults included.
- **A device outside YamBMS** that needs a UART includes the UART file itself and passes
  `uart_baud_rate` in its `vars:`.

### Flow control

If your RS485 transceiver needs a flow control pin, add it to the `vars:` of the package that uses
that UART:

```yaml
      bms_uart_id: 'uart_esp_1'
      uart_flow_control_pin: ${talk_pin}
```

It replaces the `board_options_itf_uart_flow_control.yaml` include, and only works on a native
ESP32 UART. It is ignored without a message on a WK2168 channel and on the RPi Pico, so the
transceivers on those must handle the direction automatically. The `_talk_pin` packages stay
available for that case, but the examples no longer show them.

### WK2168

Include the bridge first, in the *Board Options* section:

```yaml
  wk2168_spi: !include packages/board/board_options_itf_wk2168_spi.yaml
  # wk2168_i2c: !include packages/board/board_options_itf_wk2168_i2c.yaml
```

Then use `uart_spi_N` or `uart_i2c_N` like any other UART id. The PVbrain2 files, the
`uartN_baudrate` substitutions and `uart_hub_bus` are removed. Write the id directly, for instance
`uart_spi_3`: an id built from a substitution, such as `uart_${uart_hub_bus}_3`, cannot be read
when the file to include is resolved.

## Modbus

`board_options_itf_modbus.yaml` imports its UART from `modbus_uart_id`, and works the same way on
a native UART and on a WK2168 channel. `board_options_itf_modbus_expander.yaml` is removed.

```yaml
  modbus: !include
    file: packages/board/board_options_itf_modbus.yaml
    vars:
      modbus_role: 'client'            # client / server
      modbus_uart_id: 'uart_esp_1'
      modbus_baud_rate: '9600'         # optional, default 19200
```

`modbus_baud_rate` is the one key that can also be set in the root `substitutions:` block. This is
how [yambms_config.yaml](../../../yambms_config.yaml) shares it between the nodes of a multi-node
setup. A node with two Modbus buses at different speeds sets it in the `vars:` of each bus.

## CAN

`yambms_canbus.yaml` imports its CAN node itself. The new `canbus_platform` var selects the
controller, and `canbus_node_id` keeps its role name:

```yaml
  canbus1: !include
    file: packages/yambms/yambms_canbus.yaml
    vars:
      canbus_id: '1'                      # Must be a number
      canbus_name: 'CANBUS 1'
      canbus_status_led_id: 'esp_light'
      canbus_link_timer_enabled: 'true'
      canbus_link_timer: '10s'            # min 6s with Deye
      # CAN setup
      canbus_platform: 'esp32_can'        # esp32_can / mcp2515
      canbus_node_id: 'canbus_inverter_1' # CAN bus node to which your inverter is connected
      canbus_bitrate: '500kbps'           # Default : 500kbps
```

| `canbus_platform` | Controller |
| --- | --- |
| `esp32_can` | CAN controller of the ESP32 with a TJA105x, SN65HVD230 or M5Stack CAN transceiver, on the TX/RX 4 pins of your board |
| `mcp2515` | MCP2515 module on the SPI pins of your board |
| `external` | Node already declared elsewhere: by the espBerry board, or by another package |

`canbus_platform` has **no default**. A wrong controller would be a valid configuration on the
wrong pins, so a missing key fails validation instead.

### CAN keys

| Key | Default | Replaces |
| --- | --- | --- |
| `canbus_bitrate` | `500kbps` | `esp32_canbus_bitrate`, `mcp2515_canbus_bitrate` |
| `esp32_canbus_id` | `1` | — |
| `mcp2515_canbus_id` | `2` | — |
| `mcp2515_clock` | `8MHz` (many boards use `16MHz`) | — |
| `mcp2515_spi_id` | `mcp2515_spi_bus` | — |

The bit rate is compiled into the firmware, while the `Protocol` select changes at runtime. A
protocol that does not run at 500 kbps therefore needs `canbus_bitrate` set in your YAML as well:
selecting it is not enough.

### Deye BMS on CAN

The Deye `top` package declares the BMS node, so it gets the same two keys. The `module` packages
do not change.

```yaml
  deye_top: !include
    file: packages/bms/bms_sensors_DEYE_CAN_top_full.yaml
    vars:
      # CAN BUS ID
      canbus_id: 'canbus_bms_1'
      canbus_platform: 'mcp2515'  # esp32_can / mcp2515
      canbus_bitrate: '500kbps'   # Default : 500kbps
      deye_name: 'DEYE-Top 1'
      deye_id: '1'
```

In the Deye packages, `canbus_id` is the node id, not a number as in `yambms_canbus.yaml`.

### Several CAN links

- **Two links on two nodes:** one link on `esp32_can`, the other on `mcp2515`, each with its own
  `canbus_node_id`.
- **Two links on the same node:** the second link uses `canbus_platform: 'external'` with the same
  `canbus_node_id`. Its `canbus_bitrate` has no effect, the bit rate is the one of the first link.
- **Two MCP2515:** not possible with `board_options_itf_canbus_mcp2515.yaml`, which declares its
  own SPI bus and fails with `ID mcp2515_spi_bus redefined` when used twice. A board with two
  MCP2515 declares them itself, like the espBerry, and its links use `external` with
  `canbus_node1` and `canbus_node2`.

## What was removed

| Removed | Replaced by |
| --- | --- |
| `board_options_itf_uart_*.yaml` includes in your YAML | the `*_uart_id` var of the package |
| `UART flow control` block | `uart_flow_control_pin` |
| `board_options_itf_canbus_*.yaml` includes in your YAML | `canbus_platform` |
| `esp32_canbus_bitrate`, `mcp2515_canbus_bitrate` | `canbus_bitrate` |
| `board_options_itf_pvbrain2_wk2168_spi.yaml`, `..._i2c.yaml` | `board_options_itf_wk2168_spi.yaml`, `..._i2c.yaml` |
| `uartN_baudrate`, `uart_hub_bus` | the baud rate key of each package, `uart_spi_N` |
| `board_options_itf_modbus_expander.yaml` | `board_options_itf_modbus.yaml` |
| `shunt_combine_Victron_SmartShunt_UART_expander.yaml` | `shunt_combine_Victron_SmartShunt_UART.yaml` |

## If validation fails

| Error | Cause |
| --- | --- |
| `Expected integer, but cannot parse ${uart_baud_rate}` | A UART include is still in your YAML. |
| `Expected integer, but cannot parse ${pace_modbus_baud_rate}` | A baud rate key marked *required* above is missing (here PACE). |
| `Bit rate ${CANBUS_BIT_RATE} is not supported` | A CAN include is still in your YAML. |
| `ID uart_esp_1 redefined` | Two packages use the same UART. |
| `ID canbus_inverter_1 redefined` | Two links declare the same node: set `external` on the second one. |
| `ID mcp2515_spi_bus redefined` | Two links use `mcp2515`. |
| `Cannot load include with unresolved substitutions` | `canbus_platform` is missing. |

## ESPHome version

The optional `uart_flow_control_pin` relies on the `condition:` key of `!include`, which ESPHome
2026.8.0 ignores. YamBMS 1.8.1 therefore requires ESPHome **2026.10.0**, and 1.8.2 raises it to
**2026.11.0** for other reasons.

## More information

- [Upgrade to YamBMS 1.8.1](Changelog_upgrade_to_YamBMS_1.8.1.md) — step-by-step update of your YAML.
- [Changelog](Changelog.md)
- [YamBMS LP YAML](../YamBMS_LP_YAML.md) and [YamBMS RP YAML](../YamBMS_RP_YAML.md) — the CAN and RS485 blocks.
- [Design decisions](../dev/Design_decisions.md) — the reasoning behind each rule, for contributors.
