#!/usr/bin/env python3
"""Index, validate and preview an asset folder.

Each pack is a folder with pack.json: {"name","license","source","author","tags"}.
Writes index.json and preview.html. Fails on unknown licences or broken files.
"""
import argparse
import hashlib
import html
import json
import struct
import sys
from pathlib import Path
from urllib.parse import quote

ALLOWED = {"CC0-1.0", "CC-BY-4.0", "CC-BY-3.0", "MIT", "OFL-1.1", "owner-original"}
KINDS = {".png": "image", ".webp": "image", ".jpg": "image", ".svg": "image", ".glb": "model",
         ".gltf": "model", ".blend": "source", ".ogg": "audio", ".wav": "audio", ".gdshader": "shader",
         ".tres": "resource", ".ttf": "font"}


def inspect(path):
    data = path.read_bytes()
    info = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    error = None
    ext = path.suffix.lower()
    if not data:
        error = "empty file"
    elif data.startswith(b"version https://git-lfs"):
        error = "Git LFS pointer, content not downloaded"
    elif ext == ".png":
        if data[:8] != b"\x89PNG\r\n\x1a\n" or len(data) < 24:
            error = "not a PNG"
        else:
            info["width"], info["height"] = struct.unpack(">II", data[16:24])
    elif ext == ".glb":
        if data[:4] != b"glTF" or len(data) < 12 or struct.unpack("<I", data[8:12])[0] != len(data):
            error = "bad GLB header or length"
    elif ext == ".ogg" and data[:4] != b"OggS":
        error = "not an Ogg file"
    elif ext == ".wav" and data[:4] != b"RIFF":
        error = "not a WAV file"
    return info, error


def build(root):
    assets, errors, seen = [], [], {}
    for path in sorted(root.rglob("*")):
        if path.suffix.lower() not in KINDS or not path.is_file() or path.is_symlink():
            continue
        pack = next((d for d in path.parents if d.is_relative_to(root) and (d / "pack.json").is_file()), None)
        rel = path.relative_to(root).as_posix()
        meta = json.loads((pack / "pack.json").read_text()) if pack else {}
        if meta.get("license") not in ALLOWED or not meta.get("source"):
            errors.append(f"{rel}: no pack.json with an accepted license and a source")
        info, error = inspect(path)
        if error:
            errors.append(f"{rel}: {error}")
        if info["sha256"] in seen:
            info["duplicate_of"] = seen[info["sha256"]]
        seen.setdefault(info["sha256"], rel)
        assets.append({"path": rel, "kind": KINDS[path.suffix.lower()], "pack": meta.get("name"),
                       "license": meta.get("license"), "source": meta.get("source"),
                       "tags": meta.get("tags", []), **info})
    return assets, errors


def preview(assets):
    cells = []
    for a in assets:
        label = html.escape(f"{a['path']} | {a['license']}")
        img = f'<img loading="lazy" src="{quote(a["path"])}">' if a["kind"] == "image" else ""
        cells.append(f"<figure>{img}<figcaption>{label}</figcaption></figure>")
    return ('<!doctype html><meta charset="utf-8"><title>Assets</title><style>body{font:12px system-ui;'
            'display:flex;flex-wrap:wrap;gap:8px;background:#222;color:#eee}figure{width:180px}'
            'img{max-width:180px;max-height:180px}</style>' + "".join(cells))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("folder", type=Path)
    p.add_argument("--out", type=Path, help="write index.json and preview.html here (default: the folder)")
    p.add_argument("--find", help="print assets whose path or tags contain this word")
    a = p.parse_args(argv)
    assets, errors = build(a.folder)
    if a.find:
        for item in assets:
            if a.find.lower() in (item["path"] + " " + " ".join(item["tags"])).lower():
                print(item["path"], item["license"])
        return 0
    out = a.out or a.folder
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.json").write_text(json.dumps({"assets": assets, "errors": errors}, indent=1))
    (out / "preview.html").write_text(preview(assets))
    dupes = sum("duplicate_of" in x for x in assets)
    print(f"{len(assets)} assets, {dupes} duplicates, {len(errors)} errors")
    for e in errors[:20]:
        print("  - " + e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
