#!/usr/bin/env python3
"""Rank what needs attention across the registered repositories, from real GitHub data.

Order follows the studio priority list: broken build, security, stalled or conflicting work,
then missing evidence. Repositories the token cannot read are reported as unknown, never healthy.
"""
import argparse, datetime, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RANK = {"build-failed": 1, "security-failed": 2, "merge-conflict": 5, "stalled": 5, "unknown": 6, "no-builds": 7}
STALE_DAYS = 14


def fetch(repo):
    def api(path):
        return json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/{path}"], text=True,
                                                  stderr=subprocess.DEVNULL))
    try:
        return {"runs": api("actions/runs?per_page=30")["workflow_runs"],
                "pulls": [api(f"pulls/{p['number']}") for p in api("pulls?state=open&per_page=10")]}
    except (subprocess.CalledProcessError, OSError, KeyError, ValueError):
        return None


def findings(repo, data, now):
    if data is None:
        return [("unknown", "could not read this repository", "")]
    out, latest = [], {}
    for run in data["runs"]:  # newest first; only the newest per workflow and branch counts
        latest.setdefault((run["name"], run["head_branch"]), run)
    for (name, branch), run in latest.items():
        if run["conclusion"] == "failure":
            kind = "security-failed" if "security" in name.lower() else "build-failed"
            out.append((kind, f"{name} on {branch}", run["html_url"]))
    if not data["runs"]:
        out.append(("no-builds", "no workflow has run", ""))
    for pull in data["pulls"]:
        age = (now - datetime.datetime.fromisoformat(pull["updated_at"].replace("Z", "+00:00"))).days
        if pull.get("mergeable_state") == "dirty":
            out.append(("merge-conflict", f"PR #{pull['number']}", pull["html_url"]))
        elif age >= STALE_DAYS:
            out.append(("stalled", f"PR #{pull['number']} untouched for {age} days", pull["html_url"]))
    return out


def report(projects, data, now):
    rows = [{"repo": p["repo"], "priority": p["priority"], "kind": k, "detail": d, "url": u, "rank": RANK[k]}
            for p in projects for k, d, u in findings(p["repo"], data.get(p["repo"]), now)]
    return sorted(rows, key=lambda r: (r["rank"], r["priority"], r["repo"], r["detail"]))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, default=Path("hub"))
    a = p.parse_args(argv)
    projects = json.loads((ROOT / "studio/projects.json").read_text())
    rows = report(projects, {x["repo"]: fetch(x["repo"]) for x in projects},
                  datetime.datetime.now(datetime.timezone.utc))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "monitor.json").write_text(json.dumps(rows, indent=1))
    lines = [f"- {r['kind']}: {r['repo']}: {r['detail']} {r['url']}".rstrip() for r in rows]
    (a.out / "monitor.md").write_text("# Needs attention\n\n" + ("\n".join(lines) or "Nothing found.") + "\n")
    print((a.out / "monitor.md").read_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
