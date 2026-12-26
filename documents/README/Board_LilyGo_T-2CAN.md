# YamBMS - LilyGo T-2CAN

[![Badge License: GPLv3](https://img.shields.io/badge/License-GPLv3-brightgreen.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Badge Version](https://img.shields.io/github/v/release/Sleeper85/esphome-yambms?include_prereleases&color=yellow&logo=DocuSign&logoColor=white)](https://github.com/Sleeper85/esphome-yambms/releases/latest)
![GitHub stars](https://img.shields.io/github/stars/Sleeper85/esphome-yambms)
![GitHub forks](https://img.shields.io/github/forks/Sleeper85/esphome-yambms)
![GitHub watchers](https://img.shields.io/github/watchers/Sleeper85/esphome-yambms)
## Overview

The LilyGo T-2CAN is an ESP32-S3 board (ESP32-S3-WROOM-1U, 16MB Flash, 8MB octal PSRAM) with **two CAN ports** and no RS485 port, powered from 12-24V on its screw terminal. It drives **two inverters** from one YamBMS node : CAN 1 is the ESP32-S3's own TWAI controller, CAN 2 an MCP2515 on SPI.

As it has no RS485 port, the BMS are read **over the network**, through an RS485-to-Ethernet gateway, with ESPHome's [`tcp_uart`](https://esphome.io/components/uart/tcp_uart/) (ESPHome 2026.11+). Each RS485 bus (one per BMS model) goes to its own gateway port.

| Interface | GPIO | Notes |
|-----------|------|-------|
| CAN 1 (`esp32_can`) | TX 7, RX 6 | native TWAI |
| CAN 2 (`mcp2515`) | SCK 12, MOSI 11, MISO 13, CS 10, **RST 9**, INT 8 | 16 MHz crystal ; INT is not used |
| QWIIC | 1, 2, 43 (TX), 44 (RX) | used by the W5500 module (`board_network: 'W5500'`) |
| Logs | USB-C | `USB_SERIAL_JTAG` |

> [!IMPORTANT]
> The MCP2515 reset line (GPIO9) has no pull-up. The board package drives it high in an `on_boot` at priority `1000`, before the CAN hardware sets up. Left floating, the chip stays in reset : CAN 2 sends nothing, and ESPHome still reports no error.

## Board package

`board_ESP32-S3_LilyGo-T-2CAN.yaml` connects over WiFi by default. For wired Ethernet, with a W5500 module on the QWIIC connectors, set `board_network` in the `vars:` of the board :

```YAML
      - path: 'packages/board/board_ESP32-S3_LilyGo-T-2CAN.yaml'
        vars:
          board_network: 'W5500' # 'wifi' (default) or 'W5500'
```

| W5500 | T-2CAN |
|-------|--------|
| SCLK | IO1 |
| MOSI | IO2 |
| MISO | RX (GPIO44) |
| SCS | TX (GPIO43) |
| 3.3V, GND | QWIIC 3V3, GND |

INT and RST stay unconnected, the driver polls the chip.

## Two inverters

```YAML
      - path: 'packages/yambms/yambms_canbus.yaml'
        vars:
          canbus_id: '1'
          canbus_name: 'CANBUS 1'
          canbus_node_id: 'canbus_inverter_1'
          canbus_platform: 'esp32_can'
      - path: 'packages/yambms/yambms_canbus.yaml'
        vars:
          canbus_id: '2'
          canbus_name: 'CANBUS 2'
          canbus_node_id: 'canbus_inverter_2'
          canbus_platform: 'mcp2515' # the board package sets mcp2515_clock to 16MHz
```

## BMS through an RS485-to-Ethernet gateway

Declare one `tcp_uart` per gateway port, then the BMS hub on it, and pass the hub id to the BMS packages :

```YAML
tcp_uart:
  - id: uart_jk
    host: 192.168.1.50   # the gateway
    port: 4005           # its port wired to the JK-PB RS485-1 bus
    baud_rate: 115200

modbus:
  - id: modbus_jk
    uart_id: uart_jk
    role: client
    send_wait_time: 500ms
    turnaround_time: 50ms
```

- **JK-PB** : the Modbus controller package, see [BMS_JK-PB.md](BMS_JK-PB.md#modbus-controller-read-read-only)
- **EG4 LL-V2** : `eg4_modbus` with `uart_id` on a `tcp_uart`, `framing: rtu` for a transparent gateway port or `framing: modbus_tcp` for a Modbus TCP port ; with no pack at DIP ID 1, `poll_block: single` on each `eg4_bms`
- **Ecoworthy** : `ecoworthy_modbus` with `uart_id` on a `tcp_uart` (raw port, 9600)

A gateway port that answers one client at a time is enough for one YamBMS node. If several clients read the same bus, use the gateway's Modbus mode, which takes turns between them.

## Flashing

Flash the first time over USB-C, then over the network (OTA). A USB upload writes the factory image from `0x0` and erases the stored settings, such as the CAN protocol selects.

## Links

- [LilyGo T-2CAN](https://lilygo.cc/products/t-2can)
- [Xinyuan-LilyGO/T-2Can](https://github.com/Xinyuan-LilyGO/T-2Can)
