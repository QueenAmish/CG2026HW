"""Select only the signed L02 site and host meshes; record true multi-hit rays."""

from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from l02_data import (AS_IS,BANK,BUILDING,EINDEX,LAND,META,NEIGHBOR,PIX,POSE,REGISTRY,ROI,TRI,WORK,cid,read,sha,write)


def covering(box):
    lo,hi=box
    x,y,X,Y=ROI
    return lo[0]<X and hi[0]>x and lo[1]<Y and hi[1]>y


def add_terrain(scene):
    prefixes=("CAMPUS/TERRAIN/","CAMPUS/R05/PAVING/east_teaching","CAMPUS/R06/ENTRY/000291",
              "CAMPUS/PAVE/","CAMPUS/R17/EXTRA/")
    eligible={r["name"] for r in read(EINDEX) if r["kind"]=="MESH" and r["visible"]
              and r["id"].startswith(prefixes) and covering(r["bounds"])}
    with bpy.data.libraries.load(str(LAND),link=False) as (old,new):
        extras={n for n in old.objects if any(s in n for s in ("一教西阶","一教西门","一教坡","西阶与逸仙路","L02"))}
        new.objects=sorted((eligible&set(old.objects))|extras)
    g=bpy.data.collections.new("L02 · 当前地表选读")
    scene.collection.children.link(g)
    for o in new.objects:
        if o and cid(o)!="SYSU-SC/DISPLAY_TERRAIN":
            g.objects.link(o)
    return g


def build_data(scene,include_interior=True):
    site=add_terrain(scene)
    for path,code in ((BUILDING,"000291"),(NEIGHBOR,"000051")):
        if not path.exists():
            continue
        with bpy.data.libraries.load(str(path),link=False) as (archive,local):
            names=[f"R17_Out_{code}"]
            if code=="000291" and include_interior:
                names.append(f"R17_In_{code}")
            local.collections=[c for c in names if c in archive.collections]
        for c in local.collections:
            scene.collection.children.link(c)
    scene.view_layers[0].update()
    return site


def ndarray(seq,key,shape,dtype):
    dest=np.empty(shape,dtype)
    seq.foreach_get(key,dest.ravel())
    return dest


def raw_entries():
    out={}
    for components in read(REGISTRY)["parts"].values():
        for row in components:
            out.setdefault(row[2],[]).append(row)
    return out


def capture(scene):
    catalogue=raw_entries()
    data={};table=[]
    focus=np.array(read(BANK)["axis"]["toe"])
    axis=np.array([read(BANK)["axis"][s] for s in ("s","u")])
    a,b,c,d=ROI
    for obj in scene.objects:
        if obj.type!="MESH" or obj.hide_render or not len(obj.data.polygons):
            continue
        mesh=obj.data
        xyz=ndarray(mesh.vertices,"co",(len(mesh.vertices),3),"f4").astype(float)
        transform=np.asarray(obj.matrix_world,dtype=float)
        xyz=xyz@transform[:3,:3].T+transform[:3,3]
        mesh.calc_loop_triangles()
        v=ndarray(mesh.loop_triangles,"vertices",(len(mesh.loop_triangles),3),"i4")
        f=ndarray(mesh.loop_triangles,"polygon_index",len(v),"i4")
        mat=ndarray(mesh.polygons,"material_index",len(mesh.polygons),"i4")
        t=xyz[v]
        lo,hi=t.min(1),t.max(1)
        keep=(lo[:,0]<c)&(hi[:,0]>a)&(lo[:,1]<d)&(hi[:,1]>b)&(lo[:,2]<21)&(hi[:,2]>15.5)
        if not keep.any():
            continue
        identity=cid(obj)
        part=np.zeros(len(mesh.polygons),dtype="i4")
        names=[identity]
        for k,_,_,_,_,start,count,_ in catalogue.get(obj.name,()):
            part[start:start+count]=len(names)
            names.append(k)
        local=(xyz[:,:2]-focus)@axis.T
        xyz=np.column_stack((local,xyz[:,2]))
        key=f"m{len(table):04d}"
        data[key]=xyz[v[keep]]
        data[key+"_faces"]=f[keep]
        data[key+"_part"]=part[f[keep]]
        data[key+"_mat"]=mat[f[keep]]
        table.append({"id":identity,"name":obj.name,"token":key,"parts":names,
                      "names":[s.material.name if s.material else "" for s in obj.material_slots],
                      "count":len(data[key]),"faces":len(mesh.polygons)})
    np.savez_compressed(TRI,**data)
    write(META,{"source":sha(LAND),"building":sha(BUILDING),"records":table})
    return table


def cast(scene):
    lens=read(POSE)["lens"]
    projection=Matrix(read(POSE)["projection"])
    start=projection.translation
    turn=projection.to_3x3()
    deps=bpy.context.evaluated_depsgraph_get()
    catalogue=raw_entries()
    points={"red_column_gap":[(x,y) for x in (815,827,837,850,864,879,895,908)
                              for y in (352,360,368,375,382,390,399)],
            "grass_and_old_edging":[(x,y) for x in (183,202,221,243,267,293,320,345,367)
                                   for y in (313,324,332,343,352,361,378)],
            "possibly_open_subfloor":[(x,y) for x in (781,809,845,899) for y in (350,375,391)]}
    if (request:=WORK/"暗带亮度选点.json").exists():
        points["actual_dark_pixels"]=[tuple(p["pixel"]) for p in read(request)]
    result={}
    for label,pairs in points.items():
        scans=[]
        for x,y in pairs:
            local=Vector(((x+.5-456)*36/(912*lens),(285-y-.5)*36/(912*lens),-1.0))
            ray=(turn@local).normalized()
            origin=start.copy()
            hits=[]
            for depth in range(6):
                hit,p,n,f,obj,_=scene.ray_cast(deps,origin,ray,distance=95)
                if not hit:
                    break
                material_name=""
                mesh=obj.evaluated_get(deps)
                if mesh.type=="MESH" and 0<=f<len(mesh.data.polygons):
                    slot_index=mesh.data.polygons[f].material_index
                    if slot_index<len(mesh.material_slots) and mesh.material_slots[slot_index].material:
                        material_name=mesh.material_slots[slot_index].material.name
                part=next((r[0] for r in catalogue.get(obj.name,()) if r[5]<=f<r[5]+r[6]),cid(obj))
                hits.append({"component":part,"obj":cid(obj),"object_name":obj.name,"poly":f,
                             "xyz":[round(q,6) for q in p],"normal":[round(q,4) for q in n],"mat":material_name,
                             "distance":round((p-start).length,5)})
                origin=p+ray*.0013
            scans.append({"pixel":[x,y],"hits":hits})
        result[label]=scans
    write(PIX,result)
    return result


def main():
    pose=read(POSE)
    if sha(LAND)!=pose["whole_source"] or sha(BUILDING)!=pose["model_signatures"]["000291"]:
        raise ValueError("L02 地表或分栋签名不符")
    WORK.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    build_data(scene)
    tab=capture(scene)
    results=cast(scene)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(AS_IS),compress=True)
    print("L02_CAPTURE",len(tab),sum(r["count"] for r in tab),{k:len(v) for k,v in results.items()},
          AS_IS.stat().st_size,flush=True)


if __name__=="__main__":
    if "--pixels" in sys.argv:
        bpy.ops.wm.open_mainfile(filepath=str(AS_IS),use_scripts=False,load_ui=False)
        points=cast(bpy.context.scene)
        print("L02_PIXELS",[(r,len(z)) for r,z in points.items()],flush=True)
    else:
        main()
