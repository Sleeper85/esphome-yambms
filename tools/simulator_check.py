#!/usr/bin/env python3
# YamBMS ( Yet another multi-BMS Merging Solution )
# GitHub : https://github.com/Sleeper85/esphome-yambms
# GPLv3, see LICENSE.
"""Check a run of YamBMS_LP_Simulator.yaml.

    python3 tools/simulator_check.py run.log

Reads the log of the program, splits it by scenario and prints, for each one, the status
timeline, the checks and the defects found. Exit code 0 when every check passes and every
defect is as expected, 1 otherwise.

The input is the trace written by YamBMS_LP_Simulator.yaml (`sim_trace`, `sim_soc`,
`sim_peak`, `sim`): change both together. Python standard library only.
"""

import math
import re
import sys

# Defects of the current version: True = present. A change that fixes one sets it to False
# in the same commit, so that the defect coming back makes the run fail.
EXPECTED_DEFECTS = {
    "F1": True,    # DCL toggling
    "F3": True,    # EOC during a BMS dropout
    "F4": True,    # Runner cell at OVP
    "F5": True,    # Back to Bulk from Cut-Off
    "#365": True,  # SoC flips near UVP
    "#375": True,  # Rebulk under load in Float
    "#377": True,  # Pack over its limit
    "#374": True,  # EOC while a pack charges
}

DEFECT_NAMES = {
    "F1": "DCL toggling",
    "F3": "EOC during a BMS dropout",
    "F4": "Runner cell at OVP",
    "F5": "Back to Bulk from Cut-Off",
    "#365": "SoC flips near UVP",
    "#375": "Rebulk under load in Float",
    "#377": "Pack over its limit",
    "#374": "EOC while a pack charges",
}

# Rows at the start of a scenario still show the state left by the previous one
SETTLE_S = 10

ANSI = re.compile(r"\x1b\[[0-9;]*m")
LINE = re.compile(r"^\[(?P<clock>[\d:]+)\]\[(?P<level>\w)\]\[(?P<tag>[\w.]+):\d+\]: (?P<msg>.*)$")
TRACE = re.compile(
    r"^t=\s*(?P<t>\d+) \| (?P<status>\S+)\s*\| (?P<scenario>.+?)\s*\| (?P<state>.*?)\s*\| "
    r"inv (?P<inv>.+?)\s*\| PV=\s*(?P<pv>\S+) V=\s*(?P<v>\S+) I=\s*(?P<i>\S+) \| "
    r"CVL=\s*(?P<cvl>\S+) CCL=\s*(?P<ccl>\S+) DCL=\s*(?P<dcl>\S+) DVL=\s*(?P<dvl>\S+) \| "
    r"YB SoC=\s*(?P<soc>\S+) comb=(?P<comb>\S+) eq=(?P<eq>\d) \| (?P<b1>B1 .+?) \| (?P<b2>B2 .+?) \| (?P<b3>B3 .+)$")
BMS = re.compile(
    r"^B(?P<n>\d) on=(?P<on>\d) soc=\s*(?P<soc>\S+) bsoc=\s*(?P<bsoc>\S+) I=\s*(?P<i>\S+) "
    r"lim=\s*(?P<lim>\S+) min=(?P<min>\S+) max=(?P<max>\S+) T=\s*(?P<t>\S+) e=(?P<e>-?\d+)$")


def num(x):
    try:
        return float(x)
    except ValueError:
        return math.nan


def mmss(t):
    return f"{int(t) // 60:02d}:{int(t) % 60:02d}"


class Scenario:
    def __init__(self, name):
        self.name = name
        self.rows = []
        self.soc_events = []    # (bms, from, to)
        self.peaks = []         # (bms, current, limit)

    def settled(self):
        return [r for r in self.rows if r["t"] >= SETTLE_S]

    def timeline(self):
        out, prev = [], None
        for r in self.settled():
            if r["status"] != prev:
                out.append((r["t"], r["status"]))
                prev = r["status"]
        return out


