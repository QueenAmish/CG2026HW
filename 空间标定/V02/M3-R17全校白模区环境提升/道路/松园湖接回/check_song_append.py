"""Prove the public API against selectively appended R3 and the independent North Lake controls."""

from pathlib import Path
from hashlib import sha256
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture_song import BASE_NOTE, scene_input, save
from song_common import HERE, R17, R3_BASE, WORK, read, sha, write
from songyuan17 import BED, LANDING, PIERS, SOURCE_ID, TERRACE, TREAD, WATER_Z, apply, cid, loops, review, visible_assets, world


OUT=WORK/"R3松园湖和北湖去旧岸有限追加回读.blend"
NOTE=HERE/"R3局部追加与北湖去面兼容回读.json"


def footprint_bytes(obj,remote=False,local=False):
    pts=world(obj)[loops(obj.data)]
    if remote:
        pts=pts[pts[:,:,1].min(axis=1)>447.]
    if local:
        pts=pts[(pts[:,:,0].max(axis=1)>235.)&(pts[:,:,1].max(axis=1)>321.)&(pts[:,:,1].min(axis=1)<426.)]
    return sha256(np.ascontiguousarray(pts).tobytes()).hexdigest()


def library_records():
    reports=[]
    for lib in bpy.data.libraries:
        reports.append({"path":lib.filepath,"usage_counter":lib.users,"linked_id_count":len(lib.users_id),
                        "linked_examples":[str(i.name) for i in list(lib.users_id)[:12]]})
    return reports


def input_subset(scene):
    names=[row["name"] for row in read(BASE_NOTE)[1]["records"]]
    names.extend(["E+00 N+02 · 接地与绿地","北湖 · 实景长岸水体","北湖 · 随坡葱茏草地 P11"])
    group,objects,absent=scene_input(scene,R3_BASE,names,token="R3 接合实际瓦片")
    if absent:
        raise ValueError(f"R3 接合实证选择未找到：{absent}")
    return objects


def join(scene):
    original=input_subset(scene)
    libraries_before=library_records()
    same={cid(o):footprint_bytes(o,remote=True) for o in original if cid(o) in {"CAMPUS/TERRAIN/0/1/0","CAMPUS/TERRAIN/1/1/0"}}
    north={cid(o):footprint_bytes(o) for o in original if "R17-LAKE" in cid(o) or cid(o)=="R15/CONTEXT/NORTH-LAKE"}
    first=apply(scene)
    libraries_after=library_records()
    second=apply(scene)
    if not second["contact"].get("previously_loaded"):
        raise ValueError("松园湖重复调用在实际接收场景未识别同一层")
    after=review(scene)
    remote_check={cid(o):footprint_bytes(o,remote=True) for o in original if cid(o) in same}
    if same!=remote_check or not after["passed"]:
        raise ValueError("松园湖接入改变了北缘原网格或合缝失败")
    song_after={cid(o):footprint_bytes(o,local=True) for o in original if cid(o) in same}
    sys.path.insert(0,str(R17))
    from old_rim17 import clear_old_rim
    removed=clear_old_rim(scene)
    before_reopen=review(scene)
    unchanged={cid(o):footprint_bytes(o) for o in original if cid(o) in north}
    song_after_north={cid(o):footprint_bytes(o,local=True) for o in original if cid(o) in same}
    if unchanged!=north or song_after_north!=song_after or not before_reopen["passed"]:
        raise ValueError("北湖旧竖面工序与松园湖接合冲突")
    save(OUT)
    write(NOTE,{"R3_source_sha256":sha(R3_BASE),"save_sha256":sha(OUT),"apply":first,"reapply":second,"north_rim_changed":removed,
                "read_after_north_rim":before_reopen,"preserved_north_source_tiles":north,"unrelated_native_geometry_passed":same==remote_check,
                "songyuan_triangles_after_north_rim_unchanged":song_after,"runtime_libraries_before":libraries_before,
                "runtime_libraries_after":libraries_after})
    print("R3 append library records before/after",libraries_before,libraries_after,flush=True)


