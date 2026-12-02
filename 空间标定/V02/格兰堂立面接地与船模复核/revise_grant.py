"""Create a new auditable Grant Hall exterior, grade and polar exhibit revision."""

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PREVIOUS=HERE.parent/"格兰堂高精度白模"
sys.path.insert(0,str(PREVIOUS))

from assemble_white import BuildingFrame, TERRAIN, local_field, locks, read, save
from build_exterior import exterior_stairs
from facades_revision import flanks, north_facade, north_steps
from model_mesh import Meshes
from polar_exhibit import polar_boat
from site_contact import site_contact


def load(path):
    with gzip.open(path,"rt",encoding="utf-8") as f:
        return json.load(f)


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def mesh_key(row):
    return row["id"],hashlib.sha256(json.dumps(row,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def source_locks():
    locked=locks()
    if locked!=read(PREVIOUS/"冻结输入哈希.json"):
        raise ValueError("上轮使用的冻结数据发生变化")
    for path in (*PREVIOUS.glob("*.py"),PREVIOUS/"白模生成数据.json.gz",PREVIOUS/"房间陈设与证据.json",
                 PREVIOUS/"冻结输入哈希.json",PREVIOUS/"质量验收.json"):
        locked[path.relative_to(ROOT).as_posix()]=checksum(path)
    return locked


def assemble(output):
    sources=source_locks()
    data=load(PREVIOUS/"白模生成数据.json.gz")
    site=data["site"]
    evidence=read(HERE/"立面和船型依据.json")
    frame_row=data["references"]["building_frame"]
    origin=np.asarray(frame_row["origin_campus_XY_m"])
    u=np.asarray(frame_row["east_local_x"])
    frame=BuildingFrame(origin-u,origin+u)
    field=local_field(frame,load(TERRAIN))
    stage=Meshes()
    north_openings,below=north_facade(stage,site,field)
    sides=flanks(stage,site,field,evidence["flank_models"])
    north,stairs_report=north_steps(stage,site,field)
    foot=site["foot_y"]
    f0=field.z_mapping((0.,foot))[0]
    south,_=exterior_stairs(Meshes(),site["floors"][1],foot,f0,data["summaries"]["entry_steps"])
    grade=site_contact(stage,site,frame,field,south,north)
    site["site_base_z"]=grade["site_base_z"]
    site["active_terrain_surface_area_m2"]=grade["region_m2"]

    ship_room=next(room for room in data["rooms"] if room["mode"]=="ship")
    ship=polar_boat(stage,ship_room)
    ship_room["assemblies"]=sorted(set(ship_room["assemblies"])|stage.assemblies[ship_room["id"]])
    affected={"Exterior / North","Exterior / East","Exterior / West","Site"}
    all_records=data["records"]
    removed=[r for r in all_records if r["layer"] in affected or
             (r["room"]==ship_room["id"] and "实物比例陈列几何" in r["name"])]
    remove_ids={r["id"] for r in removed}
    locked_records=[r for r in all_records if r["id"] not in remove_ids]
    additions=list(stage.rows.values())
    records=locked_records+additions
    if len({r["id"] for r in records})!=len(records) or any(not(r["vertices"] and r["faces"]) for r in additions):
        raise ValueError("修订数据存在重复稳定 ID 或空网格")
    data["records"]=records
    data["summaries"].update(mesh_batches=len(records),mesh_vertices=sum(len(r["vertices"]) for r in records),
                             mesh_faces=sum(len(r["faces"]) for r in records),north_shown_apertures=north_openings+below)
    report={"revision_id":"GH-FACADE-2026-12-01","grade":grade,"north_stairs":stairs_report,
            "north_center_apertures":north_openings,"north_lower_apertures":below,"flank_apertures":sides,"ship":ship,
            "records_preserved_as_bytes":len(locked_records),"replaced_mesh_batches":len(removed),"new_mesh_batches":len(additions),
            "all_previous_room_functions_retained":True}
    data["elevation_revision"]=report
    output.mkdir(parents=True,exist_ok=True)
    raw=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
    (output/"白模生成数据.json.gz").write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
    save(output/"接地剖面与统计.json",report)
    save(output/"冻结输入哈希.json",sources)
    save(output/"保留构件哈希.json",dict(mesh_key(r) for r in locked_records))
    if sources!=source_locks():
        raise ValueError("上轮输入的哈希值发生变化")
    print(json.dumps({"mesh_batches":len(records),"preserved":len(locked_records),"side_groups":sides,
                      "display_cut_m3":grade["negative_cut_m3"],"display_fill_m3":grade["positive_fill_m3"],
                      "max_cut_m":grade["max_cut_m"],"max_fill_m":grade["max_fill_m"],"ship_length_m":ship["display_length_m"],
                      "sha256":hashlib.sha256(raw).hexdigest()},ensure_ascii=False))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=HERE)
    assemble(parser.parse_args().output)
