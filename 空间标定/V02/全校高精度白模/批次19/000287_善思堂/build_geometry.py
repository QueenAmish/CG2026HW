"""善思堂制作入口第一步。读取冻结线与地形，生成可重复构造的网格及校验清单。"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil

import architecture
from auditorium import auditorium
from interiors import interiors
from mesh_geometry import Model
from site_geometry import Field, neighbor_limit, site


HERE=Path(__file__).resolve().parent


def read(file):
    return json.loads(file.read_text(encoding="utf8"))


def digest(file):
    with file.open("rb") as s:
        return hashlib.file_digest(s,"sha256").hexdigest()


def world(d,p):
    u,v,z=p
    a=d["basis"]
    o,ue,ve=a["origin_xy"],a["u_axis"],a["v_axis"]
    return [o[0]+u*ue[0]+v*ve[0],o[1]+u*ue[1]+v*ve[1],z]


def routes(m,west,east):
    z={r["id"]:r["z"] for r in m.data["levels"]}
    x=m.data["arrival"]["south_entry_uv"][0]
    main=m.approach+[[x,3.85,z["L2"]],[x,8.82,z["L2"]],[x,11.42,z["L2"]],
                     [8.42,11.42,z["L2"]],[1.93,11.42,z["L2"]]]
    m.route("campus_arc_to_l2","L2",main,.20)
    low=list(reversed(west[("L1","L2")]))
    m.route("campus_to_l1", "L1",main + low[1:]+[[2.65,11.42,z["L1"]],[8.8,11.42,z["L1"]]],.18)
    p=main[:]
    for a,b in (("L2","L3"),("L3","L4"),("L4","L5"),("L5","L6")):
        f=west[(a,b)]
        p=p+f+[[3.10,11.42,z[b]]]
        m.route("campus_to_"+b.lower(),b,p,.18)
    for a,b in (("L1","L2"),("L2","L3"),("L3","L4"),("L4","L5"),("L5","L6")):
        f=east[(a,b)]
        m.route(f"east_secondary.{a}.{b}",b,f,.14)
    m.route("main_foyer_to_M203","L2",[[x,3.85,z["L2"]],[x,9.28,z["L2"]],
            [x,11.58,z["L2"]],[31.78,11.58,z["L2"]],[35.83,11.24,z["L2"]],
            [36.90,10.71,z["L2"]],[36.72,10.05,z["L2"]],
            [36.54,9.44,z["L2"]],[36.54,8.76,z["L2"]],[39.78,8.76,z["L2"]],[40.36,8.75,z["L2"]]],.18)
    ll=z["L1"]
    m.route("level1_lake_platform","L1",[[40.94,9.40,ll],[40.94,8.79,ll],[40.94,7.72,ll],
            [41.03,3.15,ll],[47.62,3.15,ll],[48.29,3.15,ll],[50.73,3.15,ll],[52.44,3.15,ll],
            [54.22,3.15,ll]],.17)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    opts=parser.parse_args()
    v=opts.project/"空间标定/V02/全校高精度白模"
    untouched=v/"批次19/000287_善思堂"
    neighbor=v/"批次02/000002_善衡堂"
    design=read(HERE/"预审尺度与程序.json")
    evidence=read(HERE/"evidence.json")
    for key,expected in evidence["frozen_inputs_sha256"].items():
        file=untouched/key
        if digest(file)!=expected:
            raise ValueError(f"冻结输入签名变化 {file}")
        dst=HERE/key
        if not dst.exists():
            shutil.copy2(file,dst)
        if digest(dst)!=expected:
            raise ValueError(f"本地校验副本签名变化 {dst}")
    if digest(neighbor/"model.blend")!=design["frozen_reference"]["neighbor_saved_model_sha256"]:
        raise ValueError("387 保存模型变化，需要复核接缝")
    campus=read(untouched/"campus_input.json")
    with gzip.open(untouched/"terrain_input.json.gz","rt",encoding="utf8") as f:
        terrain=json.load(f)
    m=Model(design)
    architecture.floors(m)
    architecture.facades(m)
    architecture.portal(m)
    west,east=architecture.stairs(m)
    architecture.roof(m)
    arc=architecture.annex(m)
    interiors(m)
    auditorium(m)
    field=Field(design,terrain)
    edge=neighbor_limit(design,read(neighbor/"model.json"),read(neighbor/"场地接地.json"))
    site_stats=site(m,field,arc,edge)
    routes(m,west,east)
    found={record["id"] for record in evidence["records"]}.union(campus["frozen_source_ids"])
    for r in m.rows:
        if set(r["sources"]).difference(found):
            raise ValueError(r)
    file=HERE/"model_meshes.json.gz"
    with gzip.open(file,"wt",encoding="utf8",compresslevel=4) as f:
        json.dump({"basis":design["basis"],"rows":m.rows,"prototypes":m.prototypes,
                   "labels":m.labels,"materials":m.palette},f,ensure_ascii=False,separators=(",",":"))
    controls=[("S.L1.body",0),("N.L4.outer_n",6),("roof.wave.curved_metal_top",111),
              ("lake.arc.round_column.04",2),("entry.arc_stair.tread.11",12)]
    site_ref={"site":site_stats,"site_contacts":len(m.site_contacts)}
    out={k:design[k] for k in ("part_id","entity_id","geometry_revision","display_option")}
    out.update({"scene":"386 善思堂","collection":"Campus_Model",
       "coordinates":campus["coordinates"],"basis":design["basis"],
       "levels":[{"id":r["id"],"floor_z_m":r["z"],"use":r["use"],"state":r["state"]} for r in design["levels"]],
       "rooms":list(m.rooms.values()),
       "control_points":[{
          "component_id":key,"vertex_index":i,"expected_xyz":world(design,m.index[key]["vertices"][i])
          } for key,i in controls],
       "site_contacts":[r|{"xyz":world(design,r["xyz"])} for r in m.site_contacts],
       "site_design":site_ref,
       "paths":[p|{"points":[world(design,s) for s in p["points"]]} for p in m.paths],
       "expected_room_assembly":{"M203":{"source":"E-2026-ROOM-UNIV","seats":410,
         "individual_row_counts":design["auditorium"]["row_counts"],"seat_prefix":"M203.fixed_seat.",
         "roof_and_opening_evidence":"E-M203-PHOTO"},
          "M201":{"source":"E-2026-ROOM-UNIV","seats":56,"seat_prefix":"M201.chair."}},
       "construction_index":{"south":["S.L4.body","S.L4.ribbon.ledge_face","S.L4.ribbon.front_pier.03",
            "S.L4.ribbon.beam_soffit","entry.brick_portal","entry.arc_stair.tread.01"],
         "north":["N.L5.outer_n","roof.north_step.slab","N.L4.step"],
         "west":["tower.L3.south_glazing","roof.wave.curved_metal_top","W.L1.gray_pier.1"],
         "east":["lake.arc.facade.brick_sweep","lake.arc.diagonal_brace.1","stairs.east.saw_fascia.2.0"],
         "court":["court.L2.parapet","court.L2.parapet_cap","court.inner_paths","court.planting_kerb.1.1"]}})
    (HERE/"model.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(f"{len(m.rows)} elements, {len(m.rooms)} rooms, {len(m.paths)} routes, {file.stat().st_size:,} bytes")


if __name__=="__main__":
    main()

