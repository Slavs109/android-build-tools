#!/usr/bin/env python3
"""Searchable catalog and mandatory gates for GLB, glTF and PNG assets.

  catalog.py build game-assets            write game-assets/catalog.json
  catalog.py search game-assets knight --category characters --clip walk
  catalog.py validate game-assets         exit 1 if any asset is rejected

Licence and source come from the nearest pack.json (see assets.py).
"""
import argparse
import base64
import hashlib
import json
import math
import struct
import sys
import zlib
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import ALLOWED  # noqa: E402

# Mobile budgets per file. A category is the first folder inside a pack.
BUDGETS = {
    "default": {"triangles": 10000, "texture_px": 2048, "materials": 8, "bones": 75,
                "min_size": 0.02, "max_size": 100.0},
    "characters": {"triangles": 8000},
    "animals": {"triangles": 3000},
}
NOT_CHECKED = ["topology (manifold, degenerate faces, normals)", "clipping and self-intersection",
               "collision shapes", "LOD levels", "visual consistency and art style",
               "deformation and animation quality", "full glTF specification conformance"]
STYLE_TAGS = {"lowpoly", "pixel", "pixelart", "toon", "painterly", "realistic", "pbr", "voxel", "paper"}
FORMATS = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


class Broken(Exception):
    pass


def at(seq, index, what):
    """seq[index] that refuses negative, missing and non-integer references."""
    if type(index) is not int or not 0 <= index < len(seq):
        raise Broken(f"broken reference: {what} {index!r}")
    return seq[index]


