#!/usr/bin/env python3
"""Studio asset pipeline: import, strip, rig, retarget, texture, export, report.

Run with the bpy module or Blender:  python pipeline.py --kaykit DIR --citizen GLB --out DIR
DIR holds clones of the KayKit-Game-Assets repositories (all CC0).
"""
import argparse, glob, json, math, random, shutil, sys
from pathlib import Path
import bpy
from mathutils import Vector, Matrix, Quaternion

CLIPS = ["Idle", "Walking_A", "Running_A", "1H_Melee_Attack_Slice_Horizontal", "1H_Melee_Attack_Chop",
         "2H_Melee_Attack_Chop", "Hit_A", "Death_A", "Cheer", "Interact", "PickUp", "Sit_Floor_Idle",
         "Dodge_Forward", "Block", "Unarmed_Idle"]
CHARACTERS = {  # file: meshes dropped from the source
    "Knight": ["1H_Sword_Offhand", "2H_Sword", "Badge_Shield", "Rectangle_Shield", "Spike_Shield"],
    "Barbarian": ["1H_Axe_Offhand", "2H_Axe", "Barbarian_Round_Shield", "Mug"],
    "Mage": ["1H_Wand", "2H_Staff", "Spellbook", "Spellbook_open"],
    "Rogue": ["1H_Crossbow", "2H_Crossbow", "Knife", "Knife_Offhand", "Throwable"],
    "Skeleton_Warrior": [], "Skeleton_Minion": [],
}
# citizen bone -> KayKit bone
RETARGET = {"pelvis": "hips", "spine_lower": "spine", "chest": "chest", "head": "head"}
for s, t in (("l", "l"), ("r", "r")):
    RETARGET.update({f"upper_arm_{s}": f"upperarm.{t}", f"forearm_{s}": f"lowerarm.{t}", f"hand_{s}": f"hand.{t}",
                     f"thigh_{s}": f"upperleg.{t}", f"shin_{s}": f"lowerleg.{t}", f"foot_{s}": f"foot.{t}"})


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    return [o for o in bpy.data.objects if o not in before]


def armature(objs):
    return next(o for o in objs if o.type == "ARMATURE")


def triangles(objs):
    total = 0
    for o in objs:
        if o.type == "MESH" and not o.name.startswith("Icosphere"):
            o.data.calc_loop_triangles()
            total += len(o.data.loop_triangles)
    return total


def export(path):
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", export_animation_mode="ACTIONS",
                              export_force_sampling=True, export_optimize_animation_size=True)


def play(arm, action):
    arm.animation_data_create()
    arm.animation_data.action = action
    if action and hasattr(action, "slots") and action.slots:
        arm.animation_data.action_slot = action.slots[0]


def character(src, out, name, drop, report):
    reset()
    objs = import_glb(src)
    before = triangles(objs)
    for o in list(objs):
        if o.name in drop or o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
    for a in list(bpy.data.actions):
        if a.name not in CLIPS:
            bpy.data.actions.remove(a)
    dest = out / "characters" / f"{name}.glb"
    export(dest)
    report[name] = {"triangles_before": before, "triangles": triangles(bpy.data.objects),
                    "bytes_before": src.stat().st_size, "bytes": dest.stat().st_size,
                    "clips": sorted(a.name for a in bpy.data.actions)}


def rest_q(arm, bone):
    return (arm.matrix_world @ arm.data.bones[bone].matrix_local).to_quaternion()


def direction(arm, bone):
    return rest_q(arm, bone) @ Vector((0, 1, 0))


