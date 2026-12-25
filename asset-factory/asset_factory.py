import argparse, hashlib, json, re
from pathlib import Path
from PIL import Image, ImageOps

def build(manifest, output):
    manifest=Path(manifest); output=Path(output)
    data=json.loads(manifest.read_text()); records=[]; seen=set(); names=set()
    for entry in data['assets']:
        for field in ('id','path','source','author','license','rights_review'):
            if not entry.get(field): raise ValueError(f'Missing {field}')
        if entry['rights_review']!='approved': raise ValueError('Rights review required')
        name=entry['id']
        if not re.fullmatch(r'[a-zA-Z0-9_-]+',name) or name in names: raise ValueError('Invalid or duplicate ID')
        names.add(name)
        src=(manifest.parent/entry['path']).resolve()
        if not src.is_relative_to(manifest.parent.resolve()): raise ValueError('Source outside manifest directory')
        digest=hashlib.sha256(src.read_bytes()).hexdigest()
        if digest in seen: raise ValueError('Duplicate source content')
        seen.add(digest)
        with Image.open(src) as im:
            if getattr(im,'n_frames',1)!=1: raise ValueError('Animated input requires dedicated processing')
            im=ImageOps.exif_transpose(im).convert('RGBA')
            size=entry.get('size',256)
            if not isinstance(size,int) or not 1<=size<=4096: raise ValueError('Invalid size')
            im.thumbnail((size,size),Image.Resampling.LANCZOS)
            canvas=Image.new('RGBA',(size,size)); canvas.paste(im,((size-im.width)//2,(size-im.height)//2))
            if not canvas.getbbox(): raise ValueError('Empty sprite')
            records.append((name,canvas,dict(entry,source_sha256=digest,output=f'{name}.png')))
    output.mkdir(parents=True,exist_ok=False)
    for name,im,record in records:
        dest=output/record['output']; im.save(dest,optimize=True); record['output_sha256']=hashlib.sha256(dest.read_bytes()).hexdigest()
    (output/'manifest.json').write_text(json.dumps([r for _,_,r in records],indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('manifest'); p.add_argument('output'); a=p.parse_args(); build(a.manifest,a.output)