def parse(path):
    scenarios, order = {}, []
    errors, warnings, steps, settings, done = [], [], [], {}, False
    current = None
    with open(path, errors="replace") as f:
        for raw in f:
            m = LINE.match(ANSI.sub("", raw.rstrip("\n")))
            if not m:
                continue
            tag, msg, level = m["tag"], m["msg"], m["level"]
            if level == "E":
                errors.append(msg)
            elif level == "W":
                warnings.append(msg)
            if tag == "sim":
                if msg.startswith("Settings "):
                    settings = {k: float(v) for k, v in (kv.split("=") for kv in msg.split()[1:])}
                elif msg.startswith("Step "):
                    sm = re.match(r"Step (.+) \((\d+) min\)$", msg)
                    if sm:
                        steps.append(sm[1])
                elif msg == "Sequence done":
                    done = True
            elif tag == "demo" and msg.startswith("Scenario: "):
                name = msg[len("Scenario: "):]
                # A scenario restored at boot and run again later : keep the last run
                scenarios[name] = Scenario(name)
                if name in order:
                    order.remove(name)
                order.append(name)
                current = scenarios[name]
            elif tag == "sim_soc" and current:
                sm = re.match(r"BMS (\d) SoC (\S+) -> (\S+)$", msg)
                if sm:
                    current.soc_events.append((int(sm[1]), num(sm[2]), num(sm[3])))
            elif tag == "sim_peak" and current:
                sm = re.match(r"BMS (\d) current (\S+) A, limit (\S+) A$", msg)
                if sm:
                    current.peaks.append((int(sm[1]), num(sm[2]), num(sm[3])))
            elif tag == "sim_trace":
                tm = TRACE.match(msg)
                if not tm:
                    continue
                r = {k: tm[k] for k in ("status", "scenario", "state", "inv")}
                r["inv"] = r["inv"].strip()
                for k in ("t", "pv", "v", "i", "cvl", "ccl", "dcl", "dvl", "soc", "comb"):
                    r[k] = num(tm[k])
                r["eq"] = int(tm["eq"])
                r["bms"] = {}
                for key in ("b1", "b2", "b3"):
                    bm = BMS.match(tm[key])
                    if bm:
                        r["bms"][int(bm["n"])] = {k: num(bm[k]) for k in ("on", "soc", "bsoc", "i", "lim", "min", "max", "t", "e")}
                sc = scenarios.get(r["scenario"])
                if sc is not None:
                    sc.rows.append(r)
    return scenarios, order, errors, warnings, steps, settings, done


def persistent(rows, pred):
    """True when two consecutive rows match: one row may lag the state it follows."""
    return any(pred(a) and pred(b) for a, b in zip(rows, rows[1:]))


def bit(r, n, mask):
    e = r["bms"].get(n, {}).get("e", math.nan)
    return not math.isnan(e) and e >= 0 and (int(e) & mask)


# +----------------------------------------------------------------------------+
# | Checks: a failure makes the run fail                                        |
# +----------------------------------------------------------------------------+

def global_checks(sc, settings):
    rows, out = sc.settled(), []
    bulk = settings.get("bulk", math.inf)
    max_c = settings.get("max_charge", math.inf)
    max_d = settings.get("max_discharge", math.inf)
    out.append(("CVL at most the Bulk voltage",
                not any(r["cvl"] > bulk + 0.01 for r in rows if not math.isnan(r["cvl"]))))
    out.append(("CCL and DCL within 0 and their maximum",
                not any((r["ccl"] < 0 or r["ccl"] > max_c or r["dcl"] < 0 or r["dcl"] > max_d)
                        for r in rows if not (math.isnan(r["ccl"]) or math.isnan(r["dcl"])))))
    out.append(("NaN requests only with no BMS combined",
                not persistent(rows, lambda r: r["comb"] > 0 and (math.isnan(r["ccl"]) or math.isnan(r["dcl"])))))
    out.append(("No BMS combined : the inverter does not use the battery",
                not persistent(rows, lambda r: r["comb"] == 0 and r["inv"] != "No BMS link")))
    if sc.name != "Uneven parallel packs":    # #377
        out.append(("No BMS current above its limit", not sc.peaks))
    if sc.name != "Imbalanced pack":          # F4
        out.append(("No OVP or UVP", not any(bit(r, n, 0x6) for r in rows for n in (1, 2, 3))))
    return out


