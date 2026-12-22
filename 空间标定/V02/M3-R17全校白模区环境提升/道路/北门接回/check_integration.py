"""Verify the append API and export actual crossed world-space mesh sections."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_north import mesh_receipt
from capture_north import import_objects
from north_common import CITY, CLIP_NOTE, DECK, HERE, NATIVE, PAVING, PBR_REVIEW, SELECTION, TARGET_PBR, WORK, fingerprint, put, read
from north_gate17 import apply, collect, make_tree, native_trees, review, stable, top, triangles, world_vertices


INTEGRATED=WORK/"北门集成回读.blend"
INTEGRATED_RECEIPT=HERE/"北门追加保存回读.json"
SEC={"机动车铺面":CITY+"GROUND/carriageway","机动车箱涵":CITY+"STRUCT/BOX/ROOF",
     "慢行铺面（地下）":CITY+"GROUND/slow_covered_concrete","慢行铺面（明段）":CITY+"GROUND/slow_grade_black",
     "北门广场承托":DECK,"实体花岗岩铺石":PAVING,"滨江步道":CITY+"GROUND/promenade",
     "江岸墙体":CITY+"WATER/QUAY/WALL","江岸压顶":CITY+"WATER/QUAY/COPING","珠江水面":CITY+"GROUND/pearl_water",
     "上盖公共地表":CITY+"GROUND/city_ground","岸边步行铺面":CITY+"GROUND/edge_paving"}


def section_at(obj,x):
    local=world_vertices(obj)[triangles(obj)]
    local=local[(local[:,:,0].min(axis=1)<=x)&(local[:,:,0].max(axis=1)>x)]
    pairs=[]
    for tri in local:
        ends=[]
        for a,b in zip(tri,np.roll(tri,-1,axis=0)):
            if min(a[0],b[0])<=x<max(a[0],b[0]):
                dot=a+(x-a[0])/(b[0]-a[0])*(b-a)
                ends.append(dot[1:].tolist())
        if len(ends)==2:
            pairs.append(ends)
    return pairs


def integrate(scene):
    context,original=import_objects(scene,TARGET_PBR,[r["name"] for r in read(SELECTION)["matching_target_names"]])
    context.name="R17 · 北界原保存瓦片"
    original_by_id={stable(o):o for o in original}
    baseline=mesh_receipt(original_by_id)
    joined=apply(scene)
    repeated=apply(scene)
    if not repeated.get("previously_loaded") or len(bpy.data.scenes)!=1:
        raise ValueError("独立外接集合追加不满足单次装配")
    report=review(scene)
    if not report["passed"] or mesh_receipt(original_by_id)!=baseline:
        raise ValueError("北门追加改变了 R17 地表网格或公共高程")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(INTEGRATED),compress=True)
    put(INTEGRATED_RECEIPT,{"pre_save_R17_receipts":baseline,"append":joined,"reapply":repeated,
                            "saved_sha256":fingerprint(INTEGRATED)})


def edge_pairs(scene,received):
    native,_=native_trees(scene)
    extension=make_tree([received[oid] for oid in (DECK,PAVING,NATIVE,CITY+"GROUND/city_ground")])
    points=read(CLIP_NOTE)["foot_way"]
    pairs=[]
    for side in (-.73,0.,.73):
        chain=[p for p in points if p["side"]==side]
        start=np.asarray(next(p["xy"] for p in chain if top(native,p["xy"]) is not None))
        end=np.asarray(next(p["xy"] for p in chain if top(native,p["xy"]) is None))
        axis=(end-start)/np.linalg.norm(end-start)
        a,b=start.copy(),end.copy()
        for _ in range(20):
            center=(a+b)/2
            if top(native,center) is None:
                b=center
            else:
                a=center
        center=(a+b)/2
        gap_in,gap_out=center-.01*axis,center+.01*axis
        za,zb=top(native,gap_in),top(extension,gap_out)
        pairs.append({"edge_xy_m":center.tolist(),"side_m":side,"sample_offset_each_side_m":.01,
                      "native_m":za,"outer_m":zb,"edge_delta_m":None if za is None or zb is None else abs(za-zb)})
    return pairs


def verify_integrated(scene):
    saved=read(INTEGRATED_RECEIPT)
    baseline=saved["pre_save_R17_receipts"]
    native=mesh_receipt({stable(o):o for o in scene.objects if stable(o) in baseline})
    report=review(scene)
    received=collect(scene)
    gate=mesh_receipt(received)
    expected=read(PBR_REVIEW)["saved_meshes"]
    matches_native=native==baseline
    matches_gate=gate==expected
    paired=edge_pairs(scene,received)
    paired_ok=all(row["edge_delta_m"] is not None and row["edge_delta_m"]<.03 for row in paired)
    passed=matches_native and matches_gate and report["passed"] and paired_ok and len(bpy.data.scenes)==1 and len(bpy.data.libraries)==0
    put(INTEGRATED_RECEIPT,saved|{"passed":passed,"saved_library":{"unchanged_R17":matches_native,"unchanged_gate":matches_gate,
                            "object_count":len(received),"scene_count":len(bpy.data.scenes),"external_link_count":len(bpy.data.libraries)},
                            "reopened":report,"paired_10mm_paving_edges":paired})
    if not passed:
        raise ValueError("北门与 R17 真值接处追加保存回读异常")
    sections={}
    for label,x in (("covered",181.45),("open_east",239.75)):
        data={name:section_at(received[key],x) for name,key in SEC.items()}
        for name,obj in native_objects(scene,baseline).items():
            data[name]=section_at(obj,x)
        sections[label]={"X_m":x,"section_segments_YZ_m":data}
    put(HERE/"保存网格滨江实际剖面.json",sections)
    print("North independent append passed",len(received),report["boundary"],flush=True)


def native_objects(scene,baseline):
    return {f"原R17北界 / {stable(o)}":o for o in scene.objects if stable(o) in baseline}


if __name__=="__main__":
    choice=sys.argv[sys.argv.index("--")+1]
    if choice=="join":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        integrate(bpy.context.scene)
    elif choice=="verify":
        verify_integrated(bpy.context.scene)
    else:
        raise ValueError(choice)
