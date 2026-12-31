# DEMO simulator

Every change to a function or to the behaviour of YamBMS is checked with the simulator **before**
it is tested on hardware. The simulator runs YamBMS as a program on a computer, against simulated
batteries and a simulated inverter, through a sequence of scenarios, and a script checks the log.

It does not replace the hardware test. It catches what can be seen without hardware, before the
hardware test, and it shows the same scenarios the same way on every run, which a real
installation does not.

## What it simulates

- **Three DEMO BMS**, each with its own pack: open circuit voltage, internal resistance and
  polarization, cell imbalance, top balancing, temperature, OVP and UVP. The cells are measured
  and reported in whole millivolts, as a real BMS does.
- **The bank**: the packs are in parallel, they share one voltage and exchange current when
  their voltages differ.
- **A FAKE shunt** that measures the bank, as a real shunt on the bank cable.
- **An inverter** that takes PV minus the load and follows what YamBMS requests: CVL, CCL, DCL
  and discharge voltage. The grid covers the difference.
- **Scenarios** that set the PV, the load, the ambient temperature and the starting SoC, and
  inject a fault into one BMS or all of them.

The time scale speeds up the physics only: the YamBMS timers run in real time, so a Cut-Off timer
of 180 s still lasts 180 s.

## What it does not cover

These still need a hardware test:

- the CAN and RS485 frames sent to the inverter: the simulator has no inverter link;
- `yambms_service.yaml`, left out because `http_request` needs OpenSSL on the host;
- the real BMS, shunt and balancer components, their protocols and their entities;
- the boards, the display and the network.

## Requirements

- Linux, with a C++ compiler (`g++`). ESPHome builds the `host` platform with it.
- ESPHome, the same version as for the ESP32 builds.
- Python 3, for the check script. It uses the standard library only.

## Running it

From the root of the repository:

```bash
esphome compile YamBMS_LP_Simulator.yaml
rm -f ~/.esphome/prefs/yambms-simulator.prefs
.esphome/build/yambms-simulator/.pioenvs/yambms-simulator/program > run.log
python3 tools/simulator_check.py run.log
```

The program runs the scenarios in sequence from its start, then writes `Sequence done` and stops.
The whole sequence lasts about 2 hours. Deleting the prefs file starts the numbers and selects of
the simulator from their defaults, as on a new device.

To run some scenarios only, replace the sequence when compiling, as a list of
`{"name", minutes}`:

```bash
esphome -s simulator_scenarios '{{"Heavy load in Float", 12}, {"BMS dropout in Cut-Off", 10}}' compile YamBMS_LP_Simulator.yaml
```

Pick the scenarios that cover the function you changed (table below), then run the whole sequence
before merging.

The node also runs the ESPHome API, so it can be added to Home Assistant while it runs, to watch
the entities.

## Reading the result

`simulator_check.py` prints one section per scenario: the status timeline, with times from the
start of the scenario, then the checks. Its last line is `PASS` or `FAIL`, and its exit code is
`0` or `1`.

- **Checks of every scenario**: no `[E]` line; CVL at most the Bulk voltage; CCL and DCL within 0
  and their maximum; NaN requests only with no BMS combined; with no BMS combined, the inverter
  does not use the battery; no BMS current above its limit; no OVP or UVP.
- **Checks of one scenario**: what that scenario must show, for example the CCL down to 0 A in
  `Cold`, or BMS 2 out of the combination while it is offline in `BMS dropout`.
- **Defects**: the known defects of the current version, each found `present` or `absent`, and
  compared with the `EXPECTED_DEFECTS` table at the top of the script. A defect that differs from
  the table fails the run.

Two runs of the same code can differ by a few seconds: the program runs in real time on the
computer. The checks look at what happens, not at the exact second.

### When a change fixes a defect

Set the defect to `False` in `EXPECTED_DEFECTS`, in the same commit as the fix. From then on, the
run fails if the defect comes back. A change that makes a known defect disappear without meaning
to also fails the run: look at why before updating the table.

## Scenarios

