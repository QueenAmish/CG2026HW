"""Independent local contact tests for re-seated pavers, column feet, and half-steps."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from song_common import HERE, R12, read, write
from songyuan17 import LANDING, PIERS, TREAD, cid, height, loops, take, tree, visible_assets, world


def plain(s,values):
    a=np.asarray([v for v in values if v is not None],dtype=float)
    return {"hit_count":len(a),"attempted":s,"minimum_m":float(a.min()) if len(a) else None,
            "percentile_5_m":float(np.quantile(a,.05)) if len(a) else None,"median_m":float(np.median(a)) if len(a) else None,
            "percentile_95_m":float(np.quantile(a,.95)) if len(a) else None,"maximum_m":float(a.max()) if len(a) else None}


def piers(by,index):
    old=read(R12/"临湖"/"临湖保存版回读.json")["rear_colonnade_footing_controls_local"]
    current=by[PIERS]
    t=np.asarray(current.matrix_world,dtype=float)
    points=np.asarray(old)@t[:3,:3].T+t[:3,3]
    built=tree([current])
    seq=[]
    for xyz in points:
        top=height(index,xyz[:2],xyz[2]+.84)
        bottom=built.ray_cast((*xyz[:2],xyz[2]-.12),(0.,0.,1.),.28)[0]
        err=None if top is None or bottom is None else top-bottom.z
        seq.append({"xy":xyz[:2].tolist(),"target_ground_m":float(xyz[2]),"actual_ground_m":top,"foot_m":float(bottom.z) if bottom is not None else None,"embedded_m":err})
    return {"passed":len(seq)==6 and all(p["embedded_m"] is not None and .009<p["embedded_m"]<.029 for p in seq),"pile_bases":seq}


def steps(by,surface):
    original=tree([by[TREAD]])
    step=tree([by[LANDING]])
    a=np.array((296.9134521484,369.7111206055));b=np.array((298.0670166016,370.7131652832))
    tangent=b-a
    normal=np.array((tangent[1],-tangent[0]))/np.linalg.norm(tangent)
    rises=[]
    for u in np.linspace(.089,.986,97):
        p=a+tangent*u
        up=height(original,p-normal*.0025,9.6)
        half=height(step,p+normal*.251,9.6)
        down=height(surface,p+normal*.531,9.6)
        overlap=step.ray_cast((*(p+normal*.005),8.2),(0.,0.,1.),2.)[0]
        actual=height(surface,p-normal*.0025,9.6)
        if None not in (up,half,down,overlap,actual):
            rises.append([half-down,up-half,actual-float(overlap.z)])
    check=np.asarray(rises) if rises else np.empty((0,3))
    passed=len(check)==97 and np.all((check[:,:2]>.015)&(check[:,:2]<.181)) and np.min(check[:,2])>.010
    return {"passed":bool(passed),"sections":len(check),"first_rise":plain(97,check[:,0]),"second_rise":plain(97,check[:,1]),
            "body_ground_overlap":plain(97,check[:,2])}


def paver(obj,index):
    data=obj.data
    pts=world(obj)[loops(data)]
    cross=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]);height_field=cross[:,2]
    size=np.linalg.norm(cross,axis=1)
    use=np.flatnonzero((size>.001)&(height_field>.70*size))
    prefix="r12_road_" if "R12/" in cid(obj) else "r11_paving_"
    unit=data.attributes.get(prefix+"unit")
    if unit is None:
        unit=next((v for v in data.attributes if v.domain=="FACE" and ("stone" in v.name or "paver" in v.name) and ("id" in v.name or "unit" in v.name)),None)
    edges=data.attributes.get(prefix+"edging")
    parents=take(data.loop_triangles,"polygon_index",len(pts),"i4")
    if edges:
        flags=take(edges.data,"value",len(edges.data),"i4")
        use=use[flags[parents[use]]==0]
    if unit:
        codes=take(unit.data,"value",len(unit.data),"i4")[parents[use]]
        order=np.argsort(-height_field[use],kind="stable")
        first=np.unique(codes[order],return_index=True)[1]
        use=use[order[first]]
    else:
        use=use[::max(1,len(use)//1700)]
    samples=pts[use].mean(axis=1)
    gaps=[]; over=[]
    for x,y,z in samples:
        original=height(index,(x,y),z+.45)
        gap=z-original if original is not None else None
        gaps.append(gap)
        if gap is None or gap<-.009 or gap>.076:
            over.append({"xy":[x,y],"top_m":z,"surface_m":original,"clearance_m":gap})
    return {"supports":plain(len(use),gaps),"units_with_very_high_or_buried_tops":len(over),"examples":over[:25],
            "passed":bool(len(use) and not over)}


def check(scene):
    by=visible_assets(scene)
    supports=[o for o in scene.objects if o.type=="MESH" and not o.hide_render and cid(o).startswith("CAMPUS/TERRAIN/") and
              cid(o).rsplit("/",1)[-1] in {"0","1"} and cid(o).split("/")[3]=="1"]
    floor=tree(supports)
    scene.update_tag()
    result={"shansitang_pillars":piers(by,floor),"north_lakeside_half_step":steps(by,floor),
            "pavers":{key:paver(by[key],floor) for key in ("R11/PAVING/P01","R11/PAVING/P02","R11/PAVING/P03","R12/ROAD/N01")}}
    result["passed"]=result["shansitang_pillars"]["passed"] and result["north_lakeside_half_step"]["passed"] and all(q["passed"] for q in result["pavers"].values())
    return result


if __name__=="__main__":
    report=check(bpy.context.scene)
    phase=sys.argv[sys.argv.index("--")+1]
    write(HERE/(phase+"柱脚铺石与半阶回读.json"),report)
    print(str(report)[:4600],flush=True)
