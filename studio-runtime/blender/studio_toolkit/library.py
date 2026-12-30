"""Approved models from Sprite-studio, pinned to one commit, checked by hash and cached on this computer."""
import bpy, gzip, hashlib, json, os, urllib.request
from pathlib import Path
from .core import collection

__all__ = ["library_names", "library_file", "library_import"]
INDEX = json.loads(Path(__file__).with_name("library.json").read_text())
CACHE = Path(os.environ.get("STUDIO_ROOT", "C:/GameStudio")) / "Cache" / "blender" / "library"


def library_names():
    return sorted(INDEX["files"])


def library_file(name):
    path, sha = INDEX["files"][name]
    out = CACHE / sha / Path(path).name
    data = out.read_bytes() if out.exists() else None
    if data is None:
        url = f"https://raw.githubusercontent.com/{INDEX['source']}/{INDEX['commit']}/{path}"
        with urllib.request.urlopen(url, timeout=60) as r:
            data = r.read(64 << 20)
    if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != sha:
        raise ValueError(f"{name} does not match its approved version")
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        out.write_bytes(data)
    if out.suffix == ".gz":
        plain = out.with_suffix("")
        if not plain.exists():
            plain.write_bytes(gzip.decompress(data))
        return plain
    return out


def library_import(name, where=None, at=(0, 0, 0)):
    """Import an approved model. Returns its new objects."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(library_file(name)))
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.name.startswith("Icosphere") and not o.data.materials]:
        new.remove(o)                       # the importer's bone display shape, not part of the model
        for c in list(o.users_collection):
            c.objects.unlink(o)
    c = collection(where or name.replace("_", " ").capitalize())
    for o in new:
        for u in list(o.users_collection):
            u.objects.unlink(o)
        c.objects.link(o)
        if not o.parent:
            o.location = [a + b for a, b in zip(o.location, at)]
    return new
