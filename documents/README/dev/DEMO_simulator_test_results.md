# DEMO simulator test results

Behaviour of YamBMS 1.8.3 in each situation of the DEMO simulator, recorded as the reference
for the next versions. The changes planned for issues #365, #374, #375 and #377 are checked
against it: the same scenarios, run on the new version, are compared with the results below.

To compare a version, run the same sequence with the same settings, then compare the status
timeline and the values of each scenario with the tables below. Times are given from the start
of each scenario (`mm:ss`, real time). Two runs of the same code can differ by a few seconds:
compare the behaviour, not the exact second.

The run is checked by [simulator_check.py](../../../tools/simulator_check.py), see
[Simulator.md](Simulator.md). The reference run below passes all its checks, and finds every
known defect listed under [Defects observed in 1.8.3](#defects-observed-in-183).

## How this page is updated

This page describes the last released version. It is rewritten at the reference run of each
release, and only then:

- **During development**, a change is run with the simulator and compared with this page, which
  does not change. A fix sets its defect to `False` in `EXPECTED_DEFECTS` of
  `simulator_check.py`, in the same commit.
- **At the reference run of a release**, the versions, the results of each scenario and the
  scenarios added since are updated. A defect fixed in that release moves to
  [Fixed defects](#fixed-defects), with its version. A new defect found with the simulator is
  added, with its detector in `simulator_check.py`.
- **A change to the simulator itself** (a model, a scenario) makes the results no longer
  comparable, even with no change to YamBMS: the reference run is done again. The versions of
  the simulator files, under [Test bench](#test-bench), show it.

The results of an earlier version are on its release tag, for example
`https://github.com/Sleeper85/esphome-yambms/blob/1.8.3/documents/README/dev/DEMO_simulator_test_results.md`.

## Test bench

| Item | Value |
|---|---|
| YamBMS | 1.8.3 |
| ESPHome | 2026.12.3 |
| Platform | ESPHome `host` (Linux), no CAN, no RS485, no update and telemetry service |
| Main YAML | [YamBMS_LP_Simulator.yaml](../../../YamBMS_LP_Simulator.yaml): the settings of `YamBMS_LP_DEMO.yaml`, 1 FAKE shunt and 3 DEMO BMS |
| Trace | one log line every 5 s: charge status, scenario, inverter, requests, BMS values |

The host build includes the YamBMS packages one by one instead of `yambms.yaml`:
`yambms_service.yaml` needs `http_request` (OpenSSL on host) and a network component. The rest
of the engine is the one compiled for the ESP32.

### DEMO simulator

| File | Version |
|---|---|
| [bms_demo_bank_simulation.yaml](../../../packages/bms/bms_demo_bank_simulation.yaml) | 1.0.0 |
| [bms_demo_battery_model.yaml](../../../packages/bms/bms_demo_battery_model.yaml) | 1.0.0 |
| [bms_combine_DEMO.yaml](../../../packages/bms/bms_combine_DEMO.yaml) | 1.1.4 |
| [bms_sensors_FAKE.yaml](../../../packages/bms/bms_sensors_FAKE.yaml) | 1.3.3 |
| [shunt_demo_simulation.yaml](../../../packages/shunt/shunt_demo_simulation.yaml) | 1.0.0 |
| [shunt_combine_FAKE.yaml](../../../packages/shunt/shunt_combine_FAKE.yaml) | 1.1.2 |
| [shunt_sensors_FAKE.yaml](../../../packages/shunt/shunt_sensors_FAKE.yaml) | 1.1.9 |
| [board_host.yaml](../../../packages/board/board_host.yaml) | 1.0.0 |

The simulator models each pack (open circuit voltage, internal resistance and polarization,
cell imbalance, top balancing, temperature, OVP and UVP), solves the packs in parallel, and
drives a simulated inverter that follows the CVL, CCL, DCL and discharge voltage requested by
YamBMS. A scenario sets the PV, the load, the ambient temperature and the starting SoC, and
injects a fault into one BMS or all of them.

### YamBMS settings

| Setting | Value |
|---|---|
| Chemistry, cells | LFP, 16S |
| Bulk / Float / Rebulk voltage | 55.2 V / 53.6 V / 52.8 V |
| Cut-Off timer / EOC timer | 180 s / 30 min |
| Max requested charge / discharge current | 300 A / 300 A |
| Temperature tables | those of `YamBMS_LP_DEMO.yaml` |
| Automatic Charge Voltage (Auto CVL) | off (default) |
| Automatic Charge Current (Auto CCL) | off (default) |
| Auto CCL Current Taper | off (default) |
| Automatic Discharge Current (Auto DCL) | off (default) |
| Automatic Float Voltage | Disabled (default) |
| Automatic EOC Current | off (default) |
| Automatic SoC Limit | off (default) |
| Temperature-based Current Limitation | on (default): it derates the CCL and DCL in the Cold and Hot scenarios |
| EOC Timer enabled | on (default) |
| Fake Equalizing | on, for the 3 BMS |

The preferences of the simulator are deleted before the run, so every switch and select starts
from its default, and `YamBMS_LP_Simulator.yaml` changes none of them.

### DEMO BMS

| | BMS 1 | BMS 2 | BMS 3 |
|---|---|---|---|
| Capacity / SoH | 280 Ah / 98 % | 280 Ah / 89 % | 280 Ah / 79 % |
| Min temperature (ambient) | 9.1 °C | 15.1 °C | 20.1 °C |
| Max charge / discharge current | 100 A / 100 A | 100 A / 100 A | 100 A / 100 A |
| Cell OVP / UVP / balance trigger | 3.650 / 2.800 / 0.010 V | same | same |

Pack model defaults: cell R0 0.5 mΩ, R1 0.3 mΩ (60 s), imbalance 0.3 % at the start of each
scenario, drift 0.02 %/h, balancer 2 A, stopping 5 mV below the balance trigger voltage. The
cells are measured and reported in whole millivolts, as a real BMS does.

### DEMO Simulator settings

| Setting | Value |
|---|---|
| Time scale | ×30, physics only: the YamBMS timers run in real time. Two scenarios run at ×1 |
| Day duration | 20 min real (10 min of day, 10 min of night) |
| PV peak / load | 12 kW / 3 kW, unless the scenario sets them |
| Scenario target | BMS 2 |

## Scenarios

The 14 scenarios run in sequence, for 122 min. Each one starts every pack at its own SoC. The
temperature of the packs is not reset: it follows the new ambient with its time constant, under
a minute at ×30, so the first seconds of `Hot` and `Imbalanced pack` are still derated by the
scenario before. The charge status of YamBMS is not reset either, which is why `BMS dropout in
Cut-Off` starts at the Rebulk SoC.

| Scenario | Duration | Start SoC | Setup | What is checked |
|---|---|---|---|---|
| Cloudy day | 8 min | 85 % | PV × cloud factor, changing every 20 s | No EOC while the clouds interrupt the charge |
| Deep discharge | 12 min | 95 % | No PV, 8 kW of load | Discharge voltage, DCL, cell UVP |
| Cold | 5 min | 50 % | Ambient -5 °C | CCL derating, then CCL 0 A |
| Hot | 6 min | 50 % | Ambient 56 °C | CCL and DCL derating |
| Imbalanced pack | 10 min | 85 % | BMS 2: 2.5 % of imbalance, balancer at 1/10 | Runner cell, OVP, Fake Equalizing |
| BMS dropout | 6 min | 95 % | BMS 2 offline 45 s every 4 min, from 1 min | Combination with 2 BMS, then 3 again |
| All BMS dropout | 6 min | 95 % | All BMS offline 30 s every 4 min, from 1 min | `No BMS link`, status kept |
| NaN value | 5 min | 85 % | BMS 2 max cell voltage NaN 30 s every 3 min, from 1 min | BMS 2 not combined while NaN |
| BMS CCL 0 A | 4 min | 85 % | BMS 2 max charge current 0 A | BMS 2 still combined, CCL reduced |
| Weak cell discharge | 8 min | 10 % | ×1. BMS 2: 10 % of imbalance. No PV, 6 kW for 40 s then 1 kW for 20 s | Issue #365 |
| Heavy load in Float | 12 min | 95 % | Sunny day until Float, then no PV and 15 kW for 30 s, then 1 kW | Issue #375 |
| Uneven parallel packs | 14 min | 60 % | BMS 2: 6 mΩ of branch resistance. 18 kW of PV, 1 kW of load, 16 kW for 40 s at night | Issue #377 |
| Uneven packs, end of charge | 16 min | 97 % | ×1. BMS 2: 6 mΩ of branch resistance. 12 kW of constant PV, 1 kW of load, cells balanced (0.05 %) | Issue #374 |
| BMS dropout in Cut-Off | 10 min | 85 % | 12 kW of constant PV, cells balanced (0.05 %). BMS 2 offline 60 s, from 150 s after the first Cut-Off | Cut-Off timer ending during a dropout |

Two scenarios run at a time scale of ×1: at ×30, the end of charge of a pack or the crossing of
a cell threshold lasts less than the YamBMS timers, and the defect cannot appear.

Besides the 5 s trace, two logs are written every second:

- the SoC of a BMS going to or from 0 %, after the 0 % correction of
  `bms_base_battery_soc.yaml`, the one the combiner reads;
- a BMS current above its limit, charge or discharge. The model does not trip on it.

## Results

Times are from the start of the scenario. The first trace line of a scenario still shows the
state left by the one before: the new SoC applies on the next tick. `CCL` and `DCL` are the
values requested by YamBMS, the pack currents those of the model, positive in charge.

### Cloudy day

| Time | Status | What happens |
|---|---|---|
| 00:05 | Bulk | The inverter charges and discharges in turn, as the clouds change the PV every 20 s |
| 05:45 | Bulk | CVL 55.2 V reached |
| 06:05 | Cut-Off | SoC 98 %, pack currents 0.1 to 0.2 A |
| 07:00 | Cut-Off | The PV falls below the load, the bank discharges (-11 A) |
| 07:55 | Bulk | Back to Bulk at 98 % SoC, -42 A (F5) |

CVL 55.2 V, CCL 219 to 253 A, DCL 270 A. No Float, no EOC during the clouds.

### Deep discharge

| Time | Status | What happens |
|---|---|---|
| 00:05 | Bulk | Discharge at up to 165 A: BMS 1 up to 76 A, BMS 2 58 A, BMS 3 50 A |
| 08:45 | Bulk | Discharge voltage (48.0 V) reached. YamBMS SoC 0 %, BMS SoC 4 % |
| 08:50 | Bulk | DCL 0 A, then 270 A, 0 A... 9 changes until 11:35 (F1) |
| 08:45 to 09:00 | Bulk | The SoC of each BMS goes 0 %, 4 %, 0 % (#365) |

Min cell 2.984 V: the cell UVP (2.800 V) is not reached. Temperature 9 to 22 °C.

### Cold (-5 °C)

| Time | Status | What happens |
|---|---|---|
| 00:05 | Bulk | CCL 224 A, the packs cool down from 8 to 18 °C |
| 00:10 to 01:25 | Bulk | CCL 204, 169, 129, 88, 46, 16 A |
| 01:30 | Bulk | CCL 0 A, packs at -1.6 to 0.6 °C: the inverter stops charging. The packs end at -4.7 °C |

DCL 270 A all along.

### Hot (56 °C)

| Time | Status | What happens |
|---|---|---|
| 00:05 | Bulk | The packs start at 0 °C, left by `Cold`: CCL 51 A, then 187 A |
| 00:20 | Bulk | CCL 270 A |
| 04:30 | Bulk | CCL and DCL derated together: 250 A |
| 05:55 | Bulk | CCL and DCL 159 A, packs at 58 °C |

### Imbalanced pack

| Time | Status | What happens |
|---|---|---|
| 00:00 | Bulk | The packs start at 54 to 55 °C, left by `Hot`: CCL and DCL 162 A for 10 s |
| 00:10 | Bulk | CCL and DCL 270 A |
| 03:35 | Bulk | BMS 2 max cell 3.660 V: OVP, error bit 1, BMS 2 opens its charge path (0 A). CCL 180 A (F4) |
| 03:50 | Cut-Off | Packs 1 and 3 at 0.7 and 0.2 A |
| 03:55 | Cut-Off | Fake Equalizing on, it holds the Cut-Off timer until the end of the scenario |
| 09:10 | Cut-Off | The PV falls below the load, the bank discharges |
| 09:45 | Cut-Off | BMS 2 max cell 3.468 V, OVP cleared, CCL 270 A |

The max cell of the other packs stays at 3.467 V or below.

### BMS dropout

| Time | Status | What happens |
|---|---|---|
| 00:05 | Bulk | 3 BMS combined |
| 01:00 | Bulk | BMS 2 offline: 2 BMS combined, CCL 133 A, DCL 180 A |
| 01:45 | Bulk | BMS 2 back: 3 BMS combined, CCL 224 A, DCL 270 A |
| 02:45 | Cut-Off | |
| 05:00 | Cut-Off | BMS 2 offline again: CCL 134 A, DCL 180 A |
| 05:45 | Float | The Cut-Off timer ends with BMS 2 offline (F3), then BMS 2 comes back |

### All BMS dropout

| Time | Status | What happens |
|---|---|---|
| 00:00 | Float | 3 BMS combined |
| 01:00 | Float | All BMS offline: no BMS combined, the inverter has no BMS link and does not use the battery |
| 01:30 | Float | 3 BMS combined again, CVL 53.6 V |
| 05:00 to 05:30 | Float | Same |

The status stays at Float through both dropouts.

### NaN value

| Time | Status | What happens |
|---|---|---|
| 00:05 | Bulk | |
| 01:00 | Bulk | BMS 2 max cell voltage NaN: 2 BMS combined, CCL 146 A, DCL 180 A |
| 01:30 | Bulk | 3 BMS combined, CCL 220 A, DCL 270 A |
| 04:00 | Cut-Off | Cut-Off, and BMS 2 NaN again: 2 BMS combined, CCL 168 A, DCL 180 A |
| 04:30 | Cut-Off | 3 BMS combined, CCL 256 A |

### BMS CCL 0 A

| Time | Status | What happens |
|---|---|---|
| 00:05 | Bulk | BMS 2 announces 0 A of charge current. It stays combined (3 BMS), CCL 180 A |
| 03:35 | Bulk | CVL reached |

BMS 2 still takes charge current, up to 48 A: the model does not limit it, the CCL requested by
YamBMS is what goes down.

### Weak cell discharge

| Time | Status | What happens |
|---|---|---|
| 00:05 | Bulk | BMS 2 with 10 % of imbalance, min cell 3.029 V. Discharge 120 A, then 20 A, every minute |
| 02:15 | Bulk | BMS 2 SoC 10 % to 0 % |
| 02:40 to 04:05 | Bulk | BMS 2 SoC 9 %, 0 %, 9 %, 0 %: 5 changes in all (#365) |

DCL 270 A all along. BMS 2 min cell 2.944 to 3.032 V, the other packs 3.107 to 3.163 V.

### Heavy load in Float

| Time | Status | What happens |
|---|---|---|
| 02:45 | Cut-Off | |
| 05:45 | Float | CVL 53.6 V, the inverter is idle |
| 06:45 | Float | No PV and 15 kW of load: -270 A at the DCL, 90 A per pack |
| 06:55 | Bulk | Back to Bulk at 98 % SoC, during the heavy load (#375) |
| 07:15 | Bulk | The load falls back to 1 kW, the bank charges again from 92 % |
| 08:40 | Cut-Off | |
| 10:15 | Bulk | The PV falls below the load at 98 % SoC (F5) |

### Uneven parallel packs

| Time | Status | What happens |
|---|---|---|
| 03:15 | Bulk | 269 A of charge at the CCL: BMS 1 110 A, BMS 2 86 A (6 mΩ), BMS 3 73 A |
| 03:05 to 03:35 | Bulk | BMS 1 up to 122.9 A, 27 s above its 100 A limit. BMS 2 up to 104.7 A, 9 s (#377) |
| 04:15 | Balancing | |
| 04:25 | Cut-Off | |
| 07:25 | Float | |
| 11:00 | Float | 16 kW at night: -270 A at the DCL. BMS 1 -100.3 A, BMS 2 -73.6 A, BMS 3 -96.0 A |
| 11:00 to 11:40 | Float, then Bulk | BMS 1 up to 104.6 A of discharge, 33 s above its limit (#377). Bulk from 11:10 |

70 s above the limit in all. BMS 2, with the higher resistance, takes less current at the start
of the charge and more at its end.

### Uneven packs, end of charge

| Time | Status | What happens |
|---|---|---|
| 02:10 | Bulk | CVL reached: BMS 1 77 A, BMS 2 57 A, BMS 3 68 A |
| 09:55 | Cut-Off | BMS 1 3.2 A, BMS 2 6.8 A, BMS 3 1.3 A |
| 11:00 | Cut-Off | BMS 1 2.0 A, BMS 2 4.5 A, BMS 3 0.8 A |
| 12:55 | Float | BMS 1 -0.4 A, BMS 2 1.4 A, BMS 3 -1.0 A (#374) |

BMS 2 max cell 3.451 V at Float, the other packs 3.452 V.

### BMS dropout in Cut-Off

| Time | Status | What happens |
|---|---|---|
| 00:05 | Bulk | From the Float left by the scenario before: back to Bulk at 85 % SoC |
| 01:40 | Cut-Off | Pack currents 0.1 A |
| 04:10 | Cut-Off | BMS 2 offline: 2 BMS combined, CCL 137 A, DCL 180 A |
| 04:40 | Float | The Cut-Off timer ends with BMS 2 offline (F3) |
| 05:10 | Float | BMS 2 back: 3 BMS combined |

## Defects observed in 1.8.3

The next version is compared with this list. For each defect, the scenario that shows it and
what to look at.

| | Defect | Observation | Scenario | What to look at | Related |
|---|---|---|---|---|---|
| F1 | DCL toggling | When the bank reaches the discharge voltage, the DCL goes to 0 A. With no current the voltage recovers a little, the DCL comes back to its maximum, the voltage drops again, and so on: there is no hysteresis on the discharging instruction | Deep discharge | Number of DCL changes after the discharge voltage is reached | #365 |
| F3 | EOC during a BMS dropout | When the Cut-Off timer ends while a BMS is offline, EOC is declared on the BMS still combined, although the missing one may not have finished charging | BMS dropout in Cut-Off, BMS dropout when the timing makes them meet | Status when the Cut-Off timer ends during a dropout | - |
| F4 | Runner cell at OVP | With Auto CVL and Auto CCL off, nothing reduces the voltage or the current to hold back a cell that rises faster than the others: it reaches the OVP and its BMS opens its charge path | Imbalanced pack | BMS 2 max cell and error bit 1 | - |
| F5 | Back to Bulk from Cut-Off | In Cut-Off, at about 98 % SoC, a PV drop below the load (cloud, evening, heavy load) brings the status back to Bulk as soon as the bank discharges, and the end of charge starts over | Cloudy day, Heavy load in Float | Status after Cut-Off when the PV drops below the load | - |
| #365 | SoC flips near UVP | The SoC of the weak pack flips between 0 % and its BMS SoC while its low cell crosses UVP + 0.20 V, with the DCL unchanged | Weak cell discharge, Deep discharge | Number of SoC changes per BMS | #365 |
| #375 | Rebulk under load in Float | A heavy load in Float brings the status back to Bulk, with the battery almost full | Heavy load in Float | Status during and after the heavy load | #375 |
| #377 | Pack over its limit | When the current is not shared evenly between parallel packs, one pack takes more than its BMS limit, in charge and in discharge | Uneven parallel packs | Pack currents over their limit | #377 |
| #374 | EOC while a pack charges | EOC is declared while one pack still takes noticeably more current than the others | Uneven packs, end of charge | Pack currents at Cut-Off and at EOC | #374 |

F3, F4 and F5 are recorded as observed behaviour, not as bugs.

## Fixed defects

| | Defect | Observation | Fixed in |
|---|---|---|---|
| F2 | Fake Equalizing flag stuck | The inferred balancing flag could stay true after the BMS had finished balancing, and hold the Cut-Off timer | 1.8.2 (`bms_options_fake_equalizing.yaml` 1.1.2) |
