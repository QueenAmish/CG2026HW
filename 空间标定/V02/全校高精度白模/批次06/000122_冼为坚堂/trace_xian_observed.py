"""Trace observed facade lettering and map outlines without distributing source pixels."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, binary_opening, gaussian_filter
from shapely.geometry import box, mapping
from shapely.ops import unary_union


def save(path,source,mask,meta,simplify,min_area):
    ny,nx=mask.shape
    cells=[]
    for j,row in enumerate(mask):
        edges=np.flatnonzero(np.diff(np.r_[False,row,False]))
        cells.extend(box(a/nx,1-(j+1)/ny,b/nx,1-j/ny) for a,b in zip(edges[::2],edges[1::2]))
    outline=unary_union(cells)
    result=[mapping(x.simplify(simplify,preserve_topology=True)) for x in getattr(outline,"geoms",(outline,))
            if x.geom_type=="Polygon" and x.area>min_area]
    path.write_text(json.dumps({**meta,"image_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
                               "regions":result},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return len(result)


def trace(plaque,statue,output):
    photo=Image.open(plaque).convert("RGB")
    quad=(447,240,448,282,652,277,649,230)
    board=photo.transform((450,110),Image.Transform.QUAD,quad,resample=Image.Resampling.BICUBIC)
    gray=np.mean(np.asarray(board),axis=2)
    strokes=(gray+19<gaussian_filter(gray,7.5)) & (gray<167)
    strokes[:6]=strokes[-6:]=False
    strokes[:,:7]=strokes[:,444:]=False
    letters=save(output/"实拍门匾描迹.json",plaque,binary_closing(strokes,iterations=2),
                 {"source":"XW-ENT25","plaque_quad_original_px":quad},.003,.00018)
    picture=np.asarray(Image.open(statue).convert("RGB").resize((520,346)),dtype=np.int16)
    x=np.ogrid[:520][None,:]
    R,G,B=picture[:,:,0],picture[:,:,1],picture[:,:,2]
    shapes=(R>153)&(R-G>-5)&(R-B>-8)&((x<205)|(x>380))
    map_parts=save(output/"实拍地图浮雕.json",statue,binary_opening(binary_closing(shapes,iterations=2)),
                   {"source":"XW-YANG-PHOTO","scope":"visible Pacific-centred relief silhouettes"},.0035,.00056)
    if letters<5 or map_parts<3:
        raise ValueError(f"trace too sparse: {letters} / {map_parts}")
    print(letters,map_parts)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("plaque",type=Path)
    p.add_argument("statue",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    trace(a.plaque,a.statue,a.output)