def retarget(citizen, source, out, name, report, clips):
    """World-space rotation transfer with a rest-pose alignment, baked to the target rig."""
    reset()
    tgt_objs = import_glb(citizen)
    tgt = armature(tgt_objs)
    for o in list(tgt_objs):
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
    tgt_actions = set(bpy.data.actions)
    tgt.animation_data_clear()
    for a in tgt_actions:
        bpy.data.actions.remove(a)
    src_objs = import_glb(source)
    src = armature(src_objs)
    src_actions = {a.name: a for a in bpy.data.actions}
    order = [b.name for b in tgt.data.bones]  # parents come before children
    pairs = {t: s for t, s in RETARGET.items() if t in tgt.data.bones and s in src.data.bones}
    limbs = ("upper_arm", "forearm", "thigh", "shin")
    align = {t: (direction(tgt, t).rotation_difference(direction(src, s)) if t.startswith(limbs) else Quaternion())
             for t, s in pairs.items()}
    hip_scale = (tgt.matrix_world @ tgt.data.bones["pelvis"].head_local).z / max(
        0.01, (src.matrix_world @ src.data.bones["hips"].head_local).z)
    made = []
    for clip in clips:
        action = src_actions[clip]
        start, end = (int(v) for v in action.frame_range)
        samples = []
        play(src, action)
        for frame in range(start, end + 1):
            bpy.context.scene.frame_set(frame)
            rots = {t: (src.matrix_world @ src.pose.bones[s].matrix).to_quaternion() @ rest_q(src, s).inverted()
                    for t, s in pairs.items()}
            lift = ((src.matrix_world @ src.pose.bones["hips"].head).z
                    - (src.matrix_world @ src.data.bones["hips"].head_local).z) * hip_scale
            samples.append((frame - start + 1, rots, lift))
        new = bpy.data.actions.new("kk_" + clip)
        play(tgt, new)
        for frame, rots, lift in samples:
            solved = {}
            for bone in order:
                pb = tgt.pose.bones[bone]
                rest = pb.bone.matrix_local
                parent = pb.parent
                chain = (solved[parent.name] @ parent.bone.matrix_local.inverted() @ rest) if parent else rest.copy()
                basis = Quaternion()
                if bone in pairs:
                    wanted = rots[bone] @ align[bone] @ rest_q(tgt, bone)
                    local = tgt.matrix_world.to_quaternion().inverted() @ wanted
                    basis = chain.to_quaternion().inverted() @ local
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = basis
                if bone == "pelvis":
                    pb.location = chain.to_quaternion().inverted() @ Vector((0, 0, lift))
                    pb.keyframe_insert("location", frame=frame)
                solved[bone] = chain @ Matrix.LocRotScale(pb.location if bone == "pelvis" else None, basis, None)
                if bone in pairs:
                    pb.keyframe_insert("rotation_quaternion", frame=frame)
        made.append(new)
    # Facial animation on the citizen's face bones.
    face = bpy.data.actions.new("talk")
    play(tgt, face)
    for frame in range(1, 49, 4):
        jaw = tgt.pose.bones["jaw"]
        jaw.rotation_mode = "XYZ"
        jaw.rotation_euler = (0.28 if frame % 8 == 1 else 0.0, 0, 0)
        jaw.keyframe_insert("rotation_euler", frame=frame)
        for side in ("eye_l", "eye_r"):
            eye = tgt.pose.bones[side]
            eye.scale = (1, 0.15, 1) if frame == 25 else (1, 1, 1)
            eye.keyframe_insert("scale", frame=frame)
    made.append(face)
    for o in src_objs:
        bpy.data.objects.remove(o)
    for a in list(bpy.data.actions):
        if a not in made:
            bpy.data.actions.remove(a)
    dest = out / "characters" / f"{name}.glb"
    export(dest)
    report[name] = {"retargeted_from": source.name, "bones_mapped": len(pairs), "bytes": dest.stat().st_size,
                    "triangles": triangles(bpy.data.objects), "clips": sorted(a.name for a in bpy.data.actions)}


def material(name, rgb, rough=0.85):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    return m


