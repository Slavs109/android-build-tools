#!/usr/bin/env python3
"""Structural preflight only; this cannot evaluate visual quality or authenticate reviewers."""
import argparse
import json
import re
from pathlib import Path

PROFILE = Path(__file__).resolve().parents[1] / "game-assets/styles/semi-realistic-3d-chibi-fantasy.json"
HEX = re.compile(r"^[0-9a-f]{64}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
RUBRIC = ("anatomy", "material", "silhouette", "deformation", "environment_coherence", "readability", "polish")


def check(report, profile, promotion=False):
    errors = []
    def require(ok, name):
        if not ok:
            errors.append(name)
    def present(value):
        return isinstance(value, str) and bool(value.strip())
    def number(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    def mapping(value):
        return value if isinstance(value, dict) else {}
    require(report.get("style_id") == profile["id"], "style_id")
    require(report.get("style_version") == profile["version"], "style_version")
    require(present(report.get("asset_id")), "asset_id")
    category = report.get("category")
    categories = profile["categories"]
    require(isinstance(category, str) and category in categories, "category")
    bounds = categories.get(category, {}) if isinstance(category, str) else {}
    source = mapping(report.get("source"))
    for key in ("repository", "path", "license"):
        require(present(source.get(key)), f"source.{key}")
    require(bool(COMMIT.fullmatch(str(source.get("commit")))), "source.commit")
    require(bool(HEX.fullmatch(str(source.get("sha256")))), "source.sha256")
    metrics = mapping(report.get("metrics"))
    if category == "humanoid":
        head = metrics.get("head_ratio")
        require(number(head) and profile["head_ratio"]["min"] <= head <= profile["head_ratio"]["max"], "metrics.head_ratio outside 3–4")
    for lod in ("standard", "close"):
        k = f"{lod}_triangle_limit"
        if k in bounds:
            n = metrics.get(f"{lod}_triangles")
            require(type(n) is int and 0 < n <= bounds[k], f"metrics.{lod}_triangles exceeds or lacks profile limit")
    evidence = mapping(report.get("evidence"))
    for key in ("engine_import", "game_camera_capture", "material_check"):
        require(present(evidence.get(key)), f"evidence.{key}")
    require(bool(HEX.fullmatch(str(evidence.get("capture_sha256")))), "evidence.capture_sha256")
    if category in ("humanoid", "animal", "creature", "animation"):
        require(present(evidence.get("rig_deformation")), "evidence.rig_deformation")
    require(present(report.get("builder")), "builder")
    if promotion:
        require(present(evidence.get("mobile_profile")), "evidence.mobile_profile")
        builder, reviewer = report.get("builder"), report.get("reviewer")
        require(present(reviewer) and present(builder) and builder.strip().casefold() != reviewer.strip().casefold(), "independent reviewer")
        scores = mapping(report.get("scores"))
        for k in RUBRIC:
            row = mapping(scores.get(k))
            score = row.get("score")
            # Category-dependent nonapplicability must be an explicit reviewer finding.
            optional = (k in ("anatomy", "deformation") and category not in ("humanoid", "animal", "creature", "animation"))
            require((optional and score == "not_applicable" or type(score) is int and profile["independent_review_min_score"] <= score <= 5) and present(row.get("evidence")), f"scores.{k}")
        require(report.get("blocking_findings") == [], "unresolved blockers")
        owner = mapping(report.get("owner_approval"))
        require(owner.get("decision") == "approved" and present(owner.get("evidence")), "owner approval evidence")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--promotion", action="store_true", help="require independent and owner approval records")
    args = parser.parse_args()
    try:
        report = json.loads(args.report.read_text())
        profile = json.loads(PROFILE.read_text())
        errors = check(report, profile) if not args.promotion else check(report, profile, True)
    except (OSError, ValueError, TypeError, AttributeError) as error:
        print(f"Invalid review: {error}")
        return 2
    for error in errors:
        print("FAIL:", error)
    if errors:
        return 1
    print("Structural preflight passed; visual quality/approval authenticity still require inspection.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
