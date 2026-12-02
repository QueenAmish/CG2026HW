"""Trace the four letters and signature from the actual exterior photograph."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
from PIL import Image,ImageDraw
from shapely import get_parts,union_all
from shapely.geometry import box
import numpy as np

DIR=Path(__file__).resolve().parent
SOURCE='https://p1.itc.cn/q_70/images03/20220326/aecec10abef14b78ae5115ca605f2e71.png'
CORNERS=((78.5,358.4),(255.8,391.6),(244.6,422.3),(62.1,395.4))
PATCHES=(('賀',33,9,116,84),('丹',127,10,213,83),('青',248,8,319,85),
         ('堂',347,10,434,76),('署款',409,70,477,94))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('local_reference',type=Path)
    cli.add_argument('--preview',type=Path)
    p=cli.parse_args()
    source=Image.open(p.local_reference).convert('RGB')
    width,height=480,95
    A=[]
    b=[]
    for (x,y),(u,v) in zip(((0,0),(width,0),(width,height),(0,height)),CORNERS,strict=True):
        A.extend(((x,y,1,0,0,0,-u*x,-u*y),(0,0,0,x,y,1,-v*x,-v*y)))
        b.extend((u,v))
    coefficients=np.linalg.solve(np.array(A),b)
    rectified=source.transform((width,height),Image.Transform.PERSPECTIVE,coefficients,Image.Resampling.BICUBIC)
    arr=np.asarray(rectified,dtype=np.int16)
    preview=Image.new('L',(width,height),236)
    draw=ImageDraw.Draw(preview)
    rows=[]
    for letter,l,t,r,b in PATCHES:
        rgb=arr[t:b,l:r,:]
        red,green,blue=np.moveaxis(rgb,-1,0)
        luminosity=.228*red+.64*green+.132*blue
        mask=(luminosity>=153)&(red>=136)
        bits=[]
        for y,line in enumerate(mask):
            borders=np.flatnonzero(np.diff(np.r_[False,line,False]))
            bits.extend(box(l+a,t+y,l+c,t+y+1) for a,c in zip(borders[::2],borders[1::2]))
        shape=union_all(bits).buffer(.76).buffer(-.76).simplify(.55,preserve_topology=True)
        def fmt(ring):
            return [[round(x/width,6),round(1-y/height,6)] for x,y in ring.coords]
        row=[]
        for part in get_parts(shape):
            if part.geom_type!='Polygon' or part.area<10.:
                continue
            holes=[h for h in part.interiors if box(*h.bounds).area>=8.]
            draw.polygon(list(part.exterior.coords),fill=34)
            for hole in holes:
                draw.polygon(list(hole.coords),fill=236)
            row.append({'outline':fmt(part.exterior),'holes':[fmt(h) for h in holes]})
        if not row:
            raise ValueError(letter)
        rows.append({'letter':letter,'outlines':row})
    with p.local_reference.open('rb') as image:
        sha=file_digest(image,'sha256').hexdigest()
    record={'image':SOURCE,'original_sha256':sha,'corners_xy_original_px':CORNERS,'original_size_px':list(source.size),
            'featured_handwriting':'賀丹青堂','glyph_patches_uv':rows,
            'method':'Perspective rectification and light lettering isolation. Vector shapes are for editable display. Plaque relief is not measured.'}
    (DIR/'实拍题字矢量轮廓.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if p.preview:
        preview.resize((960,190)).save(p.preview)
    print('glyphs',[(t['letter'],len(t['outlines'])) for t in rows])

if __name__=='__main__':
    main()