def blob(name, at, size, mat, bone, detail=2, bumpy=0.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, location=at)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    rng = random.Random(name)
    for v in o.data.vertices:
        v.co *= 1 + rng.uniform(-bumpy, bumpy)
    o.data.materials.append(mat)
    o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1.0, "REPLACE")
    return o


def limb(name, top, bottom, r_top, r_bottom, mat, bone):
    """Tapered segment from top to bottom."""
    top, bottom = Vector(top), Vector(bottom)
    axis = top - bottom
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r_bottom, radius2=r_top, depth=axis.length,
                                    location=(top + bottom) / 2)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(axis.normalized())
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    o.data.materials.append(mat)
    o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1.0, "REPLACE")
    return o


# Data-driven anatomy: a new species or age variant is a new row, not new code.
ANATOMY = {
    "sheep": dict(body=(0.30, 0.46, 0.29), height=0.62, neck=(0.12, 0.17), head=(0.13, 0.16, 0.13), muzzle=0.10,
                  ear=(0.11, 0.035, 0.045, -0.5), tail=(0.07, 0.10), leg_r=(0.075, 0.04), coat=(0.82, 0.77, 0.66),
                  skin=(0.045, 0.035, 0.03), foot=(0.02, 0.015, 0.012), bumpy=0.09, legs=4),
    "dog": dict(body=(0.17, 0.36, 0.17), height=0.45, neck=(0.13, 0.18), head=(0.125, 0.135, 0.12), muzzle=0.15,
                ear=(0.045, 0.03, 0.11, 0.3), tail=(0.035, 0.30), leg_r=(0.065, 0.04), coat=(0.36, 0.15, 0.035),
                skin=(0.72, 0.62, 0.45), foot=(0.72, 0.62, 0.45), bumpy=0.0, legs=4),
    "chicken": dict(body=(0.15, 0.20, 0.15), height=0.30, neck=(0.05, 0.11), head=(0.075, 0.08, 0.08), muzzle=0.07,
                    ear=None, tail=(0.06, 0.17), leg_r=(0.022, 0.016), coat=(0.82, 0.79, 0.72),
                    skin=(0.85, 0.36, 0.02), foot=(0.85, 0.36, 0.02), bumpy=0.02, legs=2),
}


