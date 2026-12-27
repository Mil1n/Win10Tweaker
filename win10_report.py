"""Read-only, local Windows compatibility inventory. Never changes Windows settings."""
import argparse
import json
import os
import platform
import sys
from pathlib import Path

FIELDS = ("os", "release", "build", "edition", "architecture", "logical_cpus")
SCHEMA_VERSION = 1

def snapshot():
    system = platform.system()
    if system != "Windows":
        raise RuntimeError("Run the inventory on Windows; --compare works on all platforms.")
    release = platform.release()
    build = platform.version()
    edition = None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            try:
                edition = str(winreg.QueryValueEx(key, "EditionID")[0])
            except OSError:
                pass
            for value in ("DisplayVersion", "ReleaseId"):
                try:
                    release = str(winreg.QueryValueEx(key, value)[0])
                    break
                except OSError:
                    continue
    except OSError:
        pass
    return {"schema": SCHEMA_VERSION, "os": system, "release": release, "build": build,
            "edition": edition, "architecture": platform.machine(), "logical_cpus": os.cpu_count()}

def validate(report):
    if not isinstance(report, dict) or report.get("schema") != SCHEMA_VERSION:
        raise ValueError("Unsupported report format.")
    if set(report) != set(FIELDS) | {"schema"}:
        raise ValueError("Unexpected report fields.")
    for key in FIELDS:
        value = report[key]
        if key == "logical_cpus":
            if value is not None and (type(value) is not int or value < 1):
                raise ValueError("Invalid CPU count.")
        elif value is not None and (not isinstance(value, str) or len(value) > 200):
            raise ValueError(f"Invalid value in {key}.")
    return report

def compare(before, after):
    validate(before)
    validate(after)
    return {key: {"before": before[key], "after": after[key]} for key in FIELDS if before[key] != after[key]}

def read_report(path):
    with path.open("rb") as stream:
        data = stream.read(65537)
    if len(data) > 65536:
        raise ValueError("Report is too large.")
    return validate(json.loads(data))

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--save", type=Path, help="Save a report to a new file (never overwrites).")
    action.add_argument("--compare", type=Path, nargs=2, metavar=("BEFORE", "AFTER"),
                        help="Compare existing inventory files locally.")
    args = parser.parse_args(argv)
    try:
        if args.compare:
            print(json.dumps(compare(*(read_report(p) for p in args.compare)), ensure_ascii=False, indent=2))
        else:
            report = validate(snapshot())
            data = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            if args.save:
                with args.save.open("x", encoding="utf-8") as file:
                    file.write(data)
                print("Report saved.")
            else:
                print(data, end="")
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
