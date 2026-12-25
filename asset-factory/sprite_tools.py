from PIL import Image
def split_sheet(image, width, height):
    if min(width,height)<1 or image.width%width or image.height%height:
        raise ValueError("Invalid cell dimensions")
    return [image.crop((x,y,x+width,y+height)).convert("RGBA") for y in range(0,image.height,height) for x in range(0,image.width,width)]

def compose(layers):
    if not layers: raise ValueError("No layers")
    out=Image.new("RGBA",layers[0].size)
    for layer in layers:
        if layer.size!=out.size: raise ValueError("Layer size mismatch")
        out.alpha_composite(layer.convert("RGBA"))
    return out

def atlas(sprites, columns=8, padding=2):
    if not sprites or columns<1 or padding<0: raise ValueError("Invalid atlas")
    w=max(im.width for im in sprites.values())+2*padding
    h=max(im.height for im in sprites.values())+2*padding
    columns=min(columns,len(sprites))
    rows=(len(sprites)+columns-1)//columns
    if max(w*columns,h*rows)>4096: raise ValueError("Atlas exceeds budget")
    out=Image.new("RGBA",(w*columns,h*rows)); regions={}
    for i,(name,im) in enumerate(sorted(sprites.items())):
        x=(i%columns)*w+padding; y=(i//columns)*h+padding
        out.alpha_composite(im.convert("RGBA"),(x,y))
        regions[name]=dict(x=x,y=y,width=im.width,height=im.height)
    return out,regions
