#!/usr/bin/env python3
import argparse, json, subprocess, html, pathlib, datetime
argparse.ArgumentParser(description="Snapshot public repositories into hub/ (needs gh).").parse_args()
def api(path):
    return json.loads(subprocess.check_output(["gh","api",path],text=True))
repos=json.loads(subprocess.check_output(["gh","api","--paginate","--slurp","users/Slavs109/repos?per_page=100"],text=True))
rows=[]
for r in [r for page in repos for r in page if not r["fork"] and not r["archived"]]:
    name=r["full_name"]
    try:
        runs=api(f"repos/{name}/actions/runs?per_page=1")["workflow_runs"]
        run=runs[0] if runs else {}
        releases=api(f"repos/{name}/releases?per_page=10")
        release=next((x for x in releases if not x["draft"] and not x["prerelease"] and any(a["name"].endswith(".apk") for a in x["assets"])),{})
        rows.append(dict(name=name,url=r["html_url"],build=run.get("conclusion") or run.get("status","No runs"),run=run.get("html_url",""),release=release.get("tag_name","No APK release"),assets=[a["browser_download_url"] for a in release.get("assets",[]) if a["name"].endswith(".apk")]))
    except Exception as e:
        rows.append(dict(name=name,url=r["html_url"],build="Unavailable",run="",release="Unknown",assets=[]))
out=pathlib.Path("hub");out.mkdir(exist_ok=True)
out.joinpath("status.json").write_text(json.dumps(rows,indent=2))
e=html.escape
def link(url,label):
    return f'<a href="{e(url,quote=True)}">{e(label)}</a>' if url.startswith("https://github.com/") else e(label)
body="".join("<tr><td>"+link(r["url"],r["name"])+"</td><td>"+link(r["run"],r["build"])+"</td><td>"+e(r["release"])+"</td><td>"+" ".join(link(a,"APK") for a in r["assets"])+"</td></tr>" for r in rows)
out.joinpath("index.html").write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Developer Hub</title><style>body{font:16px system-ui;background:#111827;color:#eee;padding:24px}table{border-collapse:collapse;width:100%}td,th{padding:12px;border-bottom:1px solid #555;text-align:left}a{color:#93c5fd}</style><h1>Slavs109 Developer Hub</h1><p>Public repositories only. Snapshot: '+e(datetime.datetime.now(datetime.timezone.utc).isoformat())+'</p><table><tr><th>Repository</th><th>Latest workflow</th><th>APK release</th><th>Downloads</th></tr>'+body+'</table>')
