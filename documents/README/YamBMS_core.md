# YamBMS core: how the devices are combined

[![Badge License: GPLv3](https://img.shields.io/badge/License-GPLv3-brightgreen.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Badge Version](https://img.shields.io/github/v/release/Sleeper85/esphome-yambms?include_prereleases&color=yellow&logo=DocuSign&logoColor=white)](https://github.com/Sleeper85/esphome-yambms/releases/latest)
![GitHub stars](https://img.shields.io/github/stars/Sleeper85/esphome-yambms)
![GitHub forks](https://img.shields.io/github/forks/Sleeper85/esphome-yambms)
![GitHub watchers](https://img.shields.io/github/watchers/Sleeper85/esphome-yambms)

YamBMS turns several BMS, and optionally one or more shunts, into **one virtual battery** for the
inverter. This page explains how that happens, from the BMS package to the values sent on CAN or
RS485.

The work is split into three steps, all driven by the same `yambms_update_interval` (`1s` by
default):

| Step | File | What it does | When |
|---|---|---|---|
| **STEP 1** | `packages/bms/bms_combine.yaml`, `packages/shunt/shunt_combine.yaml` | Each device checks its own values and adds them to shared totals | Once per round, on the device's turn |
| **STEP 2** | `packages/yambms/yambms_core.yaml` | Turns the totals into the YamBMS sensors, then resets them | Once per round, after the last device |
| **STEP 3** | `packages/yambms/yambms_core.yaml` | Charging logic, instructions and requested values (CVL, DVL, CCL, DCL) | Every interval |

```mermaid
flowchart LR
    B1[BMS 1] --> B2[BMS 2] --> Bn[BMS n] --> S1[Shunt 1] --> Sn[Shunt n]
    Sn --> S2[STEP 2<br/>publish YamBMS sensors<br/>reset totals and turns]
    S2 --> S3[STEP 3<br/>charging logic<br/>requested values]
    S3 --> INV[CAN / RS485<br/>only if initialized]
```

For the reasons behind some of the choices described here, see
[Design_decisions.md](dev/Design_decisions.md). For the charging logic itself, see
[Charging_logic.md](Charging_logic.md).

## The shared counters

There is no central loop that reads the BMS one after the other. Every BMS package instance runs
its own interval lambda, and the instances take turns through a few globals declared in
`yambms_core.yaml`:

| Global | Initial value | Meaning |
|---|---|---|
| `var_bms_counter` | `0` | Number of **declared** BMS. Each `bms_combine.yaml` adds 1 in its `on_boot` (priority 600). |
| `var_to_combine_bms_number` | `1` | The `bms_id` whose **turn** it is. |
| `var_to_combine_bms_counter` | `0` | Number of BMS **currently combined**. |
| `var_shunt_counter`, `var_to_combine_shunt_number`, `var_to_combine_shunt_counter` | `0`, `1`, `0` | The same three, for the shunts. |

A BMS only acts when `var_to_combine_bms_number` equals its own `bms_id`, and it always ends its
turn by incrementing that number, whether it was combined or not. So the turn moves from BMS 1 to
BMS 2, and so on, until it goes one past the last declared BMS.

This is why `bms_id` and `shunt_id` **must start at 1 and be contiguous**. With a gap, no device
answers to the missing id, the turn never moves again, and STEP 2 never runs. See
[Combiner stall detector](#combiner-stall-detector).

## STEP 1: combining a BMS (`bms_combine.yaml`)

On its turn, each BMS goes through three stages.

### 1. Can it be combined?

The BMS is combined only if **every value the combiner reads is real**. The condition is evaluated
once per round and published to the `Can be combined` binary sensor of the BMS:

- `online_status` is known and `true`;
- `charging_allowed`, `discharging_allowed` and `equalizing` are known;
- `total_voltage`, `battery_capacity`, `cell_ovp` and `cell_uvp` are `> 0`;
- `max_charge_current` and `max_discharge_current` are `>= 0` (a BMS may announce a 0 A limit);
- all the other values are not `NaN`: current, power, SoC, SoH, remaining capacity, cycles,
  min/max cell voltage and cell number, min/max temperature and sensor number, balance trigger
  voltage, errors bitmask.

A single missing value keeps the BMS out of the combination. It is deliberate: one `NaN` in the
totals would corrupt the values sent to the inverter.

> [!NOTE]
> For a sensor, ESPHome's `has_state()` stays true after a `NaN` was published, so the sensors
> are tested with `isnan()` or a comparison. Binary sensors use `has_state()`, as a `bool` cannot
> be `NaN`.

### 2. Combined: add this BMS to the totals

**Installed capacity.** `var_total_installed_battery_capacity` is not reset every round. Each BMS
remembers the capacity it last contributed and only applies the difference. A capacity change is
therefore followed without a reboot, and a BMS that goes offline keeps its share: this value is the
*installed* capacity, not the online one.

**Once, on the transition.** The first time the BMS is combined (`bms${bms_id}_combined` is
false), `var_to_combine_bms_counter` is incremented and the flag is set.

**Every round.** The BMS adds its values to the shared totals:

| Total | How it is built |
|---|---|
| Online bitmask | Bit `bms_id - 1` is set. The *seen online* bitmask keeps it forever (used by the shunts). |
| Errors bitmask | ORed with the BMS bitmask when it is not 0, and the BMS is counted as in error. |
| Charging allowed | If the BMS allows charging: counted, and its `max_charge_current` is added. Otherwise it is counted as blocking charge. |
| Discharging allowed | Same, with `max_discharge_current`. |
| Voltage, current, power | Summed. |
| Capacity, remaining capacity | Summed. |
| SoH, cycles | Summed (averaged in STEP 2). |
| Equalizing | Counted if the BMS is equalizing. |
| Balance trigger voltage | Highest value kept. |
| Min cell voltage, max cell voltage | Lowest and highest kept, with the cell number. |
| Cell OVP / UVP | Lowest OVP and highest UVP kept, the safest values of the bank. |
| Min / max temperature | Lowest and highest kept, with the sensor number. |

The cell number is offset by `bms_id × 100`: cell 8 of BMS 1 is reported as `108`, cell 3 of BMS 2
as `203`.

The SoC of each BMS is not summed. STEP 2 computes the bank SoC from the capacities.

### 3. Not combined: uncombine once

If the BMS cannot be combined but was combined before, it is removed once:
`var_to_combine_bms_counter` is decremented, the flag is cleared and its bit is removed from the
online bitmask. On the following rounds nothing more happens, the BMS simply contributes nothing.

Finally, whatever the result, `var_to_combine_bms_number` is incremented to hand the turn to the
next BMS.

## STEP 1: combining a shunt (`shunt_combine.yaml`)

A shunt follows the same scheme with its own counters. It is combined if:

- its `Combine enabled` switch is on;
- `online_status` is known and `true`;
- `voltage > 0`, and `current`, `power` and `soc` are not `NaN`.

When at least one shunt is combined, `var_shunt_use` is set and the shunt values **replace** the
BMS values for voltage, current, power and SoC. It is reset when the last shunt is uncombined.

### BMS mapped to a shunt

`bms_ids` lists the BMS measured by the shunt. If one of them goes offline, the shunt no longer
measures the whole bank: the shunt turns its own `Combine enabled` switch off, and the `State`
diagnostic entity shows which BMS caused it. The shunt is then uncombined on its next turn.

- A BMS that has never been seen online since boot is ignored, so a BMS that is not installed
  does not block the shunt.
- Re-enabling is manual: the switch stays off when the BMS comes back, because the SoC of the
  shunt must be trusted again first.

## Combiner stall detector

At the start of every interval, `yambms_core.yaml` checks that each chain has gone past its last
declared device. If a chain stays incomplete for 5 consecutive intervals, it is stalled, almost
always because of a gap in the `bms_id` or `shunt_id` numbering. The `Combiner Stall`
diagnostic entity then names the id where the chain stopped. It goes back to `OK` once the chain
completes again.

## STEP 2: building the virtual battery (`yambms_core.yaml`)

STEP 2 runs when **every declared device has had its turn**, that is when both turn numbers have
gone one past their device count:

```text
var_to_combine_bms_number + var_to_combine_shunt_number == var_bms_counter + var_shunt_counter + 2
```

With the packages included in ascending id order, all the devices take their turn in the same
interval and a round lasts one interval. In another order the round still completes, over several
intervals.

### No BMS combined

If `var_to_combine_bms_counter` is `0`, `var_initialized` and the CCL/DCL init flags are cleared:
YamBMS has to initialize again before anything is sent to the inverter.

### Errors

- **Alarm**: the errors bitmask is published only if **all declared BMS** are in error. As long as
  one BMS is healthy, the alarm is `0`.
- **Warning**: the bitmask of all BMS in error, always published.
- The number of BMS in error is published too.

### YamBMS sensors

Every value starts at `NaN`. It is computed only if at least one BMS is combined, so with no BMS
combined, STEP 2 publishes `NaN` everywhere.

| Sensor | Without shunt | With shunt |
|---|---|---|
| Voltage | Mean of the combined BMS | Mean of the combined shunts |
| Current, power | Sum of the BMS | Sum of the shunts |
| Charging / discharging power | From the sign of the power | Same |
| SoC | Total remaining capacity / total capacity | Mean of the shunts |
| Remaining capacity | Sum of the BMS | Capacity × shunt SoC |
| SoH, cycles | Mean of the combined BMS | Same |
| Capacity | Sum of the combined BMS | Same |
| Cell voltages, OVP / UVP, temperatures, balance trigger | Min / max from STEP 1 | Same |
| Delta cell voltage | Max cell − min cell | Same |

The SoC is capped at **98 %** until a real end of charge has been reached (`var_eoc`). Some
inverters stop charging when they see 100 %.

**Max charge current** is the lowest of:

- the `Max requested charge current` slider;
- the sum of `max_charge_current` of the BMS allowing charge, **× 0.9** (10 % margin under the
  BMS protection);
- the capacity × `Max charge C-Rate` (0.5C by default).

**Max discharge current** is built the same way with the discharge values.

### States and counts

- **Equalizing**: true if at least one combined BMS is equalizing.
- **Charging allowed**: the `Charging` switch is on **and** at least one combined BMS allows
  charging.
- **Discharging allowed**: same with the `Discharging` switch.
- **BMS count**, **BMS combined**, **BMS blocking charge / discharge**, **Shunt count**,
  **Shunt combined**.

### Reset

All the per-round totals are reset: sums to `0`, minimums to a high value (5 V, 100 °C) and
maximums to a low value (0 V, −100 °C), so that the first BMS of the next round always replaces
them. The installed capacity is **not** reset (see STEP 1).

Then both turn numbers go back to `1`, and a new round starts.

## STEP 3: logic and requested values (`yambms_core.yaml`)

STEP 3 runs on every interval, not only after STEP 2.

### Guard

STEP 3 is entered only while **at least one BMS is combined** and every value it reads is real:
voltage, current, power, SoC, SoH, capacity, max cell voltage, max charge/discharge current, OVP,
UVP, cell count, equalizing, charging and discharging allowed. The checks follow the same rules as
`Can be combined`.

The guard reads the live `var_to_combine_bms_counter`, not the `BMS combined` sensor, which STEP 2
publishes only once per round. So when the last BMS drops, STEP 3 stops on the very next interval,
even before STEP 2 has published `NaN`.

### Inside STEP 3

1. **Charging logic**: updates `Charging Status` (`Init`, `Wait`, `Bulk`, `Cut-Off`, `EOC`,
   `Float`...). See [Charging_logic.md](Charging_logic.md).
2. **Charging instruction**: `Bulk` for `Bulk`, `Cut-Off` and `Balancing`, `Float` for `Float`,
   `Stop` for `Init`, `Wait` and `EOC`. A `Bulk` instruction also clears `var_eoc`, so the SoC is
   capped at 98 % again.
3. **Discharging instruction**: on if discharging is allowed and the voltage is above the
   requested discharge voltage.
4. **Requested force charge**: with the switch on, turns on at `Start SoC` and off at `Stop SoC`,
   with a hysteresis in between.
5. **Requested charge voltage (CVL)**: bulk, float or nominal voltage depending on the
   instruction, plus the charger offset and the Auto CVL, Auto Float and custom corrections.
6. **Requested discharge voltage (DVL)**: `(UVP + 0.2 V) × cell count`.
7. **Requested charge current (CCL)** and **discharge current (DCL)**, see below.
8. **Initialized?** See below.

### CCL and DCL: the auto functions chain

Each auto function (Auto CCL, current taper, SoC limit, EOC, temperature, Auto DCL) registers
itself at boot by incrementing `var_auto_ccl_functions_count` or `var_auto_dcl_functions_count`.
They then run in turn, driven by `var_charge_current_step` / `var_discharge_current_step`, each one
writing its own correction (a value `<= 0`) and advancing the step.

When the step has gone past the last function, STEP 3:

- takes the lowest correction of all functions;
- adds it to the max charge (or discharge) current from STEP 2;
- divides the result by the number of declared inverter links;
- publishes the CCL (or DCL), never below `0`, and `0` when the instruction is `Stop` or
  discharging is not allowed;
- updates the derating reason, and resets the step to `1`.

So the CCL and DCL are published only after every auto function has given its correction.

### Initialized: when the inverter receives data

At the end of STEP 3, `var_initialized` becomes `true` only if:

- the charge status is no longer `Init`;
- the min and max temperatures are real (not the reset values of STEP 2);
- CVL and DVL are `> 0`;
- a CCL and a DCL have been published at least once.

Otherwise it is `false`. **The inverter links send nothing while `var_initialized` is false**:
CAN sends no frame, PYLON RS485 publishes `NaN` to its proxies, Voltronic LIB moves its Modbus
address so that it does not answer.

### No BMS combined: the logic is suspended

When the guard fails (boot, reboot, OTA update, RS485 or BLE dropout):

- `Charging Status` keeps its value: a battery in `Float` or `EOC` is not sent back to `Bulk` when
  the BMS returns;
- `Charging instruction` is `Stop`, `Discharging instruction` is off, CVL, DVL, CCL and DCL are
  `NaN`, so that Home Assistant does not show stale values;
- `var_initialized` is `false`, the inverter links stop.

When a BMS is combined again, STEP 3 resumes from the kept status and initializes again.

## Summary of a round

With 2 BMS and 1 shunt, at each interval:

1. **BMS 1** checks its values, adds them to the totals, hands the turn to BMS 2.
2. **BMS 2** does the same, hands the turn on (number = 3).
3. **Shunt 1** checks its mapped BMS and its values, adds them, hands the turn on (number = 2).
4. **STEP 2** sees `3 + 2 == 2 + 1 + 2`, publishes the YamBMS sensors, resets the totals and the
   turns.
5. **STEP 3** runs the charging logic on these values and, once initialized, the CAN or RS485 link
   sends them to the inverter.
