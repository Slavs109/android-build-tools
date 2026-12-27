#!/usr/bin/env python3
"""Render a contact sheet of GLB files mid-animation with Cycles (CPU, no display)."""
import math, sys
from pathlib import Path
import bpy
from mathutils import Vector

out, clip, files = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
width = 1.7
for i, f in enumerate(files):
    before, acts = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=f)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.parent is None:
            o.location.x += i * width
        if o.name.startswith("Icosphere"):
            o.hide_render = True
    mine = [a for a in bpy.data.actions if a not in acts]
    action = next((a for a in mine if a.name.split(".")[0] == clip or a.name.startswith(clip)), mine[0] if mine else None)
    for o in new:
        if o.type == "ARMATURE" and action:
            o.animation_data_create()
            for t in list(o.animation_data.nla_tracks):
                o.animation_data.nla_tracks.remove(t)
            o.animation_data.action = action
            o.animation_data.action_slot = action.slots[0]
scene.frame_set(9)
n = len(files)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type = "ORTHO"
cam.data.ortho_scale = max(n * width, 3.0)
centre = Vector(((n - 1) * width / 2, 0, 1.0))
cam.location = centre + Vector((3, -10, 3))
cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(cam)
scene.camera = cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3
sun.rotation_euler = (math.radians(45), math.radians(20), 0)
scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new("w")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.4, 0.5, 1)
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.render.resolution_x, scene.render.resolution_y = min(1600, 260 * n), 420
scene.render.filepath = str(out)
bpy.ops.render.render(write_still=True)