def png_size(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise Broken("not a PNG")
    pos, size, pixels = 8, None, False
    while pos + 12 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 12 + length
        if end > len(data) or zlib.crc32(data[pos + 4:end - 4]) != struct.unpack(">I", data[end - 4:end])[0]:
            raise Broken("PNG is truncated or has a bad chunk checksum")
        if kind == b"IHDR" and length == 13:
            size = struct.unpack(">II", data[pos + 8:pos + 16])
        pixels = pixels or kind == b"IDAT"
        if kind == b"IEND":
            if not size or not all(size) or not pixels:
                break
            return size
        pos = end
    raise Broken("PNG is incomplete")


def jpeg_size(data):
    pos = 2
    while data[:2] == b"\xff\xd8" and pos + 9 <= len(data) and data[pos] == 0xFF:
        marker, length = data[pos + 1], struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + length
    raise Broken("unreadable embedded image")


class Gltf:
    def __init__(self, path, root):
        self.path, self.root, self.files = path, root.resolve(), {}
        data = path.read_bytes()
        binary = None
        if path.suffix.lower() == ".glb":
            if len(data) < 20 or data[:4] != b"glTF" or struct.unpack("<II", data[4:12]) != (2, len(data)):
                raise Broken("bad GLB header or length")
            pos, chunks = 12, []
            while pos + 8 <= len(data):
                length, kind = struct.unpack("<I4s", data[pos:pos + 8])
                if pos + 8 + length > len(data):
                    raise Broken("GLB chunk runs past the end of the file")
                chunks.append((kind, data[pos + 8:pos + 8 + length]))
                pos += 8 + length
            if not chunks or chunks[0][0] != b"JSON":
                raise Broken("GLB has no JSON chunk")
            text = chunks[0][1]
            binary = next((c for k, c in chunks[1:] if k == b"BIN\0"), None)
        else:
            text = data
        self.json = json.loads(text)
        if str(self.json.get("asset", {}).get("version", "")).split(".")[0] != "2":
            raise Broken("not glTF 2")
        packed = {"KHR_draco_mesh_compression", "EXT_meshopt_compression"}
        if packed & set(self.json.get("extensionsUsed", [])):
            raise Broken("compressed geometry cannot be verified")
        self.buffers = []
        for i, buffer in enumerate(self.json.get("buffers", [])):
            blob = self.uri(buffer["uri"]) if "uri" in buffer else (binary if i == 0 else None)
            if blob is None or len(blob) < buffer["byteLength"]:
                raise Broken(f"broken reference: buffer {i} is missing or short")
            self.buffers.append(blob[:buffer["byteLength"]])
        self.cache = {}

    def get(self, kind, index):
        return at(self.json.get(kind, []), index, kind)

    def uri(self, uri):
        if uri.startswith("data:"):
            return base64.b64decode(uri.split(",", 1)[1], validate=True)
        target = (self.path.parent / unquote(uri)).resolve()
        if ":" in uri or not target.is_relative_to(self.root) or not target.is_file():
            raise Broken(f"broken reference: {uri}")
        data = target.read_bytes()
        self.files[target.relative_to(self.root).as_posix()] = data
        return data

    def view(self, index):
        view = self.get("bufferViews", index)
        blob = at(self.buffers, view["buffer"], "buffer")
        start, length = view.get("byteOffset", 0), view["byteLength"]
        if start < 0 or length < 0 or start + length > len(blob):
            raise Broken(f"broken reference: bufferView {index} runs past its buffer")
        return blob[start:start + length], view.get("byteStride")

    def read(self, index):
        """Accessor values as a list of tuples, normalized integers converted to floats."""
        if index in self.cache:
            return self.cache[index]
        acc = self.get("accessors", index)
        if "sparse" in acc or "bufferView" not in acc:
            raise Broken(f"accessor {index} is sparse or empty and cannot be verified")
        fmt, width, count = FORMATS[acc["componentType"]], WIDTHS[acc["type"]], acc["count"]
        if acc["type"] in ("MAT2", "MAT3") and fmt != "f":
            raise Broken(f"accessor {index}: padded matrix type cannot be verified")
        blob, stride = self.view(acc["bufferView"])
        item = struct.calcsize(fmt) * width
        stride, start = stride or item, acc.get("byteOffset", 0)
        if count < 1 or start < 0 or stride < item or start + stride * (count - 1) + item > len(blob):
            raise Broken(f"broken reference: accessor {index} runs past its bufferView")
        unpack = struct.Struct(f"<{width}{fmt}").unpack_from
        values = [unpack(blob, start + i * stride) for i in range(count)]
        if fmt == "f" and not all(math.isfinite(v) for row in values for v in row):
            raise Broken(f"accessor {index} holds NaN or infinity")
        if acc.get("normalized") and fmt != "f":
            top = (1 << (8 * struct.calcsize(fmt) - fmt.islower())) - 1
            values = [tuple(max(v / top, -1.0) for v in row) for row in values]
        self.cache[index] = values
        return values


def multiply(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def local_matrix(node):
    if "matrix" in node:
        m = node["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    s, t = node.get("scale", [1, 1, 1]), node.get("translation", [0, 0, 0])
    rot = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
           [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
           [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[rot[r][c] * s[c] for c in range(3)] + [t[r]] for r in range(3)] + [[0, 0, 0, 1]]


def world_matrices(g):
    nodes = g.json.get("nodes", [])
    parent = {}
    for i, node in enumerate(nodes):
        for child in node.get("children", []):
            at(nodes, child, "child node")
            if child in parent:
                raise Broken("node has two parents")
            parent[child] = i
    out = []
    for i in range(len(nodes)):
        matrix, up, seen = local_matrix(nodes[i]), i, {i}
        while up in parent:
            up = parent[up]
            if up in seen:
                raise Broken("node hierarchy has a cycle")
            seen.add(up)
            matrix = multiply(local_matrix(nodes[up]), matrix)
        out.append(matrix)
    return out


def texture_slots(material):
    """Every {"index": n, ...} texture reference in a material, extensions included."""
    for key, value in material.items():
        if isinstance(value, dict):
            if key.endswith("Texture") and "index" in value:
                yield value
            else:
                yield from texture_slots(value)


def read_model(path, root):
    """Return (facts, errors) for a .glb or .gltf file."""
    g = Gltf(path, root)
    j, errors = g.json, []
    for i in range(len(j.get("bufferViews", []))):
        g.view(i)

    textures = []
    for i, image in enumerate(j.get("images", [])):
        data = g.uri(image["uri"]) if "uri" in image else g.view(image.get("bufferView"))[0]
        size = png_size(data) if data[:4] == b"\x89PNG" else jpeg_size(data)
        textures.append({"name": image.get("name") or f"image{i}", "width": size[0], "height": size[1],
                         "bytes": len(data)})
    for texture in j.get("textures", []):
        g.get("images", texture.get("source"))
    materials = j.get("materials", [])
    for material in materials:
        for slot in texture_slots(material):
            g.get("textures", slot["index"])

    joints = []
    for skin in j.get("skins", []):
        for node in skin["joints"]:
            joints.append(g.get("nodes", node).get("name") or f"node{node}")
        if not skin["joints"]:
            errors.append("skin has no joints")
        if "inverseBindMatrices" in skin and len(g.read(skin["inverseBindMatrices"])) < len(skin["joints"]):
            errors.append("skin has fewer bind matrices than joints")
    bones = sorted(set(joints))

    clips = []
    for i, clip in enumerate(j.get("animations", [])):
        clips.append(clip.get("name") or f"animation{i}")
        for channel in clip["channels"]:
            sampler = at(clip["samplers"], channel["sampler"], "animation sampler")
            if "node" in channel["target"]:
                g.get("nodes", channel["target"]["node"])
            g.read(sampler["input"])
            g.read(sampler["output"])

    worlds = world_matrices(g)
    instances = [(n["mesh"], n.get("skin"), worlds[i]) for i, n in enumerate(j.get("nodes", [])) if "mesh" in n]
    placed = {mesh for mesh, _, _ in instances}
    identity = local_matrix({})
    instances += [(i, None, identity) for i in range(len(j.get("meshes", []))) if i not in placed]
    triangles = vertices = 0
    low, high = [math.inf] * 3, [-math.inf] * 3
    for mesh_index, skin_index, matrix in instances:
        skin = None if skin_index is None else g.get("skins", skin_index)
        if skin is not None:
            matrix = identity  # glTF ignores the node transform of a skinned mesh
        mesh = g.get("meshes", mesh_index)
        for prim in mesh["primitives"]:
            attrs = prim["attributes"]
            positions = g.read(attrs["POSITION"])
            count = len(positions)
            if any(len(g.read(a)) != count for a in attrs.values()):
                errors.append("vertex attributes differ in length")
                continue
            used = count
            if "indices" in prim:
                indices = [row[0] for row in g.read(prim["indices"])]
                used = len(indices)
                if max(indices) >= count or min(indices) < 0:
                    errors.append("broken reference: index beyond the vertex list")
            mode = prim.get("mode", 4)
            tris = used // 3 if mode == 4 else max(used - 2, 0) if mode in (5, 6) else 0
            if not tris:
                errors.append("primitive has no triangles")
            triangles += tris
            vertices += count
            if "material" in prim:
                for slot in texture_slots(g.get("materials", prim["material"])):
                    name = f"TEXCOORD_{slot.get('texCoord', 0)}"
                    if name not in attrs:
                        errors.append(f"textured mesh without UVs ({name})")
            if skin is not None:
                errors += check_weights(g, attrs, count, len(skin["joints"]))
            elif "JOINTS_0" in attrs:
                errors.append("mesh has joint data but no skin")
            box = [(min(c), max(c)) for c in zip(*positions)]
            for corner in ((box[0][a], box[1][b], box[2][c]) for a in (0, 1) for b in (0, 1) for c in (0, 1)):
                for axis in range(3):
                    value = sum(matrix[axis][k] * corner[k] for k in range(3)) + matrix[axis][3]
                    low[axis], high[axis] = min(low[axis], value), max(high[axis], value)
    if not triangles:
        errors.append("no triangle geometry")
    size = [round(h - lo, 3) if h >= lo else 0.0 for lo, h in zip(low, high)]
    facts = {"triangles": triangles, "vertices": vertices, "materials": len(materials), "textures": textures,
             "size_m": size, "bones": len(bones),
             "skeleton_id": hashlib.sha256("\n".join(bones).encode()).hexdigest()[:16] if bones else None,
             "animations": sorted(clips)}
    return facts, sorted(set(errors)), g.files


def check_weights(g, attrs, count, joint_count):
    sets = sorted(k[7:] for k in attrs if k.startswith("JOINTS_"))
    if not sets or any(f"WEIGHTS_{n}" not in attrs for n in sets):
        return ["skinned mesh without joints and weights"]
    totals, errors = [0.0] * count, set()
    for n in sets:
        for v, (joints, weights) in enumerate(zip(g.read(attrs[f"JOINTS_{n}"]), g.read(attrs[f"WEIGHTS_{n}"]))):
            for joint, weight in zip(joints, weights):
                if weight < 0 or weight > 1.001:
                    errors.add("skin weight outside 0..1")
                if weight > 0 and not 0 <= joint < joint_count:
                    errors.add("broken reference: joint index beyond the skin")
                totals[v] += weight
    if any(abs(t - 1) > 0.01 for t in totals):
        errors.add("skin weights are not normalized")
    return sorted(errors)


def find_pack(path, root):
    return next((d for d in path.parents if d.is_relative_to(root) and (d / "pack.json").is_file()), None)


def entry(path, root, budgets):
    rel = path.relative_to(root).as_posix()
    errors, meta, pack = [], {}, find_pack(path, root)
    if pack:
        try:
            meta = json.loads((pack / "pack.json").read_text())
        except ValueError:
            errors.append("pack.json is not valid JSON")
    licence, source = meta.get("license"), meta.get("source")
    if licence not in ALLOWED:
        errors.append(f"license not accepted: {licence!r}")
    if not source:
        errors.append("no source in pack.json")
    if str(licence).startswith("CC-BY") and not (meta.get("author") or meta.get("attribution")):
        errors.append("attribution licence without author or attribution")
    parts = path.relative_to(pack or root).parts
    category = parts[0] if len(parts) > 1 else "uncategorized"
    preview = path if path.suffix.lower() == ".png" else path.with_suffix(".png")
    tags = meta.get("tags", [])
    data = path.read_bytes()
    facts = {"triangles": 0, "vertices": 0, "materials": 0, "textures": [], "size_m": None, "bones": 0,
             "skeleton_id": None, "animations": []}
    files = {}
    try:
        if path.is_symlink():
            raise Broken("symlinks are not catalogued")
        if data.startswith(b"version https://git-lfs"):
            raise Broken("Git LFS pointer, content not downloaded")
        if path.suffix.lower() == ".png":
            width, height = png_size(data)
            facts["textures"] = [{"name": path.name, "width": width, "height": height, "bytes": len(data)}]
        else:
            facts, found, files = read_model(path, root)
            errors += found
    except Broken as error:
        errors.append(str(error))
    except (KeyError, IndexError, TypeError, ValueError, AttributeError, struct.error, RecursionError) as error:
        errors.append(f"malformed file: {type(error).__name__}: {error}")

    limit = {**budgets["default"], **budgets.get(category, {})}
    for name in ("triangles", "materials", "bones"):
        if facts[name] > limit[name]:
            errors.append(f"{name} {facts[name]} over mobile budget {limit[name]}")
    for t in facts["textures"]:
        if max(t["width"], t["height"]) > limit["texture_px"]:
            errors.append(f"texture {t['name']} {t['width']}x{t['height']} over mobile budget {limit['texture_px']}px")
    if facts["size_m"] and not limit["min_size"] <= max(facts["size_m"]) <= limit["max_size"]:
        errors.append(f"largest dimension {max(facts['size_m'])} m outside "
                      f"{limit['min_size']}..{limit['max_size']} m")

    digest = hashlib.sha256(data)
    for name in sorted(files):
        digest.update(f"\0{name}\0".encode() + hashlib.sha256(files[name]).digest())
    return {"id": rel, "category": category, "kind": "texture" if path.suffix.lower() == ".png" else "model",
            "preview": preview.relative_to(root).as_posix() if preview.is_file() else None,
            "pack": meta.get("name"), "license": licence, "source": source, "author": meta.get("author"),
            "art_style": meta.get("art_style") or " ".join(t for t in tags if t in STYLE_TAGS) or None,
            "tags": tags, **facts, "bytes": len(data) + sum(map(len, files.values())),
            "depends": sorted(files), "sha256": digest.hexdigest(), "version": digest.hexdigest()[:12],
            "errors": errors}


def build(root, budgets=BUDGETS):
    root = root.resolve()
    entries = [entry(p, root, budgets) for p in sorted(root.rglob("*"))
               if p.suffix.lower() in (".glb", ".gltf", ".png") and p.is_file()]
    return {"schema": 1, "budgets": budgets, "not_checked": NOT_CHECKED, "assets": entries}


def search(assets, words=(), category=None, skeleton=None, clip=None, max_triangles=None):
    out = []
    for a in assets:
        text = " ".join([a["id"], a["category"], a["art_style"] or "", *a["tags"], *a["animations"]]).lower()
        if (all(w.lower() in text for w in words)
                and (not category or a["category"] == category)
                and (not skeleton or a["skeleton_id"] == skeleton)
                and (not clip or any(clip.lower() in c.lower() for c in a["animations"]))
                and (max_triangles is None or a["triangles"] <= max_triangles)):
            out.append(a)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("build", "search", "validate"):
        cmd = sub.add_parser(name)
        cmd.add_argument("folder", type=Path)
        if name == "build":
            cmd.add_argument("--out", type=Path, help="default: FOLDER/catalog.json")
        if name == "search":
            cmd.add_argument("words", nargs="*")
            cmd.add_argument("--category")
            cmd.add_argument("--skeleton", help="skeleton id, to find compatible rigs and clips")
            cmd.add_argument("--clip", help="part of an animation name")
            cmd.add_argument("--max-triangles", type=int)
    a = p.parse_args(argv)
    if not a.folder.is_dir():
        print(f"not a folder: {a.folder}", file=sys.stderr)
        return 2
    catalog = build(a.folder)
    rejected = [x for x in catalog["assets"] if x["errors"]]
    if a.command == "search":
        found = search(catalog["assets"], a.words, a.category, a.skeleton, a.clip, a.max_triangles)
        for x in found:
            print(x["id"], x["license"], f"tris={x['triangles']}", f"skeleton={x['skeleton_id'] or '-'}",
                  "REJECTED" if x["errors"] else "")
        print(f"{len(found)} found")
        return 0
    if a.command == "build":
        out = a.out or a.folder / "catalog.json"
        out.write_text(json.dumps(catalog, indent=1) + "\n")
    print(f"{len(catalog['assets'])} assets, {len(rejected)} rejected")
    for x in rejected:
        for error in x["errors"]:
            print(f"  - {x['id']}: {error}")
    if a.command == "validate":
        print("Not automated, review by hand: " + "; ".join(NOT_CHECKED))
    return 1 if rejected or not catalog["assets"] else 0


if __name__ == "__main__":
    sys.exit(main())
