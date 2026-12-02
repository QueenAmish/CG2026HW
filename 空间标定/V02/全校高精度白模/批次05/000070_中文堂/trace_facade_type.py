"""Create physically extruded facade lettering from the real photographed plaque and roundel."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, gaussian_filter
from shapely.geometry import box, mapping
from shapely.ops import unary_union


def contour(mask, layers, name, min_area):
    ny,nx=mask.shape
    pieces=[]
    for j,row in enumerate(mask):
        change=np.flatnonzero(np.diff(np.r_[False,row,False]))
        for x,u in zip(change[::2],change[1::2]):
            pieces.append(box(x/nx,1-(j+1)/ny,u/nx,1-j/ny))
    geometry=unary_union(pieces)
    for item in getattr(geometry,"geoms",(geometry,)):
        if item.geom_type=="Polygon" and item.area>min_area:
            outline=item.simplify(.003,preserve_topology=True)
            layers.append({"layer":name,"plan":mapping(outline),"normalized_plan_area":outline.area})


def run(photo, output):
    src=Image.open(photo).convert("RGB")
    plaque=(826,1326,832,1416,1198,1412,1181,1316)
    medallion=(929,1051,926,1203,1088,1207,1092,1051)
    letter_quad=src.transform((448,140),Image.Transform.QUAD,plaque,resample=Image.Resampling.BICUBIC)
    emblem_quad=src.transform((174,174),Image.Transform.QUAD,medallion,resample=Image.Resampling.BICUBIC)
    color=np.asarray(letter_quad,dtype=float)
    dark=np.mean(color,axis=2)
    with_letters=(color[:,:,0]-color[:,:,2]>29) & (color[:,:,1]-color[:,:,2]>15) & (dark<194)
    # Retain three photographed letters and skip the granite rim outside the plaque.
    with_letters[:8,:]=with_letters[-6:,:]=False
    with_letters[:,:34]=with_letters[:,420:]=False
    entries=[]
    contour(binary_closing(with_letters,iterations=2),entries,"letter",.00029)
    intensity=np.mean(np.asarray(emblem_quad),axis=2)
    yy,xx=np.ogrid[:174,:174]
    radius=((xx-81)/174)**2+((yy-88)/174)**2
    thin=(intensity+18<gaussian_filter(intensity,8)) & (radius<.348**2)
    contour(binary_closing(thin,iterations=1),entries,"roundel",.00020)
    if sum(x["layer"]=="letter" for x in entries)<3:
        raise ValueError("too few recoverable plaque strokes")
    output.write_text(json.dumps({"source":"ZW-FACADE","source_sha256":hashlib.sha256(photo.read_bytes()).hexdigest(),
                                  "plaque_quad_original_pixels":plaque,"roundel_quad_original_pixels":medallion,
                                  "regions":entries},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("photo",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    run(a.photo,a.output)
