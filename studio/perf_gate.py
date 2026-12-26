#!/usr/bin/env python3
"""Check the emulator-diagnostics of android-apk.yml against a game's budgets.

A budget with no measurement fails: missing data is never a pass. Emulator
figures are for regressions only, not proof of speed on a phone.
"""
import argparse
import json
import re
import sys
from pathlib import Path

PATTERNS = {
    "max_janky_percent": ("*-rendering.txt", r"Janky frames:\s*\d+\s*\(([\d.]+)%\)"),
    "max_frame_p95_ms": ("*-rendering.txt", r"95th percentile:\s*(\d+)ms"),
    "max_pss_mb": ("*-memory.txt", r"TOTAL(?: PSS:)?\s+(\d+)"),
    "max_launch_ms": ("*-launch.txt", r"TotalTime:\s*(\d+)"),
}
SCALE = {"max_pss_mb": 1 / 1024}


def evaluate(folder, budgets, frames_min=300):
    found, measured = [], {}
    for name, limit in budgets.items():
        if name == "allowed_permissions":
            continue
        if name not in PATTERNS:
            found.append(f"unknown budget {name}")
            continue
        glob, pattern = PATTERNS[name]
        values = []
        for path in sorted(folder.glob(glob)):
            text = path.read_text(errors="replace")
            if glob == "*-rendering.txt":
                frames = re.search(r"Total frames rendered:\s*(\d+)", text)
                if not frames or int(frames[1]) < frames_min:
                    found.append(f"{path.name}: fewer than {frames_min} frames; frame figures not valid "
                                 "(game engines often bypass gfxinfo, use the engine's own profiler)")
                    continue
            values += [float(v) * SCALE.get(name, 1) for v in re.findall(pattern, text)[:1]]
        if not values:
            found.append(f"{name}: no measurement")
            continue
        measured[name] = round(max(values), 1)
        if measured[name] > limit:
            found.append(f"{name}: {measured[name]} over budget {limit}")
    return measured, found


def permissions(folder, allowed):
    files = sorted(folder.glob("*-permissions.txt"))
    if not files:
        return ["permissions: no report"]
    used = set()
    for path in files:
        used |= set(re.findall(r"uses-permission: name='([^']+)'", path.read_text()))
    return [f"permission not approved: {p}" for p in sorted(used - set(allowed))]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("diagnostics", type=Path)
    p.add_argument("budgets", type=Path)
    a = p.parse_args(argv)
    budgets = json.loads(a.budgets.read_text())
    measured, found = evaluate(a.diagnostics, budgets)
    if "allowed_permissions" in budgets:
        found += permissions(a.diagnostics, budgets["allowed_permissions"])
    print(json.dumps(measured, indent=2))
    for item in found:
        print("  - " + item)
    return 1 if found or not budgets else 0


if __name__ == "__main__":
    sys.exit(main())
