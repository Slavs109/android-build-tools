import contextlib, importlib.util, io, json, struct, tempfile, unittest, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("catalog", ROOT / "studio" / "catalog.py")
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


def png(width=4, height=4):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\0")) + chunk(b"IEND", b""))


def glb(uv=True, weights=(1, 0, 0, 0), joint=0, index=2, scale=1.0, tris=1, image=None, skinned=True):
    blob, views, accessors = b"", [], []

    def view(data):
        nonlocal blob
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob += data + b"\0" * (-len(data) % 4)
        return len(views) - 1

    def accessor(fmt, component, kind, rows):
        data = b"".join(struct.pack("<" + fmt, *r) for r in rows)
        accessors.append({"bufferView": view(data), "componentType": component, "type": kind, "count": len(rows)})
        return len(accessors) - 1

    attrs = {"POSITION": accessor("3f", 5126, "VEC3", [(0, 0, 0), (scale, 0, 0), (0, scale, 0)])}
    if uv:
        attrs["TEXCOORD_0"] = accessor("2f", 5126, "VEC2", [(0, 0), (1, 0), (0, 1)])
    if skinned:
        attrs["JOINTS_0"] = accessor("4B", 5121, "VEC4", [(joint, 0, 0, 0)] * 3)
        attrs["WEIGHTS_0"] = accessor("4f", 5126, "VEC4", [weights] * 3)
    indices = accessor("H", 5123, "SCALAR", [(0,), (1,), (index,)] * tris)
    times = accessor("f", 5126, "SCALAR", [(0,)])
    moves = accessor("3f", 5126, "VEC3", [(0, 0, 0)])
    doc = {"asset": {"version": "2.0"}, "accessors": accessors, "bufferViews": views,
           "meshes": [{"primitives": [{"attributes": attrs, "indices": indices, "material": 0}]}],
           "materials": [{}], "nodes": [{"mesh": 0}, {"name": "hips"}],
           "animations": [{"name": "Idle", "samplers": [{"input": times, "output": moves}],
                           "channels": [{"sampler": 0, "target": {"node": 1, "path": "translation"}}]}]}
    if skinned:
        doc["nodes"][0]["skin"] = 0
        doc["skins"] = [{"joints": [1]}]
    if image:
        doc["images"] = [image if isinstance(image, dict) else {"bufferView": view(image), "mimeType": "image/png"}]
        doc["textures"] = [{"source": 0}]
        doc["materials"] = [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}]
    doc["buffers"] = [{"byteLength": len(blob)}]
    text = json.dumps(doc).encode()
    text += b" " * (-len(text) % 4)
    body = struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(blob), b"BIN\0") + blob
    return b"glTF" + struct.pack("<II", 2, 12 + len(body)) + body


class CatalogTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pack({"name": "p", "license": "CC0-1.0", "source": "made in test", "tags": ["lowpoly"]})

    def pack(self, meta):
        (self.root / "pack.json").write_text(json.dumps(meta))

    def add(self, data, name="characters/a.glb"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def one(self, data, name="characters/a.glb"):
        self.add(data, name)
        return next(a for a in catalog.build(self.root)["assets"] if a["id"] == name)

    def rejected(self, data, reason, name="characters/a.glb"):
        errors = self.one(data, name)["errors"]
        self.assertTrue(any(reason in e for e in errors), f"{reason!r} not in {errors}")

    def run_main(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            return catalog.main(list(args)), out.getvalue()

    def test_good_asset_is_described(self):
        a = self.one(glb(image=png(8, 16)))
        self.assertEqual(a["errors"], [])
        self.assertEqual((a["category"], a["triangles"], a["vertices"], a["materials"], a["bones"]),
                         ("characters", 1, 3, 1, 1))
        self.assertEqual((a["textures"][0]["width"], a["textures"][0]["height"]), (8, 16))
        self.assertEqual((a["animations"], a["art_style"], a["version"]), (["Idle"], "lowpoly", a["sha256"][:12]))
        self.assertEqual(a["skeleton_id"], self.one(glb(tris=2), "characters/b.glb")["skeleton_id"])

    def test_bad_fixtures_are_rejected(self):
        cases = [
            (glb(uv=False, image=png()), "without UVs"),
            (glb(weights=(0.4, 0, 0, 0)), "not normalized"),
            (glb(weights=(1.5, -0.5, 0, 0)), "outside 0..1"),
            (glb(weights=(float("nan"), 0, 0, 0)), "NaN"),
            (glb(joint=9), "joint index"),
            (glb(index=7), "index beyond"),
            (glb(scale=500), "outside"),
            (glb(scale=0.001), "outside"),
            (glb(tris=8001), "triangles 8001 over"),
            (glb(image=png(4096, 4)), "over mobile budget 2048px"),
            (glb(image={"uri": "missing.png"}), "broken reference"),
            (glb(image={"uri": "../../etc/passwd"}), "broken reference"),
            (glb(image={"bufferView": -1}), "broken reference"),
            (glb()[:-8], "bad GLB"),
            (b"version https://git-lfs.github.com/spec/v1\n", "LFS"),
        ]
        for data, reason in cases:
            with self.subTest(reason=reason):
                self.rejected(data, reason)
        self.rejected(png()[:-6], "PNG", "textures/t.png")
        self.rejected(b"{not json", "malformed", "props/x.gltf")
        self.rejected(b"[]", "malformed", "props/y.gltf")

    def test_licence_and_source_are_mandatory(self):
        self.pack({"name": "p", "license": "unknown"})
        self.rejected(glb(), "license not accepted")
        self.rejected(glb(), "no source")
        self.pack({"name": "p", "license": "CC-BY-4.0", "source": "x"})
        self.rejected(glb(), "attribution")

    def test_gltf_dependencies_change_the_version(self):
        data = glb()
        length = struct.unpack("<I", data[12:16])[0]
        doc = json.loads(data[20:20 + length])
        doc["buffers"][0]["uri"] = "a.bin"
        blob = data[28 + length:]
        self.add(blob, "props/a.bin")
        first = self.one(json.dumps(doc).encode(), "props/a.gltf")
        self.assertEqual((first["errors"], first["depends"]), ([], ["props/a.bin"]))
        self.add(blob[:-1] + b"\1", "props/a.bin")
        self.assertNotEqual(first["version"], catalog.build(self.root)["assets"][0]["version"])

    def test_commands_and_exit_codes(self):
        self.assertEqual(self.run_main("validate", str(self.root))[0], 1)  # nothing to check is not a pass
        self.add(glb())
        self.assertEqual(self.run_main("build", str(self.root))[0], 0)
        self.assertEqual(json.loads((self.root / "catalog.json").read_text())["assets"][0]["id"], "characters/a.glb")
        self.assertIn("1 found", self.run_main("search", str(self.root), "--clip", "idle")[1])
        self.assertIn("0 found", self.run_main("search", str(self.root), "--category", "props")[1])
        self.add(glb(scale=500), "props/huge.glb")
        self.assertEqual(self.run_main("validate", str(self.root))[0], 1)

    def test_shared_assets_pass_every_gate(self):
        assets = catalog.build(ROOT / "game-assets")["assets"]
        self.assertTrue(assets)
        self.assertEqual({a["id"]: a["errors"] for a in assets if a["errors"]}, {})


if __name__ == "__main__":
    unittest.main()
