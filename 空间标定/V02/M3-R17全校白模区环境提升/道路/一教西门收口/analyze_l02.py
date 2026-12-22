"""Read the shaded lip and the grass transition on the signed triangle layers."""

from collections import Counter
from dataclasses import dataclass

import numpy as np
import shapely as sh
from shapely.geometry import Point
from shapely.strtree import STRtree

from l02_data import BANK,META,PIX,SKETCH,TRI,WORK,read,write


TERRAIN_ID="CAMPUS/TERRAIN/0/1/0"
SOFFIT="L2_west_portico_bearing_slab"
EDGE="R17/BANK/000291/WEST/LANDING"
PAVING="CAMPUS/R06/ENTRY/000291"
MAIN="CAMPUS/R05/PAVING/east_teaching"


class Surface:
    def __init__(self,keys):
        all_tris=[];names=[];materials=[]
        with np.load(TRI) as data:
            for r in read(META)["records"]:
                node=r["token"]
                xyz=data[node]
                parts=data[node+"_part"]
                slots=data[node+"_mat"]
                for i,name in enumerate(r["parts"]):
                    if name not in keys:
                        continue
                    mask=parts==i
                    tri=xyz[mask]
                    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
                    keep=abs(normal[:,2])>1.e-8
                    tri=tri[keep]
                    if not len(tri):
                        continue
                    all_tris.append(tri)
                    names.extend([name]*len(tri))
                    materials.extend(r["names"][k] for k in slots[mask][keep])
        self.xyz=np.concatenate(all_tris)
        self.source=names
        self.materials=materials
        normal=np.cross(self.xyz[:,1]-self.xyz[:,0],self.xyz[:,2]-self.xyz[:,0])
        self.grad=normal[:,:2]/normal[:,2,None]
        self.tree=STRtree(sh.polygons(self.xyz[:,:,:2]))

    def heads(self,s,u,only=None):
        candidates=self.tree.query(Point(s,u),predicate="intersects")
        if only is not None:
            candidates=[i for i in candidates if self.source[i]==only]
        if not len(candidates):
            return []
        p=self.xyz[candidates,0]
        z=p[:,2]-np.einsum("ij,ij->i",np.array((s,u))-p[:,:2],self.grad[candidates])
        return sorted([(round(float(h),6),self.source[int(i)],self.materials[int(i)])
                       for h,i in zip(z,candidates)],reverse=True)


def relevant_pixels():
    luminance={tuple(r["pixel"]):r["luma"] for r in read(WORK/"暗带亮度选点.json")}
    pixels=[]
    for row in read(PIX)["actual_dark_pixels"]:
        level=luminance[tuple(row["pixel"])]
        if level>41:
            continue
        first=row["hits"][0] if row["hits"] else None
        pixels.append({"pixel":row["pixel"],"luma":level,"first":first})
    return pixels


def head(rows):
    return rows[0] if rows else None


def right_sections(slab):
    stations=[-9.3,-9.0,-8.7,-8.4,-8.1,-7.8]
    rows=[]
    for u in stations:
        row=[]
        for s in np.linspace(-5.13,-4.28,121):
            soil=head(slab.heads(s,u,TERRAIN_ID))
            levels=slab.heads(s,u,SOFFIT)
            low=levels[-1][0] if levels else None
            high=levels[0][0] if levels else None
            row.append([round(float(s),5),soil[0] if soil else None,low,high])
        rows.append({"u":u,"trace":row})
    return rows


def left_join(path):
    result=[]
    transitions=[]
    tested=0
    missing=0
    for u in (-1.5,-.85,-.25,.20,1.30,2.5,3.45,4.48,5.3,6.6,7.3):
        trail=[]
        last=None
        for s in np.arange(.8,3.66,.0025):
            hit=head(path.heads(s,u))
            tested+=1
            if hit is None:
                missing+=1
                trail.append([float(s),None,None])
                continue
            row={"s":round(float(s),5),"u":u,"z":hit[0],"object":hit[1],"material":hit[2]}
            if last and last["object"]!=row["object"] and row["s"]-last["s"]<.003:
                if row["object"]==TERRAIN_ID or last["object"]==TERRAIN_ID:
                    transitions.append({"u":u,"a":last,"b":row,"rise_m":round(row["z"]-last["z"],6)})
            last=row
            trail.append([row["s"],row["z"],row["object"]])
        result.append({"u":u,"trace":trail})
    return {"traces":result,"contact_transitions":transitions,"surface_samples":tested,"empty_samples":missing}


def main():
    dark=relevant_pixels()
    floor=Surface({TERRAIN_ID,SOFFIT,EDGE,MAIN,PAVING})
    right=right_sections(floor)
    left=left_join(floor)
    owner=Counter(r["first"]["component"] if r["first"] else "none" for r in dark)
    suspects=[row for row in left["contact_transitions"] if abs(row["rise_m"])>.025]
    print("right_dark",dict(owner),"left_sections",left["surface_samples"],left["empty_samples"],
          "level transitions",len(left["contact_transitions"]),"above .025",len(suspects),flush=True)
    for p in suspects:
        print("slope joint",p["u"],p["b"]["s"],p["rise_m"],p["a"]["object"],p["b"]["object"],flush=True)
    write(SKETCH,{"sources":{k:read(META)[k] for k in ("source","building")},
                  "right":{"dark_pixels":dark,"first_owner":dict(owner),"sections":right},
                  "left":left,
                  "stair_perspective":read(WORK/"一教西阶踏步与原图投影.json")})


if __name__=="__main__":
    main()