def verify(scene):
    report=read(NOTE)
    reopened=review(scene)
    report["reopened"]=reopened
    report["saved_sha256_verified"]=sha(OUT)==report["save_sha256"]
    received={cid(o):footprint_bytes(o) for o in scene.objects if cid(o) in report["preserved_north_source_tiles"]}
    report["north_independent_parts_unchanged"]=received==report["preserved_north_source_tiles"]
    local={cid(o):footprint_bytes(o,local=True) for o in scene.objects if cid(o) in report["songyuan_triangles_after_north_rim_unchanged"]}
    report["songyuan_local_triangles_unchanged_on_reopen"]=local==report["songyuan_triangles_after_north_rim_unchanged"]
    report["external_libraries"]=len(bpy.data.libraries)
    report["reopen_library_records"]=library_records()
    report["passed"]=reopened["passed"] and report["saved_sha256_verified"] and report["north_independent_parts_unchanged"] and report["songyuan_local_triangles_unchanged_on_reopen"] and not bpy.data.libraries
    write(NOTE,report)
    print("R3 Songyuan and North Lake order",report["passed"],len(visible_assets(scene)),
          {k:len(v["removed"]) for k,v in report["north_rim_changed"].items()},reopened["face_tag_geometry_recovered"],flush=True)
    if not report["passed"]:
        raise ValueError("重开 R3 局部真实接合失败")
    sections(scene)


def slice_mesh(obj,axis,value,bounds):
    q=world(obj)[loops(obj.data)]
    trans=1-axis
    active=(q[:,:,axis].min(axis=1)<=value)&(q[:,:,axis].max(axis=1)>value)
    active&=(q[:,:,trans].min(axis=1)<bounds[1])&(q[:,:,trans].max(axis=1)>bounds[0])
    segments=[]
    for face in q[active]:
        line=[]
        for a,b in zip(face,np.roll(face,-1,axis=0)):
            if min(a[axis],b[axis])<=value<max(a[axis],b[axis]):
                cross=a+(value-a[axis])/(b[axis]-a[axis])*(b-a)
                line.append(cross[[trans,2]].tolist())
        if len(line)==2:
            segments.append(line)
    return segments


def sections(scene):
    original=[o for o in scene.objects if o.get(SOURCE_ID)]
    site=visible_assets(scene)
    cut={}
    for label,axis,value,bounds,components in (
        ("亭台穿湖",0,291.431,(334.,356.),{"实体亭台":TERRACE,"水下原湖床":BED,"亭台湿脚":"R10.GARDEN.pavilion.terrace.wet_toe"}),
        ("湖岸半阶",0,297.747,(369.,375.),{"原步带":TREAD,"接回半阶":LANDING,"水下原湖床":BED}),
        ("善思堂临水柱脚",1,381.198,(239.,254.),{"临水廊柱":PIERS,"原岸线基座":"R11.SHORE.north.retaining-body","水下原湖床":BED}),
        ("广场坡向",1,376.23,(370.,455.),{"广场实体板":"R12/ROAD/N01","西端雨箅":"R10.GARDEN.songtao.north.drain.1"}),
    ):
        info={row:slice_mesh(site[key],axis,value,bounds) for row,key in components.items()}
        info["现地接合承托"]=sum((slice_mesh(o,axis,value,bounds) for o in original),[])
        if label in {"亭台穿湖","湖岸半阶","善思堂临水柱脚"}:
            info["标高 8.63832 m"]=[[[bounds[0],WATER_Z],[bounds[1],WATER_Z]]]
        cut[label]={"axis":"X" if axis==0 else "Y","fixed_m":value,"distances_m":bounds,"segments":info}
    write(HERE/"保存版分层剖面.json",cut)


if __name__=="__main__":
    action=sys.argv[sys.argv.index("--")+1]
    if action=="join":
        bpy.ops.wm.read_factory_settings(use_empty=True)
    {"join":join,"verify":verify}[action](bpy.context.scene)
