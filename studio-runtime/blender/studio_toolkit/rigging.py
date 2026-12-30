"""Rigs, weights and animation."""
import bpy
from mathutils import Matrix

__all__ = ["simple_rig", "auto_weights", "clean_weights", "check_rig", "clips", "set_clip", "import_clips", "retarget", "fcurves"]


def simple_rig(name, bones, where="Studio"):
    """bones: {name: (head, tail, parent or None)}"""
    from .core import collection
    rig = bpy.data.objects.new(name, bpy.data.armatures.new(name))
    collection(where).objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (h, t, p) in bones.items():
        b = rig.data.edit_bones.new(n)
        b.head, b.tail = h, t
        if p:
            b.parent = rig.data.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def auto_weights(meshes, rig):
    for o in bpy.context.view_layer.objects:
        o.select_set(o in meshes or o == rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    for o in meshes:
        clean_weights(o)


def clean_weights(o, limit=4):
    """At most four bones per point, adding up to one: what phones and glTF expect."""
    for v in o.data.vertices:
        g = sorted(((x.weight, x.group) for x in v.groups), reverse=True)
        keep = [(w, i) for w, i in g[:limit] if w > 1e-4]
        total = sum(w for w, _ in keep)
        for _, i in g:
            if i not in [k for _, k in keep]:
                o.vertex_groups[i].remove([v.index])
        for w, i in keep:
            o.vertex_groups[i].add([v.index], w / total, "REPLACE")


def check_rig(rig):
    """Facts, not opinions: loose points, too many bones per point, missing bones."""
    bones, bad = set(rig.data.bones.keys()), {}
    skinned = [o for o in rig.children_recursive if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers) and o.visible_get()]
    for o in skinned:
        names = [g.name for g in o.vertex_groups]
        loose = sum(1 for v in o.data.vertices if sum(g.weight for g in v.groups if names[g.group] in bones) < .99)
        many = sum(1 for v in o.data.vertices if sum(g.weight > 1e-4 for g in v.groups) > 4)
        if loose or many:
            bad[o.name] = {"loose": loose, "over_4": many}
    return {"bones": len(bones), "skinned_parts": len(skinned), "clips": len(clips(rig)), "problems": bad}


def fcurves(action):
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                yield from bag.fcurves


def clips(rig):
    """Actions whose bone channels all exist on this rig."""
    out = []
    for a in bpy.data.actions:
        used = {f.data_path.split('"')[1] for f in fcurves(a) if f.data_path.startswith('pose.bones["')}
        if used and used <= set(rig.data.bones.keys()):
            out.append(a.name)
    return sorted(out)


def set_clip(rig, name):
    a = bpy.data.actions[name]
    ad = rig.animation_data or rig.animation_data_create()
    ad.use_nla = False
    for b in rig.pose.bones:
        b.matrix_basis = Matrix()
    ad.action = a
    if a.slots:
        ad.action_slot = a.slots[0]
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = max(0, int(a.frame_range[0])), max(int(a.frame_range[0]) + 1, round(a.frame_range[1]))
    sc.frame_set(sc.frame_start)
    return a


def import_clips(name, rig):
    """Add the clips of another library model with the same skeleton, without its meshes."""
    from .library import library_import
    before = set(clips(rig))
    for o in library_import(name):
        bpy.data.objects.remove(o)
    return sorted(set(clips(rig)) - before)


def retarget(src, dst, clip, bones, name=None, step=1):
    """Copy a clip between different skeletons. bones maps source bone to target bone, parents first."""
    a = set_clip(src, clip)
    sc = bpy.context.scene
    new = bpy.data.actions.new(name or clip + " retargeted")
    ad = dst.animation_data or dst.animation_data_create()
    ad.action = new
    rest_s = {s: src.matrix_world.to_quaternion() @ src.data.bones[s].matrix_local.to_quaternion() for s in bones}
    rest_d = {d: dst.matrix_world.to_quaternion() @ dst.data.bones[d].matrix_local.to_quaternion() for d in bones.values()}
    for f in range(int(a.frame_range[0]), round(a.frame_range[1]) + 1, step):
        sc.frame_set(f)
        for s, d in bones.items():
            turn = src.matrix_world.to_quaternion() @ src.pose.bones[s].matrix.to_quaternion() @ rest_s[s].inverted()
            p = dst.pose.bones[d]
            p.rotation_mode = "QUATERNION"
            m = (dst.matrix_world.to_quaternion().inverted() @ turn @ rest_d[d]).to_matrix().to_4x4()
            m.translation = p.matrix.translation
            p.matrix = m
            p.keyframe_insert("rotation_quaternion", frame=f)
            bpy.context.view_layer.update()
    return new
