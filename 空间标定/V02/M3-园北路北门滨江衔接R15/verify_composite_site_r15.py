"""Verify interior space and compare the actual preserved outdoor surface owners."""

import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r15 import GATE,REVIEW,WHITE,WORK,digest,read,write
from verify_indoor_guards import inspect_inside,height,mesh_bvh


NATIVE="R15/CONTEXT/GROUND"
HALL="local-frozen-land-display-contact-and-entry-transition"
GEO="SITE-graded-surface"
R14="R11/SITE/GROUND/359-BASEMENT-CLIP"


def current(file,probes,inside):
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    by={o.get("component_id"):o for o in scene.objects if o.type=="MESH" and o.get("component_id") and not o.hide_render}
    all_ground={key:mesh_bvh(by[key]) for key in (NATIVE,HALL,GEO,R14)}
    a={}
    for key,records in probes.items():
        built=mesh_bvh(by[key])
        out=[]
        for row in records["samples"]:
            x,y=row["xy_m"]
            sources=[(z,c) for c,tree in all_ground.items() if (z:=height(tree,x,y)) is not None]
            assert sources,(key,x,y)
            visible=max(sources)
            fixture=height(built,x,y)
            assert fixture is not None,(key,x,y)
            top=max(visible[0],fixture)
            out.append({"xy":row["xy_m"],"visible_site_z_m":top,"construction_z_m":fixture,"native_owner":visible[1]})
        a[key]=out
    result={}
    if inside:
        result=inspect_inside(by,{k:tree for k,tree in all_ground.items() if k!=R14},
                              read(GATE/"室内地表保护域.geojson")["features"])
        assert not any(row["room_volume_intersection_count"] for row in result.values())
    return a,result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--scene",type=Path,default=WHITE)
    p.add_argument("--earlier",type=Path,default=WORK/"R15白模试验基线-d75929bf.blend")
    p.add_argument("--out",type=Path,default=REVIEW/"室内地表保护终验.json")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    pre=read(GATE/"室内地表_修前保存版回读.json")["outdoors"]
    old,_=current(args.earlier,pre,False)
    real,inside=current(args.scene,pre,True)
    qa={}
    for key,new in real.items():
        before=old[key]
        height_diff=max(abs(a["visible_site_z_m"]-b["visible_site_z_m"]) for a,b in zip(before,new,strict=True))
        step_diff=max(abs(a["construction_z_m"]-b["construction_z_m"]) for a,b in zip(before,new,strict=True))
        assert step_diff<.003,(key,step_diff)
        qa[key]={"entries":len(new),"visible_change_m":height_diff,"structure_change_m":step_diff,
                 "support_owner_changes":sum(a["native_owner"]!=b["native_owner"] for a,b in zip(before,new,strict=True))}
    # Previously duplicated lower surfaces may switch owner after the cut. With
    # the original approach pavers and steps included, their visible grade must stay put.
    assert all(q["visible_change_m"]<.031 for q in qa.values()),qa
    write(args.out,{"candidate_sha256":digest(args.scene),"earlier_white_sha256":digest(args.earlier),
                    "inside":inside,"outdoors_after_owner_merge":qa,"passed":True})
    print("OUTDOOR R15",sum(q["entries"] for q in qa.values()),"PASS",flush=True)


if __name__=="__main__":
    main()