def animal(out, kind, report):
    reset()
    spec = ANATOMY[kind]
    bx, by, bz = spec["body"]
    hx, hy, hz = spec["head"]
    h = spec["height"]
    leg = h - bz * 0.35
    coat, skin = material(kind + "_coat", spec["coat"]), material(kind + "_skin", spec["skin"])
    foot, dark = material(kind + "_foot", spec["foot"]), material("eye", (0.01, 0.01, 0.01), 0.3)
    neck_r, neck_len = spec["neck"]
    neck_base = Vector((0, -by * 0.65, h + bz * 0.25))
    head_at = neck_base + Vector((0, -neck_len * 0.8, neck_len))
    face = skin if kind == "sheep" else coat
    parts = [blob("body", (0, 0, h), (bx, by, bz), coat, "body", 3, spec["bumpy"]),
             limb("neck", head_at, neck_base, neck_r * 0.75, neck_r, coat, "head"),
             blob("head", head_at, (hx, hy, hz), face, "head", 2)]
    tail_r, tail_len = spec["tail"]
    tail_base = Vector((0, by * 0.9, h + bz * 0.3))
    tail_end = tail_base + Vector((0, tail_len * 0.6, tail_len * 0.8))
    parts.append(limb("tail", tail_end, tail_base, tail_r * 0.35, tail_r, coat, "tail"))
    parts.append(blob("tail_tip", tail_end, (tail_r * 0.4,) * 3, coat, "tail", 1))
    nose = head_at + Vector((0, -hy - spec["muzzle"] * 0.6, -hz * 0.25))
    if kind == "chicken":
        parts.append(limb("beak", nose, head_at + Vector((0, -hy * 0.8, -hz * 0.1)), 0.004, hx * 0.4, skin, "head"))
        parts.append(blob("comb", head_at + Vector((0, 0, hz)), (hx * .2, hy * .6, hz * .35),
                          material("comb", (0.55, 0.01, 0.01)), "head", 1))
        parts.append(blob("wattle", head_at + Vector((0, -hy * .7, -hz * .8)), (hx * .2, hy * .2, hz * .35),
                          bpy.data.materials["comb"], "head", 1))
    else:
        muzzle_mat = face if kind == "sheep" else skin
        parts.append(limb("muzzle", nose, head_at + Vector((0, -hy * 0.5, -hz * 0.15)), hx * 0.38, hx * 0.65, muzzle_mat, "head"))
        parts.append(blob("nose", nose, (hx * .28, hx * .22, hx * .22), dark if kind == "dog" else muzzle_mat, "head", 2))
    for side in (-1, 1):
        parts.append(blob(f"eye{side}", head_at + Vector((side * hx * .55, -hy * .82, hz * .2)),
                          (hx * .14,) * 3, dark, "head", 1))
        if spec["ear"]:
            ex, ey, ez, droop = spec["ear"]
            ear = blob(f"ear{side}", head_at + Vector((side * hx * .9, 0, hz * .55)), (ex, ey, ez),
                       coat if kind == "dog" else skin, "head", 2)
            centre = head_at + Vector((side * hx * .9, 0, hz * .55))
            turn = Matrix.Rotation(side * -droop, 3, "Y")
            for v in ear.data.vertices:
                v.co = turn @ v.co
            parts.append(ear)
        if kind == "chicken":
            parts.append(blob(f"wing{side}", (side * bx * .92, by * .05, h + bz * .1), (bx * .22, by * .7, bz * .55),
                              coat, "body", 2))
    ys = [-by * 0.6, by * 0.6] if spec["legs"] == 4 else [0.0]
    legs = [(f"leg{i}{j}", Vector((x, y, leg))) for i, x in enumerate((-bx * .62, bx * .62)) for j, y in enumerate(ys)]
    r_top, r_bottom = spec["leg_r"]
    for name, hip in legs:
        parts.append(limb(name, hip, (hip.x, hip.y, r_bottom), r_top, r_bottom, skin if kind != "dog" else coat, name))
        parts.append(blob(name + "_foot", (hip.x, hip.y - r_bottom * 0.6, r_bottom * 0.8),
                          (r_bottom * 1.35, r_bottom * (2.4 if kind == "chicken" else 1.7), r_bottom * 0.8), foot, name, 2))
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    mesh = bpy.context.object
    mesh.name = kind
    data = bpy.data.armatures.new(kind + "_rig")
    rig = bpy.data.objects.new(kind + "_rig", data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    root = data.edit_bones.new("body")
    root.head, root.tail = (0, 0, h), (0, 0, h + 0.15)
    for name, head, tail in [("head", tuple(neck_base), tuple(head_at)),
                             ("tail", tuple(tail_base), tuple(tail_end))] + [
                                 (n, tuple(p), (p.x, p.y, 0.0)) for n, p in legs]:
        b = data.edit_bones.new(name)
        b.head, b.tail, b.parent = head, tail, root
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.parent = rig
    mesh.modifiers.new("skin", "ARMATURE").object = rig

    def key(bone, frame, angle=0.0, axis=(1, 0, 0), bob=None):
        pb = rig.pose.bones[bone]
        pb.rotation_mode = "QUATERNION"
        local_axis = pb.bone.matrix_local.to_quaternion().inverted() @ Vector(axis)
        pb.rotation_quaternion = Quaternion(local_axis, angle)
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        if bob is not None:
            pb.location = pb.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 0, bob))
            pb.keyframe_insert("location", frame=frame)

    walk = bpy.data.actions.new("walk")
    play(rig, walk)
    for f in range(0, 25, 3):
        phase = f / 24 * math.tau
        for name, _ in legs:
            diagonal = math.pi if (name[-2] != name[-1] and spec["legs"] == 4) or (spec["legs"] == 2 and name[-2] == "1") else 0
            key(name, f + 1, math.sin(phase + diagonal) * 0.55)
        key("body", f + 1, math.sin(phase) * 0.03, (0, 1, 0), bob=abs(math.sin(phase)) * 0.025)
        key("head", f + 1, math.sin(phase * 2) * 0.07)
        key("tail", f + 1, math.sin(phase) * 0.35, (0, 0, 1))
    idle = bpy.data.actions.new("idle")
    play(rig, idle)
    for f, graze in ((1, 0), (20, 0), (35, 0.7), (55, 0.55), (70, 0), (90, 0)):
        for name, _ in legs:
            key(name, f, 0)
        key("body", f, 0, (0, 1, 0), bob=0.008 if f % 2 == 0 else 0)
        key("head", f, graze)
        key("tail", f, math.sin(f / 6) * 0.3, (0, 0, 1))
    dest = out / "animals" / f"{kind}.glb"
    export(dest)
    report[kind] = {"generated": True, "triangles": triangles([mesh]), "bones": len(rig.data.bones),
                    "bytes": dest.stat().st_size, "clips": ["idle", "walk"]}


