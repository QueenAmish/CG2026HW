"""Read the actual R09 and R15 terrain layers in the R16 crop."""

import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
WORK=HERE/"取证暂存"
sys.path.insert(0,str(HERE))
from inspect_inputs_r16 import R09,V02,digest
from read_contacts_r16 import world_data


BASES={
    "R09":(R09/"中山大学南校园_全校园环境R09.blend","ee5da2e3c856a352941a8fb85f146f6985798cca50dc60814dff9df57b327338"),
    "R15":(V02/"M3-园北路北门滨江衔接R15/松园湖至北门滨江_接续精修R15.blend",
           "3af7d105313ea2c261ca7ad50e7f70301dd70c687377f0475a578cb163327b34"),
}
CROP=(-50.,331.,160.,517.)


def key(o):
    return o.get("component_id") or o.get("feature_id") or o.name


def site_role(o):
    cid=key(o)
    if o.get("environment_role")=="continuous_surface":
        return "water" if o.get("surface_kind")==2 else "terrain"
    if (o.data.attributes.get("source_surface_code") is not None or
        cid.startswith(("R11/SITE/GROUND/","R10/SITE/GROUND","R15/CONTEXT/GROUND"))):
        return "terrain"
    return None


def world_box(obj):
    from mathutils import Vector
    points=np.asarray([list(obj.matrix_world @ Vector(p)) for p in obj.bound_box])
    return points[:,:2].min(0),points[:,:2].max(0)


def export(edition,p,expected):
    if digest(p)!=expected:
        raise RuntimeError(f"Different locked {edition} scene")
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    box_a=np.asarray(CROP[:2]);box_b=np.asarray(CROP[2:])
    scene=bpy.context.scene
    components=[]
    triangles=[]
    source=[]
    added={}
    for obj in scene.objects:
        if obj.type!="MESH" or obj.hide_render:
            continue
        part=obj.get("part_id","")
        if str(part).endswith(("000010","000011","000037","000038")):
            added[part]=added.get(part,0)+1
        role=site_role(obj)
        if not role:
            continue
        lo,hi=world_box(obj)
        if np.any(lo>box_b) or np.any(hi<box_a):
            continue
        v,f,_,area=world_data(obj)
        xyz=v[f[area>1.e-8]]
        if not len(xyz):
            continue
        use=np.all(xyz[:,:,:2].max(1)>=box_a,axis=1)&np.all(xyz[:,:,:2].min(1)<=box_b,axis=1)
        xyz=xyz[use]
        if not len(xyz):
            continue
        source.extend([len(components)]*len(xyz))
        triangles.extend(xyz)
        components.append({"id":key(obj),"role":role,"triangles":len(xyz)})
    archive=WORK/(edition+"_区域实际承托三角.npz")
    np.savez_compressed(archive,triangles=np.asarray(triangles).reshape(-1,3,3),source_index=np.asarray(source,np.int32))
    assert digest(p)==expected
    result={"scene_sha256":expected,"terrain_triangle_archive":archive.name,"layer_components":components,
            "visible_preexisting_building_components":added}
    print(edition,len(triangles),components,added,flush=True)
    return result


if __name__=="__main__":
    meta={k:export(k,*v) for k,v in BASES.items()}
    (WORK/"R09与R15接地区域索引.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf8")