| Scenario | What it sets up | Covers |
|---|---|---|
| Sunny day | 12 kW peak, 3 kW of load | Charging cycle: Bulk, Cut-Off, Float, rebulk at night |
| Cloudy day | PV × cloud factor, changing every 20 s | Cut-Off and EOC while the charge is interrupted |
| Deep discharge | No PV, 8 kW of load | DCL, discharge voltage, cell UVP |
| Cold | Ambient -5 °C | Temperature-based CCL |
| Hot | Ambient 56 °C | Temperature-based CCL and DCL |
| Imbalanced pack | BMS 2: 2.5 % of imbalance, weak balancer | Runner cell, OVP, Fake Equalizing |
| BMS dropout | BMS 2 offline 45 s every 4 min | Combiner, a BMS leaving and coming back |
| All BMS dropout | All BMS offline 30 s every 4 min | No BMS combined, status kept through a dropout |
| NaN value | BMS 2 max cell voltage NaN 30 s every 3 min | `can_be_combined` |
| BMS CCL 0 A | BMS 2 max charge current 0 A | A BMS at 0 A stays combined |
| Weak cell discharge | BMS 2: 10 % of imbalance, from 10 %, heavy then light load | SoC near UVP, DCL (issue #365) |
| Heavy load in Float | 15 kW for 30 s, 60 s after the first Float | Rebulk rules (issue #375) |
| Uneven parallel packs | BMS 2: 6 mΩ of branch resistance | Current sharing, BMS limits (issue #377) |
| Uneven packs, end of charge | Same resistance, constant PV, balanced cells | Cut-Off and EOC per pack (issue #374) |
| BMS dropout in Cut-Off | BMS 2 offline 60 s, from 150 s after the first Cut-Off | Cut-Off timer during a dropout |

`Sunny day` is not in the default sequence: most scenarios use its PV and load. The full
description of each scenario, with its starting SoC, is in the header of
[bms_demo_bank_simulation.yaml](../../../packages/bms/bms_demo_bank_simulation.yaml).

## Using the simulator by hand

The `DEMO Simulator` device in Home Assistant drives the simulator of `YamBMS_LP_DEMO.yaml` and
`YamBMS_LP_Simulator.yaml`:

| Entity | Role |
|---|---|
| `Scenario` | Runs a scenario. `None` keeps the state reached and gives back the settings below |
| `Scenario target BMS` | The BMS that receives the fault of the scenario |
| `Scenario state` | What the scenario is doing |
| `Time scale` | Speeds up the physics, not the YamBMS timers |
| `PV profile`, `PV peak power`, `Manual PV power`, `Day duration`, `Load power` | The settings used by `None` |
| `PV power`, `Battery voltage`, `Battery current`, `Battery power`, `Grid power`, `Inverter state` | What the simulated inverter does |

Each DEMO BMS has a `DEMO charge simulation` switch: off, the BMS leaves the bank and shows the
values of its numbers.

The pack model is tuned with these vars, in the `vars:` of each `bms_combine_DEMO.yaml` include:

| Var | Default | Role |
|---|---|---|
| `bms_demo_cell_resistance` | `0.0005` Ω | Internal resistance of one cell |
| `bms_demo_cell_polarization` | `0.0003` Ω | Polarization resistance of one cell, 60 s time constant |
| `bms_demo_cell_imbalance` | `0.3` % | Imbalance at the start of a scenario |
| `bms_demo_imbalance_drift` | `0.02` %/h | Imbalance growth |
| `bms_demo_balance_current` | `2.0` A | Balancer current |
| `bms_demo_balance_stop_delta` | `0.005` V | The balancer stops this far below the balance trigger voltage |

## Changing the simulator

- **The trace of `YamBMS_LP_Simulator.yaml` is the input of `simulator_check.py`**: change both
  together.
- **Append new scenarios at the end of the `Scenario` options**: `restore_value` stores an index,
  so inserting one shifts the others.
- **A scenario that reproduces a defect** gets a detector in `simulator_check.py` and an entry in
  `EXPECTED_DEFECTS`.
