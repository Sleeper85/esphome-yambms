# YamBMS functions

[![Badge License: GPLv3](https://img.shields.io/badge/License-GPLv3-brightgreen.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Badge Version](https://img.shields.io/github/v/release/Sleeper85/esphome-yambms?include_prereleases&color=yellow&logo=DocuSign&logoColor=white)](https://github.com/Sleeper85/esphome-yambms/releases/latest)
![GitHub stars](https://img.shields.io/github/stars/Sleeper85/esphome-yambms)
![GitHub forks](https://img.shields.io/github/forks/Sleeper85/esphome-yambms)
![GitHub watchers](https://img.shields.io/github/watchers/Sleeper85/esphome-yambms)

## Inverter Brand and Protocol

> [!IMPORTANT]
> Select your inverter brand and leave `Protocol` on `Automatic`. If your inverter is supported,
> the dashboard then shows how to configure it: the battery mode to set on the inverter and any
> note specific to your brand.

![Image](../../images/YamBMS_Inverter_Brand_and_Protocol.png "YamBMS_Inverter_Brand_and_Protocol")

### Setup in three steps

1. **Set `Inverter brand`** to the brand of your inverter. If it is not in the list, select
   `Other` and see [Forcing a protocol](#forcing-a-protocol).
2. **Leave `Protocol` on `Automatic`.** YamBMS selects the best protocol known for your brand,
   following the [mapping below](#brand-to-protocol-mapping).
3. **Configure your inverter** as shown in the `Inverter active protocol` card: set the battery
   mode it gives you, and read the note if there is one.

As long as the brand is `Not defined`, nothing is sent on the bus and your inverter reports a
BMS communication fault. This is deliberate, so that a node is never left talking a protocol
nobody chose.

The inverter models confirmed by users are listed in [supported inverters](Supported_devices.md#supported-inverters).

### Brand to protocol mapping

In `Automatic`, YamBMS applies the protocol below for your brand. This mapping is a sensible
default, not a rule: a manufacturer may use a different protocol depending on the model. Don't
hesitate to share what works well for you.

| Inverter | Battery mode | Bus | Protocol |
| --- | --- | --- | --- |
| Deye | Lithium 00 | CAN | PYLON V1 |
| Deye | Lithium 12 | RS485 | PYLON |
| EG4 | Lithium 6 | CAN | LuxPower |
| Epever | BPRO 21 | RS485 | PYLON |
| GoodWe | LX U5.4-L | CAN | PYLON V2 |
| Growatt | CAN L52 | CAN | PYLON V1 |
| LuxPower | Lithium 6 | CAN | LuxPower |
| MidNite Solar | PYLON | CAN | PYLON V1 |
| MPP Solar | PYL | RS485 | PYLON |
| MPP Solar | LIB | RS485 | LIB |
| Schneider | Voltage Control Li-Ion | CAN | PYLON V2 |
| SMA | - | CAN | SMA |
| Sofar | Automatic | CAN | PYLON V1 |
| Sol-Ark | Lithium 00 | CAN | PYLON V1 |
| Sol-Ark | Lithium 12 | RS485 | PYLON |
| Solis | AoBo | CAN | SMA |
| SRNE | UZE | CAN | PYLON V2 |
| Studer | Pylontech | CAN | PYLON V2 |
| Sunsynk | Lithium 00 | CAN | PYLON V1 |
| Sunsynk | Lithium 12 | RS485 | PYLON |
| Victron | CAN-bus BMS LV (500 kbit/s) | CAN | Victron |
| Voltronic | PYL | RS485 | PYLON |
| Voltronic | LIB | RS485 | LIB |

Any other brand of the list, or a listed brand on the other bus, uses `PYLON V2` on CAN by default,
and the protocol compiled on the node on RS485. Such a combination has not been validated, and the
`Note` entity says so.

### EG4 per-pack data (CAN, protocol `EG4`)

The `EG4` protocol, chosen with the `Protocol` select, sends the same frames as `LuxPower` and also
answers the EG4 inverter's per-pack request, so the inverter sees each pack instead of one battery.
Battery mode `Lithium 2` (what EG4 FlexBOSS inverters run on this protocol). The `EG4` brand still defaults to `LuxPower`.

EG4 inverters ask the battery for per-pack data with `can_id 0x405` (about once a minute).
YamBMS answers with seven frames per BMS, `0x400 + 0x20 × group + (bms_id − 1)`, 11 ms apart and
sent group by group like a real EG4 master: pack count and capacity, limits, voltage / current /
SOC / SOH / cycles, max/min temperature and cell voltage with their sensor and cell numbers,
the firmware version, and a name. The name is the BMS serial number and the firmware is the
last two numbers of its version string (`15.41` → 15.41, `10.XW_S10.07` → 10.07) for the BMS
packages that read them:
JK RS485 Modbus (full, standard and minimal) and JK-B RS485 Modbus (standard) for both, EG4 LL-V2
(full) for the firmware only, because its serial number is the same on every pack. Any other BMS
is sent as `Battery_ID_NN` with firmware 2.13 (what an EG4-LL on Z02T13 reports). After a boot,
the first answer waits until those BMS have read their serial number, at most 60 s, so a pack does
not show up as `Battery_ID_NN` and get renamed on the next answer. The per-pack alarm
bytes are sent as 0 for now (their bit mapping is not decoded yet); bank alarms still go out in
`0x359`. A BMS that cannot
be combined (for example an offline BMS) is left out. Pack numbers are fixed by `bms_id`: BMS 3 is
always sent as pack 3, whether or not BMS 2 is present.

To answer only some BMS on a bus, set `canbus_reported_packs` on that bus's `yambms_canbus.yaml`
include as a list of `bms_id`, e.g. `canbus_reported_packs: '{1,2,5}'`. Default `'{0}'`: all BMS.
A value that is not a list of numbers fails at compile time. The option is not specific to EG4: it
applies to every protocol that reports each pack, and `EG4` is the only one for now. It has no
effect with the other protocols.

The manufacturer name sent in `0x35E` is `EG4-LL`, the name a real EG4-LL battery bank sends.

### RS485

On RS485 the protocol is chosen in your YAML with `rs485_protocol` (`pylon` or `voltronic`), and the
brand does not change it. `LIB` only works with `Voltronic` and `MPP Solar`: in `Automatic`, a node
compiled for `LIB` stays silent for any other brand. Rebranded Voltronic inverters must select
`Voltronic`. The protocols offered by parameter `05` depend on the inverter firmware, see its user
manual.

### Forcing a protocol

Only change `Protocol` if your inverter does not communicate with the automatic choice, or if you
selected `Other`. A forced protocol always takes priority over the brand, so an inverter that does
not follow the usual mapping can still be driven. `Disabled` turns the link off without raising a
fault.

The `Inverter link protocol` diagnostic entity always reports what the link is actually doing.

A few couples outside the default mapping are known to work, and YamBMS reports the right battery
mode for them too: `EG4` on `PYLON V1` (Lithium 2, 6000XP only) and `Solis` on `PYLON V2`
(Pylon LV, requires a 3.3V CAN transceiver).

## Charging settings

![Image](../../images/YamBMS_Charging_Settings.png "YamBMS_Charging_Settings")

The `Charging status` represents the current charging phase, see the [Charging logic](Charging_logic.md).

The `Charging instruction` is defined based on the `Charging status` and allows the correct `Requested Charge Values` ​​to be sent.

The `Float charge enabled` switch allows the battery to be kept fully charged at the end of the `Bulk` charge. The voltage used will be that of the `Float voltage` slider.

The `EOC timer enabled` switch ensures that the `Cut-Off` phase lasts maximum `30 min` (default value) even if your cells are still being equalized. If your cells are equalized, the `Cut-Off` phase will end at the earliest after `60s` (default value). This prevents the risk of staying in the `Cut-Off` phase for many hours if you have several batteries and they are poorly equalized.

> [!IMPORTANT]
> If you have **totally unbalanced batteries** and want to fix this problem, you can disable the `EOC timer` and let `YamBMS` balance your batteries, **this can take hours**. A well balanced battery does not need this timer enabled as the equalization phase will finish in less than 30 minutes.

The `Bulk voltage` slider allows you to set the voltage used during the `Bulk`, `Balancing` and `Cut-Off` phases.

The `Float voltage` slider allows you to set the voltage used after charging is complete if the `Float charge enabled` switch is enabled.

The `Charger Offset V.` slider allows you to correct the inverter charge voltage, either because it does not respect the requested value or because your inverter is far from your batteries and there is a voltage drop. This allows you to reach the target `Bulk` or `Float` charge voltage by adding an offset.

The `Cut-Off Cell Voltage` select defines which cell voltage is used by the `Cut-Off` detection, see the [Charging logic](Charging_logic.md).

- `Max Cell Voltage` (default): the end of charge depends on the **highest cell**. This is the conservative option, recommended for most installations.
- `Average Cell Voltage`: the end of charge reflects the state of the **whole pack** (`battery voltage / cell count`), giving a more consistent charge termination voltage from one day to the next. This option can help with batteries built from unmatched cells (different internal resistances), batteries with a runner cell, or a BMS that does not report its equalizing status.

> [!WARNING]
> With `Average Cell Voltage`, the highest cell **no longer stops the charge** and can be pushed above its maximum voltage. Only use this option with the `Auto CVL` and/or `Auto CCL` enabled, the BMS OVP protection remaining the last resort. If your inverter does not respect the requested charge voltage, only the current derating is effective.

### Max Requested Current

![Image](../../images/YamBMS_Max_Requested_Current.png "Max Requested Current")

The requested `charge/discharge current` is calculated from **three maximum values** :

1. You define a **maximum current** that can never be exceeded
2. YamBMS calculates the **maximum current** accepted by your BMS (total of OCP values * 0.9)
3. YamBMS calculates the **nominal current** of your battery bank based on the **battery capacity** and the **C-Rate** you have configured (default : `0.5C` for charge and discharge, as recommended by most LFP cell datasheets, e.g. EVE MB31)

The **current requested** by YamBMS will be **the lowest** of these three values.

This result can then be **further reduced** by the active functions acting on the CCL and DCL :

**Functions acting on the CCL (charge) :**

- [Auto Temp-Based Current](YamBMS_functions.md#auto-temp-based-current) : reduces the charge current according to the **temperature** and the **charging_rate_table**
- [Auto CCL](YamBMS_functions.md#auto-ccl) : reduces the charge current when a cell approaches the BMS **OVP** threshold
- [Auto CCL Current Taper](YamBMS_functions.md#auto-ccl-current-taper) : reduces the charge current along a knee→bulk curve based on **pack voltage**
- [Auto SoC Limit](YamBMS_functions.md#auto-soc-limit) : clamps the charge current when the target **SoC** is reached
- [Auto EOC](YamBMS_functions.md#auto-eoc) : slows down the charge so the battery reaches full charge at the chosen **time**

**Functions acting on the DCL (discharge) :**

- [Auto Temp-Based Current](YamBMS_functions.md#auto-temp-based-current) : reduces the discharge current according to the **temperature** and the **discharging_rate_table**
- [Auto DCL](YamBMS_functions.md#auto-dcl) : reduces the discharge current when a cell approaches the BMS **UVP** threshold

The final CCL/DCL sent to the inverter is always the **lowest** value among all these functions. The **CCL/DCL derating reason** sensor shows which function is currently limiting the current.

### Multi-inverter / multi-charger

`YamBMS` supports several inverters/chargers connected to the same battery bank. Each inverter/charger declared in your YAML has its own `CAN` or `RS485` package, and each one receives **the same** `Requested Charge/Discharge Current`.

To prevent the battery bank from being charged/discharged at `N` times the calculated limit, `YamBMS` **divides the CCL and DCL by the number of declared inverter/charger links** :

> Example : a CCL of `150 A` with `2` inverters declared → each inverter receives `75 A`

Each declared `yambms_canbus.yaml` / `yambms_rs485.yaml` package increments a link counter at boot, and the final CCL/DCL is divided by this counter, then rounded. The division is applied **after** all the limiting functions above, so it always applies to the final value.

> [!WARNING]
> Only declare the links that are **actually wired** to an inverter/charger. The counter is based on the **declared** links, not on the active ones: a link whose `Protocol` is `Disabled`, or left on `Automatic` with no `Inverter brand`, still divides the CCL/DCL. With a `CAN` link in use and an unused `RS485` link left in your YAML, your inverter receives **half** the calculated current. Comment out the package of any link you don't use.
>
> This is deliberate. `Disabled` is meant to cut a link temporarily, while the inverter behind it is usually still connected to the battery bank and running on its own settings. Keeping it in the divider leaves room for the current it draws.

> [!NOTE]
> The counter is only incremented by the inverter/charger packages. A node with no inverter link declared keeps a divider of `1`, so the CCL/DCL are left unchanged.

> [!IMPORTANT]
> The division assumes your inverters/chargers **share the load evenly**. This is the case for identical units working in parallel on the same bank. If your units have different power ratings, or if one of them is offline or its link is `Disabled`, the total current drawn from the battery will be lower than the calculated limit — never higher.

## Requested Values

![Image](../../images/YamBMS_Requested_Values.png "YamBMS_Requested_Values")

These 4 sensors allow you to see what is being requested of your inverter.

In the example below, we are in the `Float` phase at a voltage of `53.6V` and an `Charger Offset V.` of `0.1V`. The `Requested Charge Voltage` is therefore `53.7V`.

The `Requested Discharge Voltage` is the `UVP + 0.2` value of your BMS multiplied by the number of cells, in this example (3V * 16).

### ReBulk

![Image](../../images/YamBMS_ReBulk.png "YamBMS_ReBulk")

There are three parameters to start a new `Bulk` phase. You can set a `Rebulk SoC`, a `Rebulk V.` value or the `Rebulk Days` (since last full charge), only one of these conditions must be met.
`Rebulk Days` can be disabled by setting them to `0`.

If needed you can also force a `Bulk` charge with the `Force Bulk (top bal)` switch. The switch will automatically deactivate when your cells enter the `Balancing` phase.

### Request Force Charge

![Image](../../images/YamBMS_Request_Force_Charge.png "YamBMS_Request_Force_Charge")

This function allows you to force a charge from `GRID` :
- when `SoC <= Start SoC` the forced charge start
- when `SoC >= Stop SoC` the forced charge stop

The request is only evaluated while at least one BMS is combined. During a reboot or a BMS dropout
the SoC is not a real value, so the request keeps its last state. Turning the switch off clears it
at once.

Works only with `PYLON`, `LuxPower`, `EG4` and `Victron` protocols.

## Auto functions

Thanks to [@MrPabloUK](https://github.com/MrPabloUK) for developing `Auto CVL`, `Auto CCL`, `Auto DCL` and `Auto Temp-Based Current` functions.

A [reference spreadsheet](https://docs.google.com/spreadsheets/d/1UwZ94Qca-DBP5gppzKmAjbMJYZGjR4lMwZtwwQR9wWY/edit?usp=sharing) has been created that shows how the `Auto CCL & DCL` works.

Thanks to [@GHswitt](https://github.com/GHswitt) for developing `Auto Float`, `Auto EOC` and `Auto SoC Limit` functions.

## Auto Temp-Based Current

![Image](../../images/YamBMS_Auto_Temp-Based_Current.png "Auto Temp-Based Current")

Lithium cells cannot safely accept the same current at all temperatures. Charging an LFP cell
below 0°C causes **lithium plating**, a permanent and dangerous degradation, and both charging
and discharging must be reduced or stopped at high temperature. Most BMS only offer an ON/OFF
protection (charge allowed or blocked at a fixed threshold), which either cuts the charge
completely or lets full current flow into a cold battery.

**Auto Temp-Based Current** fills this gap : it continuously adjusts the maximum charge and
discharge current according to the battery temperature, following two configurable
**temperature/C-Rate tables**.

This function can be disabled via the **"Temperature-based current limitation"** switch.

### How it works

YamBMS monitors the **temperature sensors of all connected BMS** and uses the coldest/hottest
values to look up the allowed **C-Rate** in the tables below. The resulting factor is applied
to the **battery capacity (Ah)**, not to the maximum charge/discharge current :

> Example : 280 Ah battery at 20°C with a rate of 0.5 → 280 x 0.5 = **140 A**

The resulting limit is one of the values used to calculate the final CCL/DCL : the current
requested by YamBMS is always the **lowest** of all active limits (see
[Max Requested Current](Max_Requested_Current.md)). When this function is the one limiting
the current, it is displayed by the **CCL/DCL derating reason** sensor.

### Configuration

The two tables are defined in the substitutions of your YAML. Each line is a pair
`{ temperature °C, C-Rate }` with a rate from `0.0` (current blocked) to `1.0` (1C).

    # +-------------------------------------------------------------------------
    # | Temperature-based current limitation
    # | Can be disabled via the switch "Temperature-based current limitation"
    # | This factor is applied to the battery capacity (Ah), not the current
    # | maximum charge/discharge current. For example : 280Ah x 0.5 = 140A
    # +-------------------------------------------------------------------------
    # Temperature °C -> Charge Rate (0.0C to 1.0C)
    yambms_charging_rate_table: |
      {
        { -0.1, 0.00 },
        {  0.0, 0.05 },
        {  5.0, 0.12 },
        { 10.0, 0.30 },
        { 20.0, 0.50 },
        { 25.0, 0.50 },
        { 45.0, 0.50 },
        { 50.0, 0.50 },
        { 55.0, 0.50 },
        { 60.0, 0.00 }
      }
    # Temperature °C -> Discharge Rate (0.0C to 1.0C)
    yambms_discharging_rate_table: |
      {
        {-30.0, 0.00 },
        {-20.0, 0.50 },
        {-10.0, 0.50 },
        { -5.0, 0.50 },
        {  0.0, 0.50 },
        {  5.0, 0.50 },
        { 45.0, 0.50 },
        { 50.0, 0.50 },
        { 55.0, 0.50 },
        { 60.0, 0.00 }
      }

### Default values explained

The default tables are designed for **LFP cells** and follow the typical manufacturer
recommendations :

**Charge** : no charge below freezing (`-0.1°C -> 0.00`), then a progressive ramp as the
battery warms up — a trickle at 0°C (0.05C), increasing through 5°C and 10°C, reaching the
nominal 0.5C at 20°C. The rate stays at 0.5C up to 55°C and charging stops at 60°C.
The low-temperature ramp is deliberately conservative : charging a cold battery at reduced
current also warms it up, which progressively unlocks higher rates.

**Discharge** : LFP cells tolerate discharge at much lower temperatures than charge, so the
default allows 0.5C from -20°C up to 55°C, with a cut-off below -30°C and above 60°C.

### Customizing the tables

- Adjust the plateau value if your cells are rated differently (e.g. 0.3C for a
  high-capacity storage cell, 1.0C for power cells)
- If your battery has a **self-heating** function or is installed in a heated enclosure,
  the low-temperature charge ramp can be relaxed
- Keep the `0.00` end points : they act as hard cut-offs at the temperature extremes and
  are your last software protection before the BMS protections trip

## Auto CVL

![Image](../../images/YamBMS_Auto_CVL.png "YamBMS Auto CVL")

> [!IMPORTANT]
> In Bulk, the `Auto CVL` function uses the `Balance Trig. Volt.` value of your BMS. `e.g. for LFP` : BTG=0.010V

> [!NOTE]
> `Auto CVL` was reworked in `YamBMS 1.8.0` by [@Sleeper85](https://github.com/Sleeper85), see [release note](changelog/Changelog_YamBMS_1.8.0_Auto_CVL.md).

When enabled, the `Automatic Charge Voltage Limit` function automatically reduces the
`Requested Charge Voltage (CVL)` sent to the inverter when a cell starts to exceed the `Bulk
Voltage` target. The runner cell is maintained at or near that target, the balancer can start
to bring up the lagging cells, and the runner cell never climbs to the `OVP` threshold.

`Auto CVL` tracks the highest cell (`max_cell_v`) against the `Bulk Voltage` target, with the
BMS `Balance Trig. Volt.` as deadband, and floors at the chemistry's `Min Charge V.` (the
cv_min "fully charged at rest" value).

Think of charging as filling a tank with water : the voltage is the **pressure** pushing the
water in, the current is the **flow**. Where `Auto CCL` is a valve on the pipe, `Auto CVL`
acts directly on the **pump pressure**. When the pressure inside one compartment of the tank
(the runner cell) rises too fast, YamBMS turns the pump down so the source pressure matches
what that compartment can accept. With the source pressure lowered, over-pressurizing the
compartment becomes **physically impossible** — no matter how the downstream equipment
behaves, there is simply no excess pressure left to push. This is why voltage control is
inherently the safest way to terminate a charge, and the preferred option according to
Victron and others.

Its effectiveness, however, depends on how well your inverter follows `CVL` commands. Some
inverters regulate their output voltage poorly or slowly (e.g. some Solis models), in which
case the pump doesn't respond to the command to turn down — this is where `Auto CCL`, acting
on the valve instead, takes over as a complementary protection.

`Boost Charge V.` allows you to increase the charging voltage to charge your battery faster :
the pump is deliberately set to a higher pressure to fill the tank faster. `Auto CVL` will
then reduce the charging voltage by itself at the end of the charge, so that the runner cell
does not exceed the `Bulk Voltage` target — the pump pressure is automatically brought back
down as the tank approaches full.

## Auto CCL & DCL

![Image](../../images/YamBMS_Auto_CCL_DCL.png "YamBMS Auto CCL")

### Auto CCL

> [!IMPORTANT]
> The `Auto CCL` function uses the `OVP` value of your BMS.

The `Auto Charge Current Limit` function has been introduced to prevent `OVP` alarms.

When enabled, `Auto CCL` automatically reduces the `Requested Charge Current (CCL)` sent to
the inverter when a cell starts to exceed the bulk target. This should prevent the runner
cell from reaching the max voltage cutoff — it doesn't hold the cell at bulk voltage, but
keeps it just below the `OVP` threshold.

Think of charging as filling a tank with water : the voltage is the **pressure** pushing the
water in, the current is the **flow**. `Auto CCL` is a **valve on the pipe** : when the
pressure inside one compartment of the tank (the runner cell) rises too fast, the valve
progressively closes to reduce the flow — even if the pump keeps pushing at full pressure.
Less water entering means less pressure build-up, and the compartment never reaches the
point where the safety relief (`OVP`) would trip.

Because it acts on the **current** rather than the voltage, this protection works with any
inverter that uses `CAN/RS485` control — including those that follow `CVL` commands poorly. It is
the perfect complement to `Auto CVL`, which acts on the pump pressure itself.

### Auto DCL

> [!IMPORTANT]
> The `Auto DCL` function uses the `UVP` value of your BMS.

The `Auto Discharge Current Limit` function has been introduced to prevent `UVP` alarms.

When enabled, `Auto DCL` automatically reduces the `Requested Discharge Current (DCL)` sent
to the inverter when a cell approaches `UVP + 0.2 V`. This should prevent the weakest cell
from reaching the low voltage cutoff and tripping the BMS protection.

In the water analogy, discharging is **draining the tank** : the cell voltage is the water
level, the discharge current is the outgoing flow. `Auto DCL` is a **valve on the drain** :
when the level in one compartment (the weakest cell) gets close to the bottom, the valve
progressively closes to slow down the outflow. A strong draw on a nearly empty compartment
makes its level dip sharply (voltage sag under load) ; reducing the flow lets the level
stabilize just above the point where the safety cutoff (`UVP`) would trip, instead of
slamming the system to a hard stop.

Because it acts on the **current** rather than the voltage, this protection works with any
inverter that uses `CAN/RS485` control.

## Auto Float Voltage

![Image](../../images/YamBMS_Auto_Float.png "YamBMS Auto Float")

When switching from `Bulk` to `Float`, therefore lowering the `Requested Charge Voltage (CVL)`, some inverters (e.g. Deye SUN-12K) will start to discharge the battery (into the grid) with up to max. discharge current until the
`Requested Charge Voltage (CVL)` is reached. The reason behind this is that the inverter sees this as battery overvoltage and wants to counter it. 
As workaround, by enabling `Automatic Float Voltage`, it will lower the `Requested Charge Voltage (CVL)` gradually in small steps until the float voltage is reached, allowing the battery more time to settle down.
There are two modes available: `Follow` and `Immediately`.

- `Follow`: Waits until the battery voltage itself is below the current `Requested Charge Voltage (CVL)` before lowering `Requested Charge Voltage (CVL)` further. It follows the battery voltage until the target float voltage is reached.
- `Immediately`: Immediately start lowering the `Requested Charge Voltage (CVL)`, independent of the current battery voltage. That means it can go below the current battery voltage.

This feature might not work with all inverters as good or is not required if these do not discharge the battery.

The voltage steps can be configured (default `0.1V`) with `Auto Float Voltage Step`. The update interval can be configured (default `3 minutes`) with `Auto Float Update Interval`.

The adjustment only applies while the `Charging Instruction` is `Float`. When `Float` starts, the `Requested Charge Voltage (CVL)` stays at the bulk voltage and the step-down starts from there, with no drop to the float voltage in between. When a rebulk or `Force Bulk` starts a new `Bulk`, the `Requested Charge Voltage (CVL)` goes straight back to the bulk voltage.

## Auto EOC

![Image](../../images/YamBMS_Auto_EOC.png "YamBMS Auto EOC")

When to use: Your battery would be full early in the day and then be idle for the rest of the day. You want to charge it slowly and have it full at a specified time, for example in the evening. Or you charge from the grid at night and want the battery full at the end of the cheap tariff, for example at 06:00.

This function allows to set a charging window when `Bulk` charging. It limits the `Requested Charge Current (CCL)` so the battery should reach full charge at the target time. As the algorithm is quite simple there are some requirements for it to work correctly:

- The time of the ESPHome device must be correct and available.
- The `Battery Capacity` must be correct.
- The charger/inverter can deliver the `Requested Charge Current (CCL)` during the charging window (sun or grid).

There are some configuration options to adjust the behaviour:

- `Automatic EOC Current`: This switch enables or disables the function. When disabled, it will not limit the `Requested Charge Current (CCL)`.
- `Auto EOC Start Hour`: This selects the hour at which the charging window starts (default `0`).
- `Auto EOC Start Minute`: This selects the minute at which the charging window starts (default `0`).
- `Auto EOC Target Hour`: This selects the hour of the desired target time (`0` to `23`).
- `Auto EOC Target Minute`: This selects the minute of the desired target time.
- `Auto EOC Correction`: This increases or decreases the `Requested Charge Current (CCL)` and allows for correcting charger/inverter differences, for example if the inverter delivers less current than requested.
- `Auto EOC Capacity Modifier`: This allows to lower the target capacity for the calculation. If your battery `Capacity Remaining` does not reach `Battery Capacity` when 100% full, you can adjust the value here.
- `Auto EOC Increase Stop Hours`: When nearing the target time but the charge current can not be reached, the `Requested Charge Current (CCL)` will increase until it reaches the max. charge current. To avoid this, a time frame bevor the target time can be chosen in which the current will not be increased. E.g. if this option is set to 1 hour, the `Requested Charge Current (CCL)` is 40A and the time is between `Target Hour - 1 hour` and `Target Hour`, it will stay at 40A.
- `Auto EOC Increase Stop SoC`: Similar to `Auto EOC Increase Stop Hours`, this stops increasing the `Requested Charge Current (CCL)` when the `SoC` is equal or above the specified `SoC`. The maximum value is `98%` because the `Battery SoC` is clamped to `98%` until end-of-charge (this keeps some inverters from stopping charging when the SoC reaches 100%), so a higher threshold could never be reached before end-of-charge and the stop condition would never trigger.

Charging window: the function is active from the start time to the next target time. The window may cross midnight:

| Start | Target | Window |
|---|---|---|
| `0:00` (default) | `18:00` | `0:00` to `18:00`, daylight charging |
| `22:00` | `6:00` | `22:00` to `6:00` the next morning, night charging from the grid |
| `6:00` | `6:00` | Start = target: 24 hours, always active |

Outside the window the `Requested Charge Current (CCL)` is not limited by this function. The times follow the local time of the ESPHome device, including daylight saving time: a `22:00` to `6:00` window lasts 9 hours in the night the clocks go back.

The text sensor `Auto EOC Status` will show the current status of the function:
- `Stop: Disabled`: Function is disabled or capacity not available.
- `Stop: Float`: YamBMS currently in `Float` mode, not `Bulk`.
- `Stop: Time not valid`: The ESPHome device time is not valid.
- `Wait: Starts at hh:mm`: The current time is outside the charging window (and the grace period does not apply, see below).
- `Stop: Current above limit`: The required charge current is above the current charge limit.
- `Run: Current increase stopped`: Running, but no current increase because of `Auto EOC Increase Stop Hours` or `Auto EOC Increase Stop SoC`.
- `Run`: Working normally.
- `Run: Auto SoC Limit xx%`: Enabled, but reduced the target capacity by the value selected for `Auto SoC Limit`.
- `... (Grace period)`: Appended to a `Run` status when the target time has passed but the grace period is active (see below), e.g. `Run (Grace period)`.

Holding the current: The function never releases the `Requested Charge Current (CCL)` limit to the maximum while it still has a current to hold, as this would let the current spike back up. The last limited current is held instead in two situations:

- Grace period: normally the limit would be released as soon as the target time has passed. Instead, as long as there is a current being held, a one hour grace period applies: the function keeps holding the current at its last value for up to one hour past the target time so a battery that has not quite finished charges gently instead of spiking to the maximum. During this period the status is suffixed with ` (Grace period)`. The grace period ends one hour after the target time, after which the status changes to `Wait: Starts at hh:mm`, or to `Run` if the next charging window has already started. The grace period has priority over a window starting within this hour.
- Target capacity reached: when the battery has reached the target capacity (`Battery Capacity` adjusted by `Auto EOC Capacity Modifier`, and by `Auto SoC Limit` if active) before the target time, the calculated current would drop to `0A` and normally release the limit. Instead the last limited current is held until the charger switches to `Float`. Note that if the `Auto EOC Capacity Modifier` targets a capacity below `100%`, the function considers the battery "done" at that lower capacity.

The sensor `Auto EOC Current` will show the calculated charging current. Note that it is filtered by an EWMA filter with a default 3 minute delay.
That means that changes to the options or parameters are not immediately visible. This avoids that the `Requested Charge Current (CCL)` will fluctuate too much. It will show 0A when the function is disabled/stopped or there is no solution.

The function used to calculate the required charging current is very basic. The missing battery capacity (difference between `Battery Capacity` and `Capacity Remaining`) divided by the remaining hours. If `Auto SoC Limit` is active,
the configured limit value will be used to calculate the target capacity. It will be updated every minute, but afterwards filtered before it is used for `Requested Charge Current (CCL)`. That means it will adapt, but not take into account any special circumstances. For example if `Auto CCL` is enabled and required, the charge current may further be limited by `Auto CCL`. The target time may then not be reached exactly. To account for this, the parameter `Auto EOC Correction` can be used to increase the overall current a little to compensate for the lower end current.

Here is an example when the target time is set to 18:00. Starting at 00:00, the required current increases as the battery is discharged. When the battery starts charging as the sun is up, the required current stabilizes around 14A.
The current is increased at the end as it does not exactly hit its required charge, but at 17:30, the required current is stable because the parameter `Auto EOC Increase Stop Hours` was set to 0.5 hours, so it will not be increased anymore.
At about 18:08 the battery is 100% after a short balancing period.

![Image](../../images/YamBMS_Auto_EOC_Graph.png "YamBMS Auto EOC Graph")


## Auto SoC Limit

![Image](../../images/YamBMS_Auto_SoC_Limit.png "YamBMS Auto SoC Limit")

When to use: You want to charge your battery up to a specific SoC value.

This function allows to set a target SoC when charging. Upon reaching this limit, it can either switch to `Float`, limit the `Requested Charge Current (CCL)` or both.

There are some configuration options to adjust the behaviour:

- `Automatic SoC Limit`: This switch enables or disables the function.
- `Auto SoC Limit`: The SoC limit value.
- `Auto SoC Limit Mode`: The mode to use when the limit is reached.
- `Auto SoC Hysteresis`: Configurable hysteresis value when to stop limiting `Requested Charge Current (CCL)`.
- `Auto SoC Limit CCL`: The value that will be used for `Requested Charge Current (CCL)` when the limit is reached and `Auto SoC Limit` is set to `CCL` or `Float + CCL`.

The text sensor `Auto SoC Limit Status` will show the current status of the function:
- `Stop: Disabled`: Function is disabled.
- `Stop: Force Bulk active`: The `Force Bulk` switch is enabled, this function will not be enabled
- `Stop: Rebulk Days active`: `Rebulk Days` is `> 0` and last full charge was longer ago than the specified number of days, this function will not be enabled.
- `Stop: Not in Bulk/Float`: Charging status is not `Bulk` or `Float`, this function will not be enabled during `Cut-Off` or `Balancing`.
- `Stop: SoC limit reached`: The configured `SoC` limit was reached.
- `Wait: Reactivating at xx%`: The configured `SoC` limit was reached, now it waits until the SoC goes down to `Auto SoC Limit` - `Auto SoC Hysteresis`.
- `Run`: Function enabled, `SoC` limit not reached.

Modes:
- `Float`: Will set the charging mode from `Bulk` to `Float`. If already at `Float`, nothing will happen.
- `CCL`: Limits the `Requested Charge Current (CCL)` to the value set by `Auto SoC Limit CCL`. The limit follows the `Max Charge Current` while it is held, so it stays at `Auto SoC Limit CCL` when a pack rejoins the bank. The limit will be removed once the `SoC` is below `Auto SoC Limit` - `Auto SoC Hysteresis`.
- `Float + CCL`: Will use both previously described methods. However while the `Requested Charge Current (CCL)` will be removed, the charging mode will not be reset to `Bulk`. For this, `Rebulk SoC` is available.

Note: Some inverters may not like `0A` for `Requested Charge Current (CCL)`. `Auto SoC Limit CCL` allows to set a small value to effectively limit the charging process.

Example: 
- `Auto SoC Limit` is set to `80%`
- `Auto SoC Limit Mode` is set to `CCL`
- `Auto SoC Hysteresis` is set to `5%`

The current `SoC` is `70%`. When it reaches `80%` during charging, `Requested Charge Current (CCL)` is set to `Auto SoC Limit CCL`.
Afterwards the battery is then discharged, however `Requested Charge Current (CCL)` will stay at `Auto SoC Limit CCL` until `SoC` reaches 
`Auto SoC Limit` - `Auto SoC Hysteresis` = `80%` - `5%` = `75%`. Without this, the `SoC` would oscillate between
`79%` and `80%`, stressing components unnecessary.

## Auto CCL Current Taper

Optional Auto CCL package (`yambms_auto_ccl_current_taper.yaml`).

**1. Reach Bulk cleanly**  
Your inverter may stop short of or overshoot the configured `Bulk voltage`. Current Taper reduces `Requested Charge Current (CCL)` along a knee→bulk curve so the pack reaches bulk more cleanly.

**2. Hold at Bulk for balancing**  
At first bulk touch, CCL drops to **Balance Current** (e.g. `2A`–`3A`) and stays there while the session is active, so absorption is not allowed to race to zero and cut the balance window short. Absorption is moved **ahead of** Bulk (the knee→bulk curve) so enough amp-hours remain when Bulk is hit for a low-current balance hold.

The sweet spot is to charge hard enough that the pack is **not yet full** when Bulk is reached, but not so hard that it **never** gets fully charged at Balance Current. That takes some experimentation; a stable curve makes the result more repeatable day to day.

This package participates in the Auto CCL STEP pipeline and writes `var_auto_ccl_current_taper` (its own dedicated CCL slot). From the knee voltage to `Bulk voltage`, CCL is reduced along a curve from a starting C-rate to an ending C-rate (both × `Battery Capacity`). Knee Voltage min/max are set at boot from `cell count × chemistry` (same pattern as `Bulk voltage`); the 16S LFP placeholder default is `54.4V`.

By default the taper is linear with pack voltage. Optional YAML substitution `auto_ccl_ct_curve_exp` (default `1.0`) shapes the knee→bulk curve: `>1` drops faster early then longer tail; `<1` delays the taper then sharpens near bulk. Override at package include — compile-time only, no HA entity.

> [!IMPORTANT]
> Unlike `Auto CCL` (max cell vs BMS `OVP`), Current Taper uses **pack voltage** vs a user knee and YamBMS `Bulk voltage`.

Behaviour:

1. Below **Knee Voltage**: inactive — CCL unchanged (`auto_ccl_current_taper = 0`).
2. At knee (active): CCL follows the curve from **Knee C-Rate** × `Battery Capacity` down to **Bulk C-Rate** × `Battery Capacity`.
3. At first bulk touch, or if EOC occurs earlier: CCL drops to **Balance Current** (default `2A`) and stays there while the session is active.
4. Session ends when pack voltage falls `0.2V` below the knee (hysteresis), then the curve can start again on the next charge.

Configuration options (entities card names):

- **Current Taper**: Enables or disables the function.
- **Knee Voltage**: Pack voltage where tapering starts.
- **Knee C-Rate**: C-rate at the knee; × `Battery Capacity` for the starting CCL.
- **Knee Amps**: Capacity × Knee C-Rate (read-only).
- **Bulk C-Rate**: C-rate at bulk.
- **Bulk Amps**: Capacity × Bulk C-Rate (read-only).
- **Balance Current**: CCL while latched at bulk or after EOC (default `2A`). Keep this above `0.005C × Battery Capacity` (the Cut-Off current deadband) so the classic compensated Cut-Off path stays available; at or below that band, charge completion relies on the *fully charged at rest* signature only.

Other diagnostic sensors:

- `Auto CCL CT Voltage`: Smoothed pack voltage used by the curve. This minimizes how much CCL jumps around with changes in voltage.
- `Auto CCL CT Delta`: Pipeline CCL reduction applied (≤ `0A`).

Notes:

- Requires a correct `Battery Capacity`.
- Writes its own `var_auto_ccl_current_taper` slot.
- Can run alongside other Auto CCL functions; the pipeline takes the most restrictive reduction.
- If you taper toward near zero, you may also need a higher cut-off voltage or a longer cut-off timer to avoid an early `Cut-Off`.
- Pair with `Charger Offset V.` when the inverter undershoots bulk.

## Auto Balancer

When to use: Your balancer starts while the battery still takes a large charge current at the top of charge.

Near full charge, LFP cell voltages react strongly to current, and some cells react much more than others. Under `20-35A` a pack can show a cell spread of `50-75mV` that disappears once the current drops. A balancer running at that moment sees the wrong cells as the fullest and moves charge out of them. At rest these cells then sit lower than the others, and this repeats every day. The balancer's own start voltage and trigger cannot prevent it, because the cells reach these values under current anyway.

This function only allows balancing at low current:

- `|current|` above `Auto Balancer Stop Current` **and** max cell voltage at or above `Auto Balancer Active Voltage`: balancing is turned off immediately.
- `|current|` below `Auto Balancer Resume Current` for `Auto Balancer Resume Delay`: balancing is turned on again.
- In between: the last state is kept. The gap and the delay prevent flapping when clouds pass.

The resume check uses the absolute current averaged with a `60s` time constant. Near the end of charge the current often swings by a few amps every minute or two, for example when the CCL hunts around the highest cell voltage. With the raw current, each peak above the resume current would restart the resume delay, and balancing could stay blocked although the current is low on average. The cell readings follow the average current, not these short swings. The stop check uses the raw current, so a real current burst still blocks balancing at once. The time constant is the `auto_balancer_resume_tau` var of `bms_options_auto_balancer.yaml` (`'0'` = raw current).

Below the `Auto Balancer Active Voltage` the balancers stay below their own start voltage and do not run anyway. Blocking them there would only switch them on and off many times a day, and each switch is a write to the balancer settings, which the balancer may store in its flash memory. Set it a little below the lowest start voltage of the controlled balancers. A blocked battery is only released by the resume current, never by the voltage, so a max cell voltage that rises and falls with the current cannot make the switch flap.

The absolute current is used, so balancing is also blocked under heavy discharge near the top. The balancer's own start voltage, trigger and sleep voltage still apply on top of this function.

It works with external balancers (e.g. `JK/NEEY` active balancers) and with the internal balancer of a BMS, connected directly or through a node of the [multi-node RS485 modbus solution](YamBMS_multi-node_RS485_modbus_solution.md). One battery can control several balancers.

### Settings

These entities belong to the `YamBMS` device:

- `Auto Balancer`: enables or disables the function (default `off`).
- `Auto Balancer Stop Current`: default `8A`.
- `Auto Balancer Resume Current`: default `5A`. It is never used above the stop current.
- `Auto Balancer Resume Delay`: default `120s`.
- `Auto Balancer Active Voltage`: default `3.38V` (LFP). Balancing is only blocked when the max cell voltage of the battery is at or above this value. `0` blocks at any voltage. An unknown cell voltage (BMS offline) does not block.

These entities belong to each controlled `BMS` device:

- `Auto Balancer allowed`: `on` if balancing is allowed.
- `Auto Balancer status`: the state, the current source and the reason, for example `Off: Shunt current > 8 A`, `Off: BMS current avg < 5 A, waiting`, `On: Shunt current 5-8 A, hold` or `On: Shunt current > 8 A, max cell < 3.38 V`. `, EOC held` is added while the battery holds the end of charge (see below).

### End of charge

`YamBMS` only ends the charge in the `Cut-Off` phase when no battery is equalizing (see [Charging logic](Charging_logic.md)). A blocked balancer reports no balancing, so without care the charge could end while the current is still high, before the balancer gets its low current window. At float voltage most balancers then stay below their start voltage and do not run at all.

To prevent this, a battery counts as equalizing while its balancing is blocked by the `Auto Balancer` **and** the pack would balance. The references are the same as for `Fake Equalizing`:

- start: max cell voltage `>=` bulk voltage per cell **and** cell spread `>=` balance trigger voltage
- stop: max cell voltage `<` bulk voltage per cell `- 30mV` **or** cell spread `<` balance trigger voltage `- 2mV`

The `Cut-Off` timer then waits until the current is low, the balancer is allowed again and reports its own balancing state. The `EOC timer`, if enabled, still ends the charge at the latest. While the battery is held this way, the `YamBMS` charging status can show `Balancing`. This also applies to a charge started with `Force Bulk`, which hands over to the normal `Cut-Off` logic.

### Current source

If a `shunt_id` is given, the current of this shunt is used while the shunt is online and its `Combine enabled` switch is on. Otherwise the BMS current is used. The shunt must measure only this battery: a shunt shared by several batteries does not give the current of one battery.

If no current is available (BMS offline and no valid shunt), the last state is kept.

### Balance switches

- `Auto Balancer` on: each controlled switch follows `Auto Balancer allowed`. If the switch state differs from it (manual change, balancer reconnect, failed modbus write), the command is sent again every `30s`.
- `Auto Balancer` off: the controlled switches are turned on once and then left alone, so the balancers return to their own behaviour.

> [!WARNING]
> Do not use `bms_options_auto_balance_switch.yaml` on a switch controlled by the `Auto Balancer`, both would fight over the switch.

### Configuration

The global settings are part of `yambms.yaml`. For each battery add one `bms_options_auto_balancer.yaml` and one `bms_options_auto_balancer_switch.yaml` per balance switch to control, on the main `YamBMS` node:

```YAML
  # Battery 3, measured by Shunt 3, with an external balancer
  auto_balancer3: !include
    file: packages/bms/bms_options_auto_balancer.yaml
    vars:
      bms_id: '3'
      shunt_id: '3' # '0' or omitted = use the BMS current
  auto_balancer3_ext: !include
    file: packages/bms/bms_options_auto_balancer_switch.yaml
    vars:
      bms_id: '3'
      switch_id: 'balancer3_balance_switch' # external balancer
  auto_balancer3_int: !include
    file: packages/bms/bms_options_auto_balancer_switch.yaml
    vars:
      bms_id: '3'
      switch_id: 'bms3_balance_switch' # internal BMS balancer
```

The switch IDs are the same whether the balancer or BMS is connected directly or through a modbus node:

| Switch | Direct | Through a modbus node (main node) |
|---|---|---|
| `balancer<id>_balance_switch` | `balancer_sensors_JK_NEEY_BLE.yaml` | `balancer_modbus_client.yaml` |
| `bms<id>_balance_switch` | JK BMS packages with a balance switch | `bms_combine_modbus_client_balance_switch.yaml` in addition to `bms_combine_modbus_client.yaml` |

> [!NOTE]
> The JK UART (4G-GPS) and Basen BMS do not provide a balance switch.


## Inverter Heartbeat Monitoring

![Image](../../images/YamBMS_Inverter_Heartbeat.png "YamBMS_Inverter_Heartbeat")

This feature allows you to monitor the heartbeat of your inverter (time between two ACK 0x305). This is useful for troubleshooting purposes and should not remain enabled continuously.

This heartbeat must be regular and depends on the selected `CAN protocol` and the behavior of the inverter. If the heartbeat is not regular this can show a problem on the inverter side or an overloaded ESP32.

The `Deye` inverter sends an ACK `0x305` in response to the reception of a CAN frame `0x356`. Knowing that CAN frames are sent every `100ms` and that the CAN protocol `PYLON V1` has 6 CAN frames, the heartbeat of the `Deye` inverter is `600ms`.

> [!IMPORTANT]  
> Every `2h` Deye takes more than `3s` to respond and more than `5s` at midnight.
> This is what the `CANBUS Status` looks like when the `canbus_link_timer` is set to `3s`.

![Image](../../images/YamBMS_CANBUS_Status.png "YamBMS_CANBUS_Status")

## Diagnostic

Useful information for troubleshooting.

![Image](../../images/YamBMS_Diagnostic_1.png "YamBMS_Diagnostic 1")
![Image](../../images/YamBMS_Diagnostic_2.png "YamBMS_Diagnostic 2")
