#!/usr/bin/env python3
"""Create an evidence inventory for a human/agent build review; never certify a release."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

MAX_FILES = 20000
MAX_XML = 5 * 1024 * 1024
KINDS = ("apk", "screenshots", "gameplay_video", "device_logs", "tests",
         "performance", "manifest", "signing_checksum", "other_reports")
CRASH = re.compile(r"FATAL EXCEPTION|ANR in |AndroidRuntime: FATAL|Fatal signal \d+",
                   re.IGNORECASE)

def inspect(root):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("evidence directory is not a directory")
    groups = {kind: [] for kind in KINDS}
    findings = []
    files = 0
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        if not path.resolve().is_relative_to(root):
            continue
        files += 1
        if files > MAX_FILES:
            raise ValueError("too many evidence files; provide a narrower directory")
        rel = path.relative_to(root).as_posix()
        name = path.name.lower()
        suffix = path.suffix.lower()
        low = rel.lower()
        tags = []
        if suffix == ".apk":
            tags.append("apk")
        if suffix in (".png", ".jpg", ".jpeg", ".webp"):
            tags.append("screenshots")
        if suffix in (".mp4", ".webm", ".mkv", ".mov"):
            tags.append("gameplay_video")
        if "logcat" in low or suffix == ".log":
            tags.append("device_logs")
            # This is a lead, not proof of an app crash; no raw log text is copied.
            try:
                with path.open("rb") as handle:
                    sample = handle.read(8 * 1024 * 1024)
                count = len(CRASH.findall(sample.decode("utf-8", errors="replace")))
                if count:
                    findings.append({"kind": "crash_or_anr_marker", "path": rel,
                                     "count": count, "status": "investigate"})
                if path.stat().st_size > len(sample):
                    findings.append({"kind": "log_scan_truncated", "path": rel,
                                     "status": "manual_review_required"})
            except OSError:
                findings.append({"kind": "unreadable_log", "path": rel,
                                 "status": "manual_review_required"})
        if suffix == ".xml" and ("test" in low or "junit" in low or "maestro" in low):
            tags.append("tests")
            try:
                if path.stat().st_size > MAX_XML:
                    raise ValueError("XML exceeds review limit")
                raw = path.read_bytes()
                if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
                    raise ValueError("DTD/entity declarations not accepted")
                node = ET.fromstring(raw)
                cases = list(node.iter("testcase"))
                if cases:
                    failed = sum(any(ch.tag in ("failure", "error") for ch in case) for case in cases)
                    skipped = sum(case.find("skipped") is not None for case in cases)
                    findings.append({"kind": "junit_observation", "path": rel, "cases": len(cases),
                                     "failed": failed, "skipped": skipped,
                                     "status": "investigate" if failed else "observed_not_certified"})
                else:
                    findings.append({"kind": "unrecognized_test_xml", "path": rel,
                                     "status": "manual_review_required"})
            except (OSError, ET.ParseError, ValueError):
                findings.append({"kind": "unreadable_test_xml", "path": rel,
                                 "status": "manual_review_required"})
        if any(s in low for s in ("meminfo", "gfxinfo", "perfetto", "benchmark", "frametime", "performance", "memory", "apk-sizes")):
            tags.append("performance")
        if "manifest" in name or "permissions" in name:
            tags.append("manifest")
        if any(s in name for s in ("sha256", "certificate", "signing", "apksigner")):
            tags.append("signing_checksum")
        if not tags and suffix in (".txt", ".json", ".xml", ".html", ".md"):
            tags.append("other_reports")
        for tag in tags:
            groups[tag].append({"path": rel, "bytes": path.stat().st_size})
    return {"inventory": groups, "observations": findings,
            "missing_categories": [kind for kind in KINDS[:-1] if not groups[kind]],
            "files_scanned": files, "status": "REVIEW_REQUIRED"}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidence_dir", type=Path, help="trusted local downloaded CI evidence")
    p.add_argument("--baseline", type=Path, help="optional separately downloaded comparable evidence")
    p.add_argument("--run-url", required=True, help="exact source Actions run URL")
    p.add_argument("--commit", required=True, help="exact build commit SHA")
    p.add_argument("--baseline-run-url", help="exact baseline run URL when --baseline is used")
    p.add_argument("--output", type=Path, required=True, help="JSON report outside evidence directories")
    a = p.parse_args()
    if not re.fullmatch(r"[0-9a-fA-F]{40}", a.commit):
        p.error("--commit must be a full 40-hex commit SHA")
    for url in [a.run_url, a.baseline_run_url] if a.baseline_run_url else [a.run_url]:
        if not re.fullmatch(r"https://github\.com/[^/]+/[^/]+/actions/runs/\d+/?", url):
            p.error("provide exact GitHub Actions run URL(s)")
    if bool(a.baseline) != bool(a.baseline_run_url):
        p.error("--baseline and --baseline-run-url must be used together")
    roots = [a.evidence_dir.resolve()] + ([a.baseline.resolve()] if a.baseline else [])
    if any(a.output.resolve().is_relative_to(root) for root in roots):
        p.error("--output must be outside evidence directories")
    report = {"source_run": a.run_url, "commit": a.commit,
              "current": inspect(a.evidence_dir),
              "disclaimer": "Inventory and heuristic observations only. No image interpretation, verified signing, app-specific crash attribution, performance verdict or release certification."}
    if a.baseline:
        report["baseline_run"] = a.baseline_run_url
        report["baseline"] = inspect(a.baseline)
        old = {x["path"]: x["bytes"] for x in report["baseline"]["inventory"]["apk"]}
        new = {x["path"]: x["bytes"] for x in report["current"]["inventory"]["apk"]}
        report["apk_size_comparison"] = [
            {"relative_path": name, "baseline_bytes": old[name], "current_bytes": new[name],
             "delta_bytes": new[name] - old[name], "status": "compare_equivalent_variants_manually"}
            for name in sorted(old.keys() & new.keys())]
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Evidence inventory written; manual/agent review required.")

if __name__ == "__main__":
    main()
