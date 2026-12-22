"""Editable exterior lettering from the seven normalized Noto Sans CJK SC glyphs.

The vertex data are distributed with the upstream SIL Open Font License.
"""
from pathlib import Path
import json

from zijing_geometry import SOURCES

LETTERING=json.loads((Path(__file__).resolve().parent/"zijing_letters.json").read_text("utf-8"))


def sign(mesh,character,key,x,y,z,height,depth=.013,paint="metal"):
    glyph=LETTERING[character]
    pts=[]
    faces=[]
    ids={}

    def p(q,k):
        code=(round(q[0],6),round(q[1],6),k)
        if code not in ids:
            ids[code]=len(pts)
            pts.append((x-depth*k,y-height*q[0],z+height*q[1]))
        return ids[code]

    for piece in glyph["pieces"]:
        for cap in piece["caps"]:
            faces.append(tuple(p(q,1) for q in cap))
            faces.append(tuple(p(q,0) for q in reversed(cap)))
        for ring in piece["rings"]:
            for a,b in zip(ring,ring[1:]+ring[:1]):
                face=(p(b,1),p(a,1),p(a,0),p(b,0))
                if len(set(face))==4:
                    faces.append(face)
    mesh.mesh(key,pts,faces,paint,"finish",source=SOURCES["west"],state="photo_estimated",scope="site")
    return glyph["width"]*height


def west_signs(mesh):
    v=9.46
    for n,character in enumerate("紫荆园"):
        w=sign(mesh,character,f"west-hotel-sign-glyph-{n+1}",-.116,v,17.55,.30)
        v-=w+.16
    v=1.417
    for n,character in enumerate("259"):
        w=sign(mesh,character,f"west-hotel-number-{n+1}",-.044,v,17.905,.067,depth=.002,paint="dark")
        v-=w+.012
    for n,character in enumerate("紫荆园餐厅"):
        sign(mesh,character,f"west-dining-sign-{n+1}",.328,15.97,18.09-n*.195,.138,depth=.010)