def pbr_textures(out, report, size=512):
    """Tileable albedo, normal and roughness sets from periodic value noise."""
    import numpy as np
    def noise(cells, seed):
        g = np.random.default_rng(seed).random((cells, cells))
        x = np.arange(size) * cells / size
        i = x.astype(int)
        f = x - i
        f = f * f * (3 - 2 * f)
        a, b = i % cells, (i + 1) % cells
        top = g[np.ix_(a, a)] * (1 - f) + g[np.ix_(a, b)] * f
        bottom = g[np.ix_(b, a)] * (1 - f) + g[np.ix_(b, b)] * f
        return top * (1 - f[:, None]) + bottom * f[:, None]

    def cobbles(cells=7):
        rng = np.random.default_rng(3)
        pts = (np.stack(np.meshgrid(np.arange(cells), np.arange(cells)), -1) + rng.uniform(.2, .8, (cells, cells, 2)))
        yy, xx = np.mgrid[0:size, 0:size] * cells / size
        d = np.full((2, size, size), 1e9)
        ident = np.zeros((size, size))
        for cy in range(cells):
            for cx in range(cells):
                px, py = pts[cy, cx]
                dx = np.abs(xx - px); dx = np.minimum(dx, cells - dx)
                dy = np.abs(yy - py); dy = np.minimum(dy, cells - dy)
                dist = np.hypot(dx, dy)
                closer = dist < d[0]
                d[1] = np.where(closer, d[0], np.minimum(d[1], dist))
                ident = np.where(closer, rng.random(), ident)
                d[0] = np.minimum(d[0], dist)
        return np.clip((d[1] - d[0]) * 3.0, 0, 1), ident

    def save(path, rgb):
        img = bpy.data.images.new(path.stem, size, size, alpha=True)
        rgba = np.ones((size, size, 4), np.float32)
        rgba[..., :3] = rgb
        img.pixels.foreach_set(rgba[::-1].ravel())
        img.filepath_raw, img.file_format = str(path), "PNG"
        img.save()

    stones, ident = cobbles()
    fine = noise(96, 5)
    sets = {
        "grass": (noise(6, 1) * .45 + noise(24, 2) * .3 + noise(128, 3) * .25, (0.16, 0.27, 0.07), (0.40, 0.52, 0.17), 0.95, 2.0),
        "dirt": (noise(5, 7) * .5 + noise(32, 8) * .3 + fine * .2, (0.26, 0.17, 0.10), (0.52, 0.39, 0.24), 0.9, 2.5),
        "cobble": (stones * (.6 + .4 * ident) + fine * .12, (0.17, 0.14, 0.11), (0.44, 0.39, 0.32), 0.85, 4.0),
    }
    for name, (height, dark, light, rough, strength) in sets.items():
        t = np.clip((height - height.min()) / np.ptp(height), 0, 1)[..., None]
        save(out / "textures" / f"{name}_albedo.png", np.array(dark) * (1 - t) + np.array(light) * t)
        dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength * size / 128
        dy = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) * strength * size / 128
        n = np.stack([-dx, -dy, np.ones_like(dx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        save(out / "textures" / f"{name}_normal.png", n * .5 + .5)
        save(out / "textures" / f"{name}_rough.png", np.repeat(np.clip(rough - (t - .5) * .2, 0, 1), 3, -1))
    report["pbr_textures"] = {"sets": list(sets), "size": size}


def copy_props(kaykit, out, wanted, report):
    count = 0
    for name in wanted:
        hits = sorted(kaykit.glob(f"KayKit-*/addons/*/Assets/gltf/**/{name}"))
        if not hits:
            raise SystemExit(f"missing prop {name}")
        src = hits[0]
        shutil.copy(src, out / "props" / src.name.replace(".gltf.glb", ".glb"))
        if src.suffix == ".gltf":
            meta = json.loads(src.read_text())
            for item in meta.get("buffers", []) + meta.get("images", []):
                shutil.copy(src.parent / item["uri"], out / "props" / item["uri"])
        count += 1
    report["props"] = {"count": count}


PROPS = [f"building_{n}_{c}.gltf" for n, c in (("home_A", "blue"), ("home_B", "red"), ("home_A", "yellow"),
         ("tavern", "red"), ("blacksmith", "blue"), ("church", "yellow"), ("market", "green"), ("well", "blue"),
         ("windmill", "red"), ("tower_A", "blue"))] + [
    "fence_wood_straight.gltf", "fence_stone_straight.gltf", "tree_single_A.gltf", "tree_single_B.gltf",
    "trees_A_medium.gltf", "trees_B_large.gltf", "rock_single_A.gltf", "rock_single_C.gltf", "mountain_A_grass_trees.gltf",
    "hills_A_trees.gltf", "barrel.gltf", "crate_A_big.gltf", "crate_B_small.gltf", "sack.gltf", "wheelbarrow.gltf",
    "tent.gltf", "weaponrack.gltf", "flag_blue.gltf", "resource_lumber.gltf", "cloud_big.gltf", "waterplant_A.gltf",
    "chest.glb", "torch_lit.gltf.glb", "coin.gltf.glb", "table_medium_tablecloth.gltf.glb", "keg.gltf.glb",
    "banner_patternA_red.gltf.glb"]


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--kaykit", type=Path, required=True)
    p.add_argument("--citizen", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    for sub in ("characters", "animals", "textures", "props"):
        (a.out / sub).mkdir(parents=True, exist_ok=True)
    report = {}
    find = lambda n: next(a.kaykit.glob(f"KayKit-*/addons/*/Characters/gltf/{n}.glb"))
    for name, drop in CHARACTERS.items():
        character(find(name), a.out, name, set(drop), report)
    retarget(a.citizen, find("Knight"), a.out, "Smith", report,
             ["Idle", "Walking_A", "Cheer", "Interact", "1H_Melee_Attack_Chop"])
    for kind in ("sheep", "dog", "chicken"):
        animal(a.out, kind, report)
    pbr_textures(a.out, report)
    copy_props(a.kaykit, a.out, PROPS, report)
    (a.out / "pack.json").write_text(json.dumps({
        "name": "medieval-demo", "license": "CC0-1.0",
        "source": "KayKit-Game-Assets (Kay Lousberg, CC0); Sprite-studio citizen (owner, CC0); studio/blender/pipeline.py",
        "tags": ["medieval", "3d", "lowpoly"]}, indent=1))
    (a.out / "pipeline_report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