def scenario_checks(sc):
    rows, name = sc.settled(), sc.name
    statuses = [s for _, s in sc.timeline()]
    out = []
    if name == "Cloudy day":
        out.append(("Cut-Off reached", "Cut-Off" in statuses))
        out.append(("No EOC during the clouds", "Float" not in statuses))
    elif name == "Deep discharge":
        out.append(("Discharge voltage reached", any(r["inv"] == "Discharging (discharge voltage)" for r in rows)))
        out.append(("DCL at 0 A", any(r["dcl"] == 0 for r in rows)))
    elif name == "Cold":
        out.append(("CCL down to 0 A", any(r["ccl"] == 0 for r in rows)))
    elif name == "Hot":
        valid = [r for r in rows if not (math.isnan(r["ccl"]) or math.isnan(r["dcl"]))]
        out.append(("CCL derated", bool(valid) and min(r["ccl"] for r in valid) < max(r["ccl"] for r in valid)))
        out.append(("DCL derated", bool(valid) and min(r["dcl"] for r in valid) < max(r["dcl"] for r in valid)))
    elif name in ("BMS dropout", "NaN value"):
        faulty = [r for r in rows if "offline" in r["state"] or "NaN" in r["state"]]
        out.append(("BMS 2 out of the combination during the fault",
                    persistent(faulty, lambda r: r["comb"] == 2)))
        out.append(("3 BMS combined at the end", bool(rows) and rows[-1]["comb"] == 3))
    elif name == "All BMS dropout":
        out.append(("No BMS combined during the dropout", any(r["comb"] == 0 and r["inv"] == "No BMS link" for r in rows)))
        kept = True
        for a, b in zip(rows, rows[1:]):
            if a["comb"] > 0 and b["comb"] == 0:
                before = a["status"]
                after = next((x["status"] for x in rows if x["t"] > b["t"] and x["comb"] == 3), None)
                if after is not None and after != before:
                    kept = False
        out.append(("Status kept through the dropouts", kept))
    elif name == "BMS CCL 0 A":
        out.append(("BMS 2 still combined", not persistent(rows, lambda r: r["comb"] < 3)))
        # At most the max charge current of BMS 1 and BMS 3, 100 A each in the simulator YAML
        out.append(("CCL without BMS 2", bool(rows) and max(r["ccl"] for r in rows if not math.isnan(r["ccl"])) <= 200))
    elif name == "BMS dropout in Cut-Off":
        out.append(("Cut-Off reached", "Cut-Off" in statuses))
        out.append(("BMS 2 offline during the Cut-Off", any(r["comb"] == 2 and r["status"] == "Cut-Off" for r in rows)))
    return out


# +----------------------------------------------------------------------------+
# | Defects: present or absent, compared with EXPECTED_DEFECTS                  |
# +----------------------------------------------------------------------------+

