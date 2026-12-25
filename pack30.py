"""30 body pages to one lossless PNG for Library World. No network."""
from pathlib import Path
import numpy as np,io,hashlib,json,sys,argparse
from PIL import Image,ImageOps,ImageFilter
W,H=960,1408
def normalize(im):
    return ImageOps.pad(im.convert('L'),(W,H),method=Image.Resampling.LANCZOS,color=255)
def ink(im):
    gray=normalize(im)
    a=np.asarray(gray,dtype=np.int16)
    bg=np.asarray(gray.filter(ImageFilter.BoxBlur(10)),dtype=np.int16)
    return (a<np.clip(bg-33,135,192))|(a<108)
def bundle(masks):
    if len(masks)!=30: raise ValueError("Expected 30 pages")
    # Each row of a page consists of 3 segments of 320 bits, one per channel.
    return np.concatenate([np.packbits(x.reshape(H,3,320),axis=2).transpose(0,2,1) for x in masks],axis=1)
def unpack(rgb,i):
    return np.unpackbits(rgb[:,40*i:40*(i+1),:].transpose(0,2,1),axis=2).reshape(H,W).astype(bool)
def encode(pages):
    masks=[ink(im) for im in pages]
    out=io.BytesIO()
    Image.fromarray(bundle(masks)).save(out,'PNG',compress_level=9)
    blob=out.getvalue()
    with Image.open(io.BytesIO(blob)) as im:
        if im.size!=(1200,1408) or im.mode!='RGB': raise ValueError('Invalid PNG format')
        rgb=np.asarray(im)
        for i,x in enumerate(masks):
            if not np.array_equal(unpack(rgb,i),x): raise ValueError(f"Invalid page {i+1}")
    return blob
def choose(spec):
    result=[]
    for token in spec.split(','):
        pair=list(map(int,token.split('-')))
        if len(pair)>2 or pair[-1]<pair[0] or pair[0]<1 or pair[-1]-pair[0]>=30:raise ValueError('Check page range')
        result.extend(range(pair[0],pair[-1]+1))
    if len(set(result))!=30 or len(result)!=30:raise ValueError('Select 30 distinct body pages. Example 11-40 or 11-20,22-41')
    return result
def render(src,pages):
    if src.is_dir():
        for i in pages:
            with Image.open(src/f'{i:02}.png') as im:yield normalize(im)
    else:
        import pypdfium2 as pdf
        doc=pdf.PdfDocument(src)
        try:
            for n in pages:
                page=doc[n-1]
                scale=min(W/page.get_width(),H/page.get_height())
                bm=page.render(scale=scale,grayscale=True,draw_annots=False)
                try:yield normalize(bm.to_pil())
                finally:bm.close();page.close()
        finally:doc.close()
def process(src,dest,pages):
    if dest.suffix.lower()!='.png' or dest.exists():raise ValueError('Choose a new PNG name')
    blob=encode(render(src,pages))
    with dest.open('xb') as f:f.write(blob)
    print('Verified 30 pages',len(blob),'bytes',hashlib.sha256(blob).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--pages',required=True,type=choose)
    args=p.parse_args()
    process(args.source,args.output,args.pages)

