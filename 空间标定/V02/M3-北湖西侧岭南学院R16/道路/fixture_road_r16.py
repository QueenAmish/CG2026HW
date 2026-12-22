"""Build a small, source-triangle-only carrier to test the road module independently."""

import numpy as np
import shapely as sh
from shapely.geometry import Polygon, shape

from plan_r16 import BUILDING, CELL_GRID, EXCLUSION, OLD_WU_PART, displayed_000011, tidy, triang
from survey_r16 import HERE, REGION, WORK, digest, local_native, previous_surfaces, read, write

FIXTURE=WORK/"道路白模独立底地.npz"
FIXTURE_INDEX=WORK/"道路白模独立底地索引.json"


def flatten_tri(t, area):
    s=Polygon(t[:,:2])
    if s.area<2.e-8 or not s.intersects(area):
        return
    if area.covers(s):
        yield t
        return
    q=s.intersection(area)
    if q.area<2.e-8:
        return
    a=np.linalg.inv((t[1:,:2]-t[0,:2]).T)
    h=t[1:,2]-t[0,2]
    for xy in triang(q):
        yield np.column_stack([xy,t[0,2]+(xy-t[0,:2])@a.T@h])


def main():
    specs=[]; arrays={}
    def packet(key,v,f,c,walk=None):
        slug=f"o{len(specs):02d}"
        specs.append({"key":key,"prefix":slug})
        for l,a in zip(("_v","_f","_code"),(v,f,c),strict=True):
            arrays[slug+l]=a
        if walk is not None:
            arrays[slug+"_walk"]=walk
    def indexed(key,tr,c,walk=None):
        coord,ff=np.unique(np.round(tr.reshape(-1,3),8),axis=0,return_inverse=True)
        packet(key,coord,ff.reshape(-1,3).astype(np.int32),c,walk)

    r15,old=previous_surfaces()
    for row,v,f,c in old:
        if row["role"]=="ground":
            packet(row["key"],v,f,c)
    legacy=shape(read(HERE/"R15保存地表排除域.geojson")["features"][-1]["geometry"])
    omit_patches=sh.union_all([shape(r["geometry"]) for r in read(EXCLUSION)["features"]],grid_size=CELL_GRID)
    selected=[]
    for src in read(BUILDING/"建筑自带地表投影.geojson")["features"]:
        meta=src["properties"]
        g=shape(src["geometry"])
        if meta["part_id"]==OLD_WU_PART:
            v,f=displayed_000011()
            g=shape(read(HERE/"地表走廊冲突断面.json")["R05_display_geometry_local"])
        else:
            with np.load(BUILDING/meta["npz"]) as ds:
                v,f=ds["vertices"],ds["faces"]
        target=tidy(g.intersection(REGION).difference(legacy))
        t=np.asarray([x for orig in v[f] for x in flatten_tri(orig,target)])
        indexed(meta["part_id"]+"/"+meta["source_component"],t,np.full(len(t),-2,np.int32))
        selected.append(target)
    approved_approaches=BUILDING/"011入口承托投影.geojson"
    approaches=[]
    if approved_approaches.exists():
        for side in ("east","west"):
            src=BUILDING/("011_"+side+"_入口承托.npz")
            with np.load(src) as authored:
                xyz=authored["triangles"]
                walk=authored["walk_surface"].astype(np.int32)
            key="R16/BUILDING/000011/ENTRY/SUPPORT-"+side.upper()
            indexed(key,xyz,np.full(len(xyz),-2,np.int32),walk)
            selected.append(tidy(sh.union_all(sh.polygons(xyz[:,:,:2]),grid_size=CELL_GRID)))
            approaches.append({"key":key,"source_sha256":digest(src)})
    cut=tidy(REGION.difference(sh.union_all([legacy,omit_patches,*selected],grid_size=CELL_GRID)))
    t,c,_=local_native()
    polys=sh.polygons(t[:,:,:2])
    id_=sh.STRtree(polys).query(cut,predicate="intersects")
    pieces=[]; labels=[]
    for k in id_:
        for q in flatten_tri(t[k],cut):
            pieces.append(q); labels.append(int(c[k]))
    indexed("R16/SITE/NATIVE",np.asarray(pieces),np.asarray(labels,np.int32))
    np.savez_compressed(FIXTURE,**arrays)
    write(FIXTURE_INDEX,{"R15_scene_sha256":r15,"scope":"道路回读底地，取 R15 实际裁边和四馆保存支承",
                         "architectural_approaches":approaches,"surfaces":specs})
    print("R16 road fixture",len(selected),len(pieces),flush=True)


if __name__=="__main__":
    main()
