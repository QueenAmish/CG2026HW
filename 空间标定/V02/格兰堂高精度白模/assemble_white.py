"""Build the detailed white model's local geometry and provenance records."""

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import box, mapping, shape
from shapely.ops import transform, unary_union

from build_exterior import clock_tower, exterior_stairs, other_faces, roof, south
from build_interiors import interiors
from model_mesh import Meshes, TRIAL, prism

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(TRIAL))
from build_grant_hall import PLAN, TERRAIN, BuildingFrame, digest, freeze_inputs, local_field, read, save
from terrain_surface import mesh_on_ground, projected_mesh_area


def locks():
    known = read(TRIAL / "输入输出哈希清单.json")
    checked = freeze_inputs()
    if checked != known["inputs"]:
        raise ValueError("格兰堂初版的冻结输入发生变化")
    for path in (TRIAL/"几何证据与试显量.json", TRIAL/"model_geometry.py", TRIAL/"build_grant_hall.py",
                 TRIAL/"资料台账.json",TRIAL/"现状影像索引.json",TRIAL/"调档与采集请求草稿.md",
                 TRIAL/"首段现场核尺表.csv",TRIAL/"输入输出哈希清单.json"):
        h=digest(path)
        relative=path.relative_to(ROOT).as_posix()
        if path.name != "输入输出哈希清单.json" and h != known["outputs"][relative]:
            raise ValueError(f"格兰堂初版有未经确认的变化 {path.name}")
        checked[relative]=h
    return checked


def terrain(builder,site,frame,field,steps):
    a,d=site["width"]/2,site["depth"]
    building=box(-a,0,a,d)
    viewport=box(-29.5,-19.0,29.5,d+10.5)
    accessible=viewport.difference(unary_union([building,steps]))
    elementary=next(r for r in read(PLAN)["roads"] if r["osm_id"]=="way/301016481")
    roadline=transform(lambda x,y:frame.reverse(x,y),shape(elementary["geometry_local"]))
    road=accessible.intersection(roadline.buffer(1.60))
    apron=accessible.intersection(box(-16.8,site["foot_y"]-6.75,16.8,-.05)).difference(road)
    rest=accessible.difference(unary_union([road,apron]))
    add=builder.sub("Site", "冻结校园地形裁片与场地接合", "derived_display_surface")
    return_area=0.
    all_vertices=[]
    for material,geom in (("site",rest),("road",road),("paving",apron)):
        surface=mesh_on_ground(field,[geom])
        return_area+=projected_mesh_area(surface)
        add(material,surface)
        all_vertices.extend(surface["vertices"])
    outline=builder.sub("Site", "建筑基座接地与地形裁片封边", "derived_display_surface")
    low=min(float(v[2]) for v in all_vertices)-.48
    site["site_base_z"]=low
    outline("concrete",prism(building,low,site["floors"][0]-.239))
    x0,y0,x1,y1=viewport.bounds
    for idx,value in ((0,x0),(1,y0),(0,x1),(1,y1)):
        differing=1-idx
        line=sorted({round(float(v[differing]),8):list(v) for v in all_vertices if abs(v[idx]-value)<1e-5}.values(),key=lambda v:v[differing])
        ordered=line if (idx==0 and value==x0) or (idx==1 and value==y1) else list(reversed(line))
        n=len(ordered)
        outline("site",{"vertices":[*ordered,*[(x,y,low) for x,y,z in ordered]],
                         "faces":[(i,i+1,i+1+n,i+n) for i in range(n-1)]})
    if abs(return_area-accessible.area)>.014:
        raise ValueError(f"冻结地形裁片存在异常开缝 {return_area-accessible.area}")
    return float(return_area)


def approach_routes(site,field,nosings,rooms,links):
    _,f2,f3,f4=site["floors"]
    foot=site["foot_y"]
    beginning=[(0,y,field.z_mapping((0.,y))[0]) for y in (foot-7.45,foot-5.4,foot-3.2,foot-1.03,foot-.23)]
    stairs=[]
    for i, (_,y,z) in enumerate(nosings):
        y_next=nosings[i+1][1] if i<len(nosings)-1 else .285
        stairs.append((0,(y+y_next)/2,z))
    foyer=[(0,y,f2) for y in (.52,1.08,1.87,2.38,3.30,4.46)]+[(-2.20,5.58,f2),(-2.29,7.37,f2),(-2.29,8.50,f2)]
    room=next(r for r in rooms if r["mode"]=="intro" and r["level"]==2)
    cx=(room["doors"][0][0]+room["doors"][0][1])/2
    enter=beginning+stairs+foyer+[(cx,8.50,f2),(cx,7.40,f2),(cx,6.14,f2),(cx-.32,5.25,f2)]
    west=[r for r in links if r["from"].endswith("N01")]
    upper=[]
    for link in west[1:]:
        p=link["points"]
        stair_room=next(r for r in rooms if r["id"]==link["from"])
        threshold=sum(stair_room["doors"][0][:2])*.5
        upper.extend([(threshold,8.5,p[0][2]),(threshold,10.10,p[0][2]),(p[0][0],10.10,p[0][2]),*map(tuple,p),
                      (threshold,p[-1][1],p[-1][2]),(threshold,8.5,p[-1][2])])
        if link["to"].startswith("GH-L3"):
            upper.extend([(-8.5,8.50,f3),(-8.5,9.66,f3),(-8.5,10.52,f3),(-8.5,9.66,f3),(-8.5,8.5,f3)])
        else:
            upper.extend([(-2,8.50,f4),(0,8.5,f4),(0,7.34,f4),(0,6.42,f4)])
    full=enter+[(cx,6.14,f2),(cx,7.40,f2),(cx,8.50,f2),*upper]
    return {"entry_to_first_gallery":enter,"public_walk":full,
            "sample_upper_and_lower_stairs":[p for l in links for p in l["points"]]}


