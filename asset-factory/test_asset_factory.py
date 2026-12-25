import json,tempfile,unittest
from pathlib import Path
from PIL import Image
from asset_factory import build
class TestFactory(unittest.TestCase):
    def test_build_and_reject(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); Image.new('RGBA',(20,10),'red').save(p/'a.png')
            e=dict(id='knight',path='a.png',source='original',author='test',license='CC0',rights_review='approved',size=32)
            m=p/'input.json'; m.write_text(json.dumps({'assets':[e]})); build(m,p/'out')
            with Image.open(p/'out/knight.png') as im: self.assertEqual(im.size,(32,32))
            e['rights_review']='unknown'; m.write_text(json.dumps({'assets':[e]}))
            with self.assertRaises(ValueError): build(m,p/'bad')
            self.assertFalse((p/'bad').exists())
if __name__=='__main__': unittest.main()
