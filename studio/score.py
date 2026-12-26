#!/usr/bin/env python3
"""Validate a 100-point build review. 90 releases; any open critical defect blocks."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

WEIGHTS = {"graphics_art": 20, "gameplay_fun": 20, "animation": 15, "performance": 10,
           "ui_ux": 10, "content_replay": 10, "stability": 10, "audio": 5}
MINIMUM = 90


def problems(card, root):
    found = []
    for key in ("build_sha256", "builder", "reviewer"):
        if not str(card.get(key, "")).strip():
            found.append(f"'{key}' is missing")
    if card.get("builder") and card.get("builder") == card.get("reviewer"):
        found.append("reviewer built this; an independent reviewer is required")
    apk = card.get("apk")
    if apk:
        path = (root / apk).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            found.append(f"apk not found: {apk}")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != card.get("build_sha256"):
            found.append("build_sha256 does not match the apk")
    total = 0
    cats = card.get("categories", {})
    for name, weight in WEIGHTS.items():
        item = cats.get(name, {})
        points = item.get("points")
        if type(points) not in (int, float) or not 0 <= points <= weight:
            found.append(f"{name}: points must be 0 to {weight}")
            continue
        total += points
        if not str(item.get("reason", "")).strip():
            found.append(f"{name}: no reason given")
        if not item.get("evidence"):
            found.append(f"{name}: no evidence")
        for ref in item.get("evidence", []):
            path = (root / ref).resolve()
            if not path.is_relative_to(root.resolve()) or not path.is_file() or not path.stat().st_size:
                found.append(f"{name}: evidence missing or empty: {ref}")
    critical = [d for d in card.get("defects", []) if d.get("severity") in ("P0", "P1", "critical")
                and d.get("status") != "fixed"]
    if "defects" not in card:
        found.append("'defects' list is missing (use [] if none)")
    for d in critical:
        found.append(f"open critical defect: {d.get('title', '?')}")
    if total < MINIMUM:
        found.append(f"total {total} is below {MINIMUM}")
    if not card.get("human_playtest"):
        found.append("'human_playtest' is missing (notes, or 'not available' with why)")
    return total, found


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("scorecard", type=Path)
    p.add_argument("--root", type=Path, default=Path("."))
    a = p.parse_args(argv)
    total, found = problems(json.loads(a.scorecard.read_text()), a.root)
    print(f"score {total}/100")
    for item in found:
        print("  - " + item)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