def defects(scenarios):
    """code -> (present, detail), only for the defects whose scenario was run."""
    found = {}

    def transitions(sc):
        rows = sc.settled()
        return [(a, b) for a, b in zip(rows, rows[1:]) if a["status"] != b["status"]]

    sc = scenarios.get("Deep discharge")
    if sc:
        rows = sc.settled()
        first = next((k for k, r in enumerate(rows) if r["inv"] == "Discharging (discharge voltage)"), None)
        changes = 0
        if first is not None:
            tail = rows[first:]
            changes = sum(1 for a, b in zip(tail, tail[1:]) if a["dcl"] != b["dcl"])
        found["F1"] = (changes > 2, f"{changes} DCL changes after the discharge voltage")

    hits, ran = [], False
    for name in ("BMS dropout in Cut-Off", "BMS dropout"):
        sc = scenarios.get(name)
        if sc:
            ran = True
            hits += [f"{name} {mmss(b['t'])}" for a, b in transitions(sc) if b["status"] == "Float" and b["comb"] < 3]
    if ran:
        found["F3"] = (bool(hits), "Float with a BMS offline: " + (", ".join(hits) if hits else "never"))

    sc = scenarios.get("Imbalanced pack")
    if sc:
        ovp = [r for r in sc.settled() if bit(r, 2, 0x2)]
        found["F4"] = (bool(ovp), f"BMS 2 OVP from {mmss(ovp[0]['t'])} to {mmss(ovp[-1]['t'])}" if ovp else "no OVP")

    hits, ran = [], False
    for name in ("Cloudy day", "Heavy load in Float"):
        sc = scenarios.get(name)
        if sc:
            ran = True
            hits += [f"{name} {mmss(b['t'])} (SoC {b['soc']:.0f} %)" for a, b in transitions(sc)
                     if a["status"] == "Cut-Off" and b["status"] == "Bulk" and b["soc"] >= 95]
    if ran:
        found["F5"] = (bool(hits), "Cut-Off -> Bulk: " + (", ".join(hits) if hits else "never"))

    sc = scenarios.get("Weak cell discharge")
    if sc:
        per = {n: sum(1 for b, _, _ in sc.soc_events if b == n) for n in (1, 2, 3)}
        found["#365"] = (max(per.values()) >= 3, "SoC changes to or from 0 %: " + ", ".join(f"BMS {n} {c}" for n, c in per.items()))

    sc = scenarios.get("Heavy load in Float")
    if sc:
        hits = [mmss(b["t"]) for a, b in transitions(sc)
                if a["status"] == "Float" and b["status"] == "Bulk" and "heavy load" in b["state"]]
        found["#375"] = (bool(hits), "Float -> Bulk during the heavy load: " + (", ".join(hits) if hits else "never"))

    sc = scenarios.get("Uneven parallel packs")
    if sc:
        worst = max(sc.peaks, key=lambda p: abs(p[1]) / p[2], default=None)
        found["#377"] = (bool(sc.peaks), f"{len(sc.peaks)} s over the limit" +
                         (f", worst BMS {worst[0]} at {worst[1]:.1f} A for {worst[2]:.0f} A" if worst else ""))

    sc = scenarios.get("Uneven packs, end of charge")
    if sc:
        first = next((r for r in sc.settled() if r["status"] == "Float"), None)
        if first:
            cur = {n: b["i"] for n, b in first["bms"].items()}
            found["#374"] = (max(cur.values()) > 1.0, f"at Float ({mmss(first['t'])}): " +
                             " / ".join(f"BMS {n} {c:.1f} A" for n, c in sorted(cur.items())))
        else:
            found["#374"] = (False, "Float not reached")
    return found


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip())
        return 2
    scenarios, order, errors, warnings, steps, settings, done = parse(sys.argv[1])
    ok = True

    def line(passed, text):
        nonlocal ok
        ok &= passed
        print(f"  {'PASS' if passed else 'FAIL'}  {text}")

    print("== Run")
    line(not errors, f"no [E] line ({len(errors)})")
    if warnings:
        print(f"  info  {len(warnings)} [W] line(s), first: {warnings[0][:100]}")
    missing = [s for s in steps if s not in scenarios or not scenarios[s].rows]
    line(bool(steps) and not missing, "every scenario of the sequence ran" + (f", missing: {', '.join(missing)}" if missing else ""))
    line(done, "Sequence done")

    for name in order:
        sc = scenarios[name]
        if not sc.rows:
            continue
        print(f"== {name}")
        print("  status  " + ", ".join(f"{mmss(t)} {s}" for t, s in sc.timeline()))
        for text, passed in global_checks(sc, settings) + scenario_checks(sc):
            line(passed, text)

    print("== Defects")
    found = defects(scenarios)
    for code, expected in EXPECTED_DEFECTS.items():
        if code not in found:
            print(f"  ----  {code} {DEFECT_NAMES[code]}: not run")
            continue
        present, detail = found[code]
        match = (present == expected)
        verdict = "present" if present else "absent"
        if not match:
            verdict += " (expected " + ("present" if expected else "absent") + ")"
        line(match, f"{code} {DEFECT_NAMES[code]}: {verdict}. {detail}")

    print("== Result: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
