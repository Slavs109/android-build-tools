import unittest
from PIL import Image
from sprite_tools import split_sheet,compose,atlas
class SpriteTests(unittest.TestCase):
    def test_split(self):
        self.assertEqual(len(split_sheet(Image.new("RGBA",(32,16)),16,16)),2)
        with self.assertRaises(ValueError): split_sheet(Image.new("RGBA",(31,16)),16,16)
    def test_compose(self):
        a=Image.new("RGBA",(8,8),"red"); b=Image.new("RGBA",(8,8))
        self.assertEqual(compose([a,b]).getpixel((0,0)),(255,0,0,255))
        with self.assertRaises(ValueError): compose([a,Image.new("RGBA",(1,1))])
    def test_atlas(self):
        a=Image.new("RGBA",(8,8),"red"); im,r=atlas({"b":a,"a":a},2)
        self.assertEqual(im.size,(24,12)); self.assertEqual(r["a"]["x"],2)