def assemble(output):
    frozen=locks()
    scene_evidence=read(TRIAL/"几何证据与试显量.json")
    config=read(HERE/"room_program.json")
    with gzip.open(TERRAIN,"rt",encoding="utf8") as stream:
        campus=json.load(stream)
    part=next(r for r in read(PLAN)["mass_outlines"] if r["part_id"]==scene_evidence["part_id"])
    outline=shape(part["shape"])
    vertices=sorted(list(outline.exterior.coords)[:-1],key=lambda p:p[1])[:2]
    a,b=np.asarray(sorted(vertices,key=lambda p:p[0]))
    frame=BuildingFrame(a,b)
    field=local_field(frame,campus)
    f2=scene_evidence["trial_second_floor_z_m"]
    foot=-3.84
    f0=field.z_mapping((0.,foot))[0]
    site={"width":scene_evidence["source_R001_axis_extents_m"][0],"depth":scene_evidence["source_R001_axis_extents_m"][1],
          "floors":[f2+dz for dz in config["floor_offsets_from_l2_m"]],"eaves":f2+config["main_eave_from_l2_m"],
          "foot_y":foot}
    builder=Meshes()
    south(builder,site)
    other_faces(builder,site)
    steps,nosings=exterior_stairs(builder,f2,foot,f0,scene_evidence["riser_count_reference"])
    site["active_terrain_surface_area_m2"]=terrain(builder,site,frame,field,steps)
    roof_report=roof(builder,site)
    clock_tower(builder,site)
    rooms,links,plans=interiors(builder,config,site,steps)
    routes=approach_routes(site,field,nosings,rooms,links)
    references={"footprint": mapping(outline),"part_id":scene_evidence["part_id"],
                "geometry_revision":"SYSU-SC-DRAFT-GEOM-000003-R001","source_trial":"格兰堂白模试制",
                "vertical_reference_display":"EGM2008 (EPSG:3855)","H0_display_m":0,
                "horizontal_crs":"EPSG:32649","origin_v01":campus["coordinates"]["origin_v01"],
                "building_frame":scene_evidence["coordinate_frame"],"as_built_dimensions_verified":False}
    if not (abs(frame.origin[0]-references["building_frame"]["origin_campus_XY_m"][0])<1e-8 and
            abs(frame.origin[1]-references["building_frame"]["origin_campus_XY_m"][1])<1e-8):
        raise ValueError("建筑原点重建与上一轮不符")
    summaries={**roof_report,"entry_steps":len(nosings),"room_count":len(rooms),"story_links":len(links),
               "mesh_batches":len(builder.rows),"mesh_vertices":sum(len(r["vertices"]) for r in builder.rows.values()),
               "mesh_faces":sum(len(r["faces"]) for r in builder.rows.values())}
    model={"records":list(builder.rows.values()),"rooms":rooms,"references":references,"site":site,
           "routes":routes,"summaries":summaries,"nosings":nosings,"links":links,
           "floor_outlines":{i:mapping(plan) for i,plan in plans.items()},"evidence_classes":config["evidence"]}
    if any(not r["vertices"] or not r["faces"] for r in model["records"]):
        raise ValueError([r["id"] for r in model["records"] if not r["vertices"] or not r["faces"]])
    output.mkdir(parents=True,exist_ok=True)
    payload=json.dumps(model,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
    (output/"白模生成数据.json.gz").write_bytes(gzip.compress(payload,compresslevel=5,mtime=0))
    save(output/"房间陈设与证据.json",{"rooms":rooms,"references":references,"evidence_classes":config["evidence"],
                                  "vertical_links":links,"display_floors_m":site["floors"],"summaries":summaries})
    save(output/"冻结输入哈希.json",frozen)
    if frozen!=locks():
        raise ValueError("冻结输入状态在读取过程中发生变化")
    print(json.dumps(summaries,ensure_ascii=False))
    print(f"geometry_payload_bytes={len(payload)} sha256={hashlib.sha256(payload).hexdigest()}")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=HERE)
    assemble(p.parse_args().output)
