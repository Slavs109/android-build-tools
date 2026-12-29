"""Desktop-only MPFB pilot. Run with Blender --python-exit-code 1.
No downloads, installation, network, or production promotion."""
import argparse
import importlib
import json
import sys
from pathlib import Path
import bpy

PIN = (2, 0, 18)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--preset", type=Path, help="Reviewed MPFB human.<name>.json")
    parser.add_argument("--output", type=Path, help="New staging directory")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    enabled = [a.module for a in bpy.context.preferences.addons
               if a.module.rsplit(".", 1)[-1] == "mpfb"]
    report = {"blender": bpy.app.version_string, "mpfb_enabled": enabled,
              "minimum_blender": "4.2.0", "expected_mpfb": ".".join(map(str, PIN))}
    ready = False
    if bpy.app.version >= (4, 2, 0) and len(enabled) == 1:
        addon = importlib.import_module(enabled[0])
        report["mpfb_version"] = list(getattr(addon, "VERSION", ()))
        ready = tuple(report["mpfb_version"]) == PIN
    report["ready"] = ready
    print("STUDIO_HUMANOID_PREFLIGHT " + json.dumps(report), flush=True)
    if not ready:
        raise RuntimeError("Enable reviewed MPFB 2.0.18 in Blender >= 4.2; do not substitute an unreviewed version.")
    if args.check:
        return
    if not args.preset or not args.output:
        parser.error("generation requires --preset and --output")
    if not args.preset.is_file() or not args.preset.name.startswith("human.") or args.preset.suffix != ".json":
        parser.error("provide a reviewed human.<name>.json preset")
    if args.output.exists():
        parser.error("output must be a new directory; existing work is never overwritten")
    preset = json.loads(args.preset.read_text(encoding="utf-8"))
    if not isinstance(preset, dict) or not preset.get("rig") or not preset.get("clothes"):
        parser.error("pilot preset must specify a rig and clothing")
    services = importlib.import_module(enabled[0] + ".services")
    human = services.HumanService
    # Start with an empty scene; never modify the source file on disk.
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    settings = human.get_default_deserialization_settings()
    settings.update({"load_clothes": True, "subdiv_levels": 0})
    human.deserialize_from_json_file(str(args.preset.resolve()), settings)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    rigs = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    if not rigs or len(meshes) < 2:
        raise RuntimeError("Expected an armature and separate clothing/body geometry")
    args.output.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.save_as_mainfile(filepath=str((args.output / "mpfb-source.blend").resolve()))
    report.update({"meshes": [o.name for o in meshes], "armatures": [o.name for o in rigs],
                   "status": "raw_authoring_only", "production_approved": False})
    (args.output / "preflight.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Raw source saved. Retarget, style, validate rights and review before GLB export.")

if __name__ == "__main__":
    main()
