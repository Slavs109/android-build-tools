import tempfile,unittest
from pathlib import Path
from PIL import Image
from production import variants,animation,export_godot_atlas
class ProductionTests(unittest.TestCase):
    def test_variants(self):
        im=Image.new("RGBA",(8,8),"red")
        self.assertEqual(len(list(variants([[im,im],[im,im]]))),4)
        with self.assertRaises(ValueError): list(variants([[im,im],[im,im]],limit=3))
    def test_animation(self):
        im=Image.new("RGBA",(8,8))
        self.assertEqual(animation([im,im])["frames"],["frame_0000","frame_0001"])
    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"generated"
            export_godot_atlas({"knight":Image.new("RGBA",(8,8))},p)
            self.assertTrue((p/"atlas.png").exists())
            self.assertIn("Rect2(2, 2, 8, 8)",(p/"knight.tres").read_text())
