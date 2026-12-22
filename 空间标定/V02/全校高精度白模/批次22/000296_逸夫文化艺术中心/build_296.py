"""Build the editable 494 white model with the project's frozen local grid and room evidence."""

import gzip
import json
from pathlib import Path
import sys

import bpy


ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from external_296 import chinese_inscription, east_annex, main_facades, roof_and_pavilion
from geometry_296 import Builder, Parts, read, rect
from interior_296 import add_rooms
from site_296 import DisplaySite, courtyard, site_entry
from structure_296 import SITE_FOOTPRINT, STAIRS, draw_stairs, floor_frames, lobby_parts


def save_json(path, payload):
    path.write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


def context_draw(builder):
    # Context inherits the surveyed project frame and stays outside the linked collection.
    chip=Parts()
    for entry in builder.campus["nearby_buildings"]:
        data=entry["shape"]
        planes=[data["coordinates"]] if data["type"]=="Polygon" else data["coordinates"]
        for tracks in planes:
            outline=[builder.local((*x,15.))[:2] for x in tracks[0][:-1]]
            height=28.85 if entry["part_id"].endswith("137") else 20.55
            chip.prism(outline,13.73,height,"concrete")
    if chip.faces:
        mesh=bpy.data.meshes.new("FrozenNeighboursPreview")
        mesh.from_pydata(chip.vertices,[],chip.faces)
        mesh.update()
        mesh.materials.append(builder.palette["concrete"])
        obj=bpy.data.objects.new("FrozenNeighboursPreview",mesh)
        builder.diag.objects.link(obj)
        obj.matrix_world=builder.matrix
        obj.hide_render=True
        obj.hide_set(True)


def plan_paths(builder,levels,entry,stair_paths,doors):
    paths=[]

    def add_route(ident, level, stations, thickness=.22):
        world=[list(builder.world(p)) for p in stations]
        paths.append({"id":ident,"level":level,"points":world,"clearance_m":thickness})

    def at_z(points,z):
        return [(p[0],p[1],z) for p in points]

    def apron(unit,going_up,z):
        st=STAIRS[unit]
        return st.at(-.82,st.first if going_up else st.second,z)

    nst="E-N"
    common=(49.75,24.94)
    links=[(50.22,27.82),(50.20,31.67)]

    def rise_chain(target):
        path=list(entry)
        chain=["L2","L3","L4","L5"]
        if target=="L2":
            return path
        path.extend(at_z(links,levels["L2"]))
        for low,high in zip(chain,chain[1:]):
            path.extend(stair_paths[(nst,low,high)])
            if high==target:
                path.extend(at_z(list(reversed(links))+[common],levels[high]))
                return path
        raise ValueError(target)

    desired={"L1":"L1-101","L2":"L2-204","L3":"L3-308","L4":"L4-403","L5":"L5-503"}
    for name in ("L1","L2","L3","L4","L5"):
        z=levels[name]
        if name=="L1":
            walk=list(entry)
            walk.extend(at_z(links,levels["L2"]))
            walk.extend(reversed(stair_paths[(nst,"L1","L2")]))
            walk.extend(at_z(list(reversed(links))+[common],z))
        else:
            walk=rise_chain(name)
        desired_room=doors[desired[name]]
        if name in ("L1","L4","L5"):
            walk.extend(at_z([(49.75,12.14),(desired_room["center"][0],12.14)],z))
        if name=="L2":
            walk.append((desired_room["center"][0],24.94,z))
        if name=="L3":
            walk.append((49.75,desired_room["center"][1],z))
        walk.extend([desired_room["outside"],desired_room["center"],desired_room["inside"]])
        add_route(f"EntryTo{name}",name,walk)

    high=rise_chain("L5")
    high.extend(at_z([(12.23,24.94),(12.23,19.74)],levels["L5"]))
    high.extend(stair_paths[("W-C","L5","L6")])
    high.extend(at_z([(10.0,17.80),(10.66,17.80)],levels["L6"]))
    add_route("EntryToRaisedWestPavilion","L6",high)
    for (key,low,top),stations in stair_paths.items():
        add_route(f"Verify_{key}_{low}_{top}",top,stations,.235)
    for ident,door in sorted(doors.items()):
        add_route(f"Door_{ident}",ident.split("-")[0],[door["outside"],door["center"],door["inside"]],.20)
    return paths


