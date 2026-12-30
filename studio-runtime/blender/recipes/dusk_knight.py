"""Refine the Dusk Knight on screen: same face, proportions, colours and rig, better-made armour."""
import math

PROJECT = "dusk_knight"
MID = (0, 0, 1.15)


def run(live, tk, final=True, game_ready=True):
    import bpy
    sc = bpy.context.scene
    live.play(False)
    tk.clear_scene()

    # ------------------------------------------------ inspection
    yield "Opening the Dusk Knight"
    objs = tk.library_import("duskknight", "Dusk Knight")
    rig = tk.rig_of(objs)
    rig.name = "Dusk Knight rig"
    parts = {o.name.split(".")[0]: o for o in objs if o.type == "MESH"}
    body, helm, shield, sword = (parts[n] for n in ("Dusk_Knight_Body", "Dusk_Knight_Helmet", "Dusk_Round_Shield", "Dusk_1H_Sword"))
    tk.set_clip(rig, "Idle")
    rig.hide_set(True)
    before = tk.triangles(parts.values())
    live.shade("MATERIAL")
    live.turn_view(25, 10, MID, 6)
    yield "Inspecting the model"
    yield from live.tween(lambda t: live.turn_view(25 + 360 * t, 10, MID, 6), 60)
    live.shade("SOLID", True)
    yield "Inspecting the wireframe"
    yield 1.5
    live.checkpoint("approved original")
    live.shade("MATERIAL")

    # ------------------------------------------------ geometry
    yield "Refining edges: worn metal bevels"
    worn = tk.material("Worn edge", (.42, .47, .52), .22, .95)
    for name, o in parts.items():
        if name in ("Dusk_Head", "Dusk_Knight_Cape"):
            continue
        blade = o is sword
        live.frame([o])
        m = tk.bevel_edges(o, .001, 2, 32, worn)
        yield from live.tween(lambda t: setattr(m, "width", .001 + t * (.012 if blade else .009)), 8)
    for name in ("Dusk_Head", "Dusk_Knight_Cape"):
        tk.smooth(parts[name].data, .9)
    live.checkpoint("bevels")

    # ------------------------------------------------ armour
    brass, steel = bpy.data.materials["Antique brass"], bpy.data.materials["Honed silver"]
    ring = lambda n, r, skip=lambda a: False: [a for a in (i * math.tau / n for i in range(n)) if not skip(a)]
    front = lambda a: math.cos(a - 3 * math.pi / 2)            # 1 at the front, -1 at the back

    live.frame([body])
    yield "Armour: belt studs"
    rays = [((math.cos(a) * 2, math.sin(a) * 2, .575), (-math.cos(a), -math.sin(a), 0)) for a in ring(20, 2, lambda a: front(a) > .93)]
    s = tk.join_part(tk.studs("Belt studs", tk.surface_points(body, rays), .017, brass), body)
    yield from tk.pop_in(s)

    live.frame([helm])
    yield "Armour: helmet rivets"
    rays = [((math.cos(a) * 2, math.sin(a) * 2, z), (-math.cos(a), -math.sin(a), 0))
            for z, lim in ((.10, 2), (.80, .2)) for a in ring(26, 2, lambda a: front(a) > lim or (lim == 2 and front(a) > .8))]
    s = tk.join_part(tk.studs("Helmet rivets", tk.surface_points(helm, rays), .02, brass), helm)
    yield from tk.pop_in(s)

    live.frame([shield])
    yield "Armour: shield rim and boss"
    rays = [((math.cos(a) * .395, -1, math.sin(a) * .395), (0, 1, 0)) for a in ring(16, 0)]
    rays += [((math.cos(a) * .165, -1, math.sin(a) * .165), (0, 1, 0)) for a in ring(8, 0)]
    s = tk.join_part(tk.studs("Shield rivets", tk.surface_points(shield, rays), .02, brass), shield)
    yield from tk.pop_in(s)

    live.frame([sword])
    yield "Armour: sword grip and pommel"
    import bmesh
    bm = bmesh.new()
    for i in range(6):
        z = -.115 + i * .04
        tk.tube(bm, [(math.cos(a) * .052, math.sin(a) * .052, z + .012 * math.sin(a)) for a in ring(14, 0)], .011, 6, 0, True)
    tk.join_part(tk.new_mesh("Sword grip wrap", bm, bpy.data.materials["Oxblood leather"], crease=1.2), sword)
    yield 1.0
    live.checkpoint("armour")

    # ------------------------------------------------ materials
    live.frame([body, helm])
    look = {  # name: roughness, metal, detail scale, bump, colour strength
        "Forged blue steel": (.33, .88, 26, .05), "Antique brass": (.30, .95, 40, .06), "Blackened iron": (.46, .85, 34, .07),
        "Honed silver": (.40, .72, 60, .01), "Oxblood leather": (.58, 0, 55, .22), "Dark leather lining": (.7, 0, 55, .2), "Deep wine cloth": (.85, 0, 90, .18)}
    for name, (rough, metal, scale, bump) in look.items():
        yield "Material: " + name
        m = bpy.data.materials[name]
        p = tk.core.bsdf(m)
        r0, m0 = p.inputs["Roughness"].default_value, p.inputs["Metallic"].default_value

        def mix(t):
            p.inputs["Roughness"].default_value = r0 + (rough - r0) * t
            p.inputs["Metallic"].default_value = m0 + (metal - m0) * t
        yield from live.tween(mix, 6)
        if name == "Deep wine cloth":
            p.inputs["Sheen Weight"].default_value = .4
        tk.surface_detail(m, scale, bump, .10, .22)
    live.checkpoint("materials")

    # ------------------------------------------------ light and camera
    yield "Lighting: dark hall, warm key, cool rim"
    tk.backdrop()
    lights = tk.three_point_light(MID)
    full = [l.data.energy for l in lights]
    tk.camera((1.75, -6.4, 1.95), (0, -.05, 1.17), 75, (900, 1080))
    sc.view_settings.view_transform = "AgX"
    live.turn_view(16, 8, MID, 6.4)
    live.shade("RENDERED")

    def dim(t):
        for l, e in zip(lights, full):
            l.data.energy = e * t
    yield from live.tween(dim, 24)
    live.checkpoint("lighting")

    # ------------------------------------------------ rig and motion
    yield "Inspecting the rig"
    live.shade("SOLID")
    rig.hide_set(False)
    rig.show_in_front, rig.data.display_type = True, "OCTAHEDRAL"
    facts = tk.check_rig(rig)
    yield 2.5
    rig.hide_set(True)
    live.shade("MATERIAL")
    for clip in ("Walking_A", "1H_Melee_Attack_Chop", "Block"):
        yield "Playing " + clip.replace("_", " ")
        a = tk.set_clip(rig, clip)
        live.play(True)
        yield max(2.2, 2 * (a.frame_range[1] - a.frame_range[0]) / sc.render.fps)
        live.play(False)
    tk.set_clip(rig, "Idle")
    sc.frame_set(8)

    # ------------------------------------------------ pictures
    live.shade("RENDERED")
    yield "Preview render"
    live.render(False)
    yield from live.wait_render()
    out = {"triangles_before": before, "triangles_after": tk.triangles(tk.game_objects()), "rig": facts}
    if final:
        yield "Final render"
        live.render(True)
        yield from live.wait_render()

    # ------------------------------------------------ for the game
    if game_ready:
        live.shade("MATERIAL")
        yield "Baking one texture set for the game (Blender pauses here)"
        show = [o for o in tk.game_objects() if o.type == "MESH"]
        baked = tk.bake_atlas(show, "DuskKnightRefined", 1024, 4)
        for o in show:
            o.hide_set(True)
        live.checkpoint("baked")
        for tag, o in (("", baked), ("-lod1", None), ("-lod2", None)):
            yield "Exporting" + (tag.replace("-", " ") or " full detail")
            if tag:
                o = tk.lod([baked], (.5 if tag == "-lod1" else .22,))[0]
            r = yield from tk.export_apart([o, rig], live.folder("exports") / f"DuskKnightRefined{tag}.glb", animations=not tag)
            out["glb" + tag] = {k: r[k] for k in ("kb", "triangles", "draw_calls", "textures", "joints", "clips")}
            if tag:
                bpy.data.objects.remove(o)
        baked.hide_set(True)
        baked.hide_render = True
        for o in show:
            o.hide_set(False)
    live.shade("RENDERED")
    live.checkpoint("finished")
    return out
