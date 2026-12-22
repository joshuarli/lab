"""Standalone lab telemetry ports with synthetic monitor files and command output."""

import hashlib
import inspect
import json
from pathlib import Path
import tempfile

import gate
import telemetry


def host_cases() -> list[list[str]]:
    ac = " Wattage = 94W\n Current = 3000mA"
    batt = "Now drawing from 'AC Power'\n -InternalBattery-0 80%; AC attached; not charging present: true"
    therm = ("Note: No thermal warning level has been recorded\n"
             "Note: No performance warning level has been recorded\n"
             "Note: No CPU power status has been recorded\n")
    gpu = '{"Device Utilization %"=1}'
    return [
        [ac, batt, therm, gpu],
        ["", "", "", ""],
        ["Model = C\n Wattage = 30\n", batt.replace("AC attached", "charging"), therm, "unknown"],
        [ac, batt.replace("AC attached", "discharging"), therm, gpu],
        [ac, batt.replace("AC attached", "unknown"), therm, gpu],
        [ac, batt.replace("AC Power", "Battery Power"), therm, gpu],
        [ac, batt.replace("80%", "101%"), therm.strip(), gpu],
        [ac, batt, therm + "CPU_Speed_Limit = 60", gpu],
        ["Wattage = 20.5W", batt.replace("AC attached;", "finishing charge present:"), "", gpu],
        [ac, batt.replace("80%; AC attached;", "0%; not charging;"), therm, gpu + " " + gpu.replace("=1", "=24")],
        [ac, batt.replace("80%; AC attached;", "100%; charged;"), therm, '"Device Utilization %" = 9junk'],
        ["Wattage = 18W\nWattage = 60W", batt + "\ndischarging", " " + therm, gpu],
    ]


def memory_cases() -> list[str]:
    first = dict(swap="total = 10240.00M  used = 601.50M", pressure_level="1", server_rss_kb=2097152,
                 server_footprint="x Footprint: 2048 MB", vm_stat="Swapouts:    234.", battery="power 95%; charging")
    last = dict(swap="used = 573.75M", pressure_level="1", vm_stat="Swapouts: 239.", battery="90%; discharging")
    middle = dict(swap="used = 705.75M", pressure_level="2", server_rss_kb=3145728,
                  server_footprint="Footprint: 30.25 GB", vm_stat="Swapouts: 237.", battery="84%;")
    rows = [
        [], [{}], [first], [first, middle, last], [first, last], [{}, middle, {}, first, {}],
        [dict(pressure_level="unavailable", server_footprint="unknown", swap="total = 2000M", battery="AC")],
        [dict(pressure_level="0", server_footprint="Footprint: 512 KB", server_rss_kb=0, battery="0%;")],
        [dict(vm_stat="Pageins: 120\nSwapouts:\t120."), {}, dict(vm_stat="Swapouts: 127.")],
        [dict(battery=f"{value}%; charging") for value in (100, 72, 99)],
        [dict(server_rss_kb=256, pressure_level=" 3"), dict(server_rss_kb=65536, pressure_level="12")],
        [dict(server_footprint="Footprint: 1 GB"), dict(server_footprint="Footprint: 1025 MB")],
    ]
    return ["".join(json.dumps(row) + "\n" for row in group) for group in rows]


def prepare(root: Path, entry: str, guide: str) -> tuple[Path, list[object]]:
    stage = root / entry
    stage.mkdir()
    helper = inspect.getsource(telemetry.battery_percent)
    if hashlib.sha256(helper.encode()).hexdigest() != "c261272e8c89d9e9f468dea27d01a5d16e3449d42b427da5f824801a786ec3b0":
        raise ValueError("battery helper changed")
    expected: list[object] = []
    if entry == "parse_host":
        source = inspect.getsource(gate.parse_host)
        digest = "09a6ad1b7c3ae721cf46b068adfe02aea5d0e694edc30b79212018e293fcc62f"
        contract = ("Export type HostSample = {ac_watts: Int?, battery_percent: Int?, on_ac: Bool, "
                    "thermal_clear: Bool, gpu_percent: Int?} and export proc parse_host(ac: Str, batt: Str, "
                    "therm: Str, gpu: Str) -> Result[HostSample, Error]. Inputs are ASCII command transcripts. "
                    "Parse them as supplied. Do not query the host.")
        cases = host_cases()
        expected.extend(gate.parse_host(*case) for case in cases)
    elif entry == "memory_summary":
        source = inspect.getsource(telemetry.memory_summary)
        digest = "60895a8d68eeb5b94249d2ff5ec50acc6cdbcfcbf3e6fa576518a9de9ae751ac"
        contract = ("Export type Memory = {samples: Int, peak_server_footprint_gib: Float?, peak_server_rss_gib: Float?, "
                    "swap_growth_mib: Float?, swapout_pages: Int?, max_pressure_level: Int?, "
                    "battery_percent_first_last: List[Int]?} and export proc memory_summary(monitor: Path) "
                    "-> Result[Memory, Error]. The file contains zero or more JSON objects, one per line. "
                    "All input fields are optional. server_rss_kb is an integer, all others are ASCII strings. "
                    "Numbers fit in signed 64 bits. Preserve the file and its directory.")
        helper += f"\nUNITS = {telemetry.UNITS!r}\n"
        cases = memory_cases()
        with tempfile.TemporaryDirectory(dir=stage) as tmp:
            monitor = Path(tmp) / "monitor.jsonl"
            for data in cases:
                monitor.write_text(data)
                expected.append(telemetry.memory_summary(monitor))
    else:
        raise ValueError("unknown telemetry operation")
    if hashlib.sha256(source.encode()).hexdigest() != digest:
        raise ValueError(f"{entry} reference changed")
    prompt = ("Port this Python function to a complete XSH module. No external commands. "
              + contract + "\n" + source + "\n" + helper + "\n" + guide)
    (stage / "prompt.md").write_text(prompt)
    (stage / "main.xsh").write_bytes((Path(__file__).with_name("xsh") / f"{entry}_driver.xsh").read_bytes())
    (stage / "input.json").write_text(json.dumps(cases))
    return stage, expected
