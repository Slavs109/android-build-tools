import itertools, json, re
from pathlib import Path
from PIL import Image
from sprite_tools import compose, atlas

def variants(groups, limit=1000):
    if not groups or any(not g for g in groups): raise ValueError("Empty component group")
    count=1
    for g in groups: count*=len(g)
    if count>limit: raise ValueError("Variation budget exceeded")
    for i, combination in enumerate(itertools.product(*groups)):
        yield f"variant_{i:04d}", compose(combination)

def animation(frames, fps=12, loop=True):
    if not frames or not 1<=fps<=60: raise ValueError("Invalid animation")
    if any(im.size!=frames[0].size for im in frames): raise ValueError("Frame size mismatch")
    return {"fps":fps,"loop":loop,"frames":[f"frame_{i:04d}" for i in range(len(frames))]}

def export_godot_atlas(sprites, output):
    output=Path(output)
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+", n) for n in sprites): raise ValueError("Invalid sprite name")
    image,regions=atlas(sprites)
    output.mkdir(parents=True,exist_ok=False)
    image.save(output/"atlas.png")
    for name,r in regions.items():
        rect=", ".join(str(r[k]) for k in ("x","y","width","height"))
        (output/f"{name}.tres").write_text('[gd_resource type="AtlasTexture" load_steps=2 format=3]\n\n[ext_resource type="Texture2D" path="res://assets/generated/atlas.png" id="1"]\n\n[resource]\natlas = ExtResource("1")\nregion = Rect2('+rect+')\n')
    (output/"regions.json").write_text(json.dumps(regions,indent=2))