def build():
    campus=read(ROOT/"campus_input.json")
    concept=read(ROOT/"同坐标概念.json")
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as file:
        terrain=json.load(file)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="494 Yifu Arts and Culture Centre"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene["V01_EPSG"]="EPSG:32649"
    scene["V01_Height"]="EGM2008 campus display frame"
    scene["V01_Origin_E_N"]=list(campus["coordinates"]["origin_v01"][key] for key in ("easting_m","northing_m"))
    model=bpy.data.collections.new("Campus_Model")
    diag=bpy.data.collections.new("Inspection_Only")
    scene.collection.children.link(model)
    scene.collection.children.link(diag)

    owner=Builder(scene,model,diag,campus,concept)
    heights={item["id"]:item["z"] for item in concept["levels"]}
    heights["L6"]=32.20
    site=DisplaySite(owner,terrain,SITE_FOOTPRINT,heights["L1"])
    site.create()
    path_entry=site_entry(owner,site,heights["L2"])
    courtyard(owner,site,heights["L1"])
    floor_frames(owner,heights)
    stair_paths=draw_stairs(owner,heights)
    main_facades(owner,heights)
    east_annex(owner,heights,site)
    roof_and_pavilion(owner,heights)
    chinese_inscription(owner)
    lobby_parts(owner,heights)
    rooms=concept["rooms"]
    rooms["L6"]=[{"id":"L6-WEST-PAVILION","name":"西中梯顶开敞小阁候选","source_ids":["S-AIR24","S-ORTHO23","S-DONOR14","S-BASE"]}]
    room_rows,doors=add_rooms(owner,heights,rooms)
    if absent:=[r["id"] for r in room_rows if r["level"] != "L6" and r["id"] not in doors]:
        raise ValueError(f"No independent actual door for {absent}")
    context_draw(owner)
    bpy.context.view_layer.update()

    control=[]
    for component,vertex in [("494.Roof.NorthLongHip",4),("494.Roof.WestRaisedStairPavilion",5),
                             ("494.L1.SouthBayWall",0),("494.Entry.01.RealSteps",6),("494.L2.FloorRingAndEastWing",7)]:
        obj=owner.objects[component]
        control.append({"component_id":component,"vertex_index":vertex,"expected_xyz":list(owner.world(obj.data.vertices[vertex].co))})
    measurements=[("wall_W_low",(-.56,5.25)),("wall_W_north",(-.57,34.5)),("wall_N",(29.0,40.74)),("wall_S",(31.,-.57)),
                  ("wall_E",(54.76,38.94)),("arc_east",(77.8,23.45)),("entry_foot",tuple(concept["site"]["stair_foot_uv_m"]))]
    contacts=[dict(id=ident,xyz=list(owner.world((*xy,site.z(xy))))) for ident,xy in measurements]
    contacts.append(dict(id="entry_bridge",xyz=list(owner.world((58.15,31.67,heights["L2"])))))
    owner.geometry_qa["doors"]={ident:{k:(owner.world(v) if k in {"outside","inside","center"} else v) for k,v in door.items()} for ident,door in doors.items()}
    owner.geometry_qa["site_grading"]=site.summary
    owner.geometry_qa["upper_pavilion"]={"level":"L6","state":"inferred","supporting_sources":["S-AIR24","S-DONOR14","S-BASE"],
        "observation":"Raised open West stair pavilion visible above both long hips. Proposed access and usable floor height remain inferred."}
    manifest={
        "part_id":campus["part_id"],"entity_id":campus["entity_id"],"geometry_revision":campus["geometry_revision"],
        "display_geometry_revision":"000296-white-R03", "name":"494 栋逸夫文化艺术中心", "scene":scene.name,"collection":model.name,
        "levels":[{"id":k,"floor_z_m":z,"state":"inferred","supporting_sources":["S-AIR24","S-DONOR14"] if k=="L6" else next(r["sources"] for r in concept["levels"] if r["id"]==k)} for k,z in heights.items()],
        "rooms":room_rows,"control_points":control,"site_contacts":contacts,"paths":plan_paths(owner,heights,path_entry,stair_paths,doors),
        "assumptions":{"main_use":"2026 current teaching and bounded historical auxiliary uses","L6":"raised west roof pavilion, no sixth-floor teaching inferred"},
    }
    save_json(ROOT/"model.json",manifest)
    save_json(ROOT/"构造定位与路径.json",owner.geometry_qa)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    print(f"Model written. Editable meshes {len(owner.objects)}. Rooms {len(room_rows)}. Paths {len(manifest['paths'])}.")


if __name__=="__main__":
    build()
