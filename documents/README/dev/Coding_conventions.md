# Coding conventions

Conventions actually in use across the repository. Follow them when adding a package or editing
an existing one — the safest approach is always to copy a comparable existing file and adapt it.

## Language

Code comments and documentation are written in **English**.

## File naming

Files under `packages/<domain>/` follow this grammar:

```
<domain>_<layer>_<Brand>_<Interface>_<variant>.yaml
```

For example: `bms_combine_JK_RS485_Modbus_bms_full.yaml`.

The `_full` / `_standard` / `_minimal` / `_secondary` variants control **how many entities are
exposed**, not the logic itself.

When one package covers several models of a brand, the model is a var, not a file. A fragment
holding the entities of one model is named after the file that imports it, followed by the model:
`bms_sensors_JK_RS485_Modbus_bms_minimal_PB.yaml` is imported by
`bms_sensors_JK_RS485_Modbus_bms_minimal.yaml` when `bms_jk_model` is `PB`. See
[Design_decisions.md](Design_decisions.md) for the reasons.

## File header

Every package YAML starts with the same header block:

```yaml
# Updated : yyyy.mm.dd
# Version : x.y.z
# GitHub  : https://github.com/Sleeper85/esphome-yambms
```

followed by the GPLv3 notice. Reproduce it in any new package.

## Instance substitutions

`${xxx_id}` substitutions are numeric identifiers. For BMS units (`bms_id`) they **must start at
`1` and be contiguous**. This is a functional constraint, not a style rule, and the consequence of
getting it wrong is severe: the combiner pipeline advances a shared counter from one instance to
the next, so a gap in the numbering stalls that counter and the whole aggregation deadlocks
silently — no combined values, no setpoints sent to the inverter. The identifier is also used as
a bitmask index, for instance `1 << (${bms_id} - 1)` in `bms_combine.yaml`.

See [Design_decisions.md](Design_decisions.md) for how the pipeline works.

## Include order

Include the BMS and Shunt packages in ascending `${xxx_id}` order in your main YAML. The combiner
processes instances in the order their lambdas run, so ascending order completes one aggregation
round per interval; an out-of-order include still converges but spreads the round over several
intervals.

## UART declaration

A package that needs a UART imports it itself, from its `*_uart_id` var, and exposes the baud rate
under its own key. `uart_baud_rate` is the internal parameter of the UART file: never a key of a
package.

```yaml
packages:
  shunt_uart: !include
    file: ../board/board_options_itf_${shunt_uart_id}.yaml
    vars:
      uart_baud_rate: ${shunt_uart_baud_rate | default(115200)}
```

Use `| default(...)` when the device has a usual speed, and leave it out when the speed depends on
the installation. Never put a fixed value there, nor the default in `substitutions:`. See
[Design_decisions.md](Design_decisions.md) for the reasons.

## CAN declaration

A package that needs a CAN node imports it itself, from its `canbus_platform` var, and exposes the
bit rate as `canbus_bitrate`. `canbus_bit_rate` is the internal parameter of the CAN file: never a
key of a package.

```yaml
packages:
  canbus_node: !include
    file: ../board/board_options_itf_canbus_${canbus_platform}.yaml
    vars:
      canbus_bit_rate: ${canbus_bitrate | default('500kbps')}
```

`canbus_platform` has no default, and the id of the node stays free in `canbus_node_id`. See
[Design_decisions.md](Design_decisions.md) for the reasons.

## SPI bus

| Id or pins | Bus | Declared by |
|---|---|---|
| `board_spi_bus` | pre-wired on the board, with its soldered devices | the board file |
| `spi_bus`, from `spi_clk_pin`, `spi_mosi_pin`, `spi_miso_pin` | the general bus, for an external MCP2515 or other devices | `board_options_itf_bus_spi.yaml` |
| `<device>_spi_clk_pin`... | a bus of one external module | the module's package |

A device on `board_spi_bus` joins it by id and only brings its own pins, such as its CS:

```yaml
    vars:
      w5500_cs_pin: '10'          # on board_spi_bus, the default of w5500_spi_id
```

A bus of one module is prefixed with that module: `w5500_spi_clk_pin`, `wk2168_spi_clk`. See
[Design_decisions.md](Design_decisions.md) for the reasons.

## Entity IDs

Entity IDs follow `<domain>${xxx_id}_<name>`:

```
bms${bms_id}_total_voltage
yambms${yambms_id}_var_bms_online_bitmask
```

Globals used by the YamBMS engine's internal logic are prefixed `yambms${yambms_id}_var_*`.

## Sub-devices

Every entity carries a `device_id:` that attaches it to the matching ESPHome `sub_device`, so that
each BMS, Shunt, Balancer and YamBMS instance appears as its own device in Home Assistant. Always
fill it in — copy an existing package to get it right.

Since ESPHome 2026.11, every entry under `esphome: devices:` requires a `relation:`. Use `via`
for all of them, including the board, the YamBMS instance and the inverter links: it is the value
the API assumed before the key existed, so Home Assistant shows the devices exactly as it did.

## Section comments

Large files (`yambms_core.yaml`, `bms_combine.yaml`, the `YamBMS_LP_*` root YAML) are structured
with ASCII box comments:

```yaml
# +----------------------------------------+
# | Section title                          |
# +----------------------------------------+
```

## Boot sequencing

Startup ordering relies on `on_boot` priorities. For example, `priority: 600` initialises the BMS
combiner in `bms_combine.yaml`, and `priority: 550` is documented as running right after it in
`yambms_custom.yaml`. If you add an `on_boot` block, respect the existing ordering rather than
picking an arbitrary priority.

## Validating a change

Validate a YAML with:

```bash
esphome config <file>.yaml    # validation only
esphome compile <file>.yaml   # full compilation
```

See [Installation_procedure.md](../Installation_procedure.md).

A change to a function or to the behaviour of YamBMS is then checked with the DEMO simulator,
before it is tested on hardware:

```bash
esphome compile YamBMS_LP_Simulator.yaml
.esphome/build/yambms-simulator/.pioenvs/yambms-simulator/program > run.log
python3 tools/simulator_check.py run.log
```

See [Simulator.md](Simulator.md): what it covers, how to pick the scenarios, how to read the
result.
