"""从已保存 162 模型逐点核对路线、洞口、布置和地形。"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT))

from geo162 import SPEC, LEVELS, ROOF, world
from lodging162 import NORTH,SOUTH

def tree(objects):
    vertices,faces=[],[]
    for obj in objects:
        base=len(vertices)
        vertices.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        faces.extend([base+j for j in face.vertices] for face in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces) if faces else None

def hit(bvh,point,direction,distance):
    return bvh.ray_cast(Vector(point),Vector(direction),distance)[0]

def model_audit(folder):
    meta=json.loads((folder/"model.json").read_text(encoding="utf8"))
    source_hash=hashlib.file_digest((folder/"model.blend").open("rb"),"sha256").hexdigest()
    col=bpy.data.collections.get("Campus_Model")
    if bpy.data.filepath!=str(folder/"model.blend") or col is None:
        bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
        col=bpy.data.collections.get("Campus_Model")
    bpy.context.view_layer.update()
    all_mesh=[obj for obj in col.all_objects if obj.type=="MESH"]
    idx={o["component_id"]:o for o in all_mesh}
    floors=tree([o for o in all_mesh if o.get("walk_role") in {"both","support"}])
    obstacles=tree([o for o in all_mesh if o.get("walk_role") in {"both","obstacle"}])
    errors=[]
    issue_counts=Counter()
    locations=Counter()
    max_support=0.0
    samples=rays=0
    for path in meta["paths"]:
        points=[Vector(p) for p in path["points"]]
        for j,p in enumerate(points):
            support=hit(floors,p+Vector((0,0,.08)),(0,0,-1),.25)
            error=abs(p.z-support.z) if support is not None else None
            samples+=1
            if error is None or error>.030:
                issue_counts["support"]+=1
                locations[(path.get("kind"),path.get("level"),"support")]+=1
                errors.append({"path":path["id"],"station":j+1,"error":"support","difference_m":error,"world_xyz":list(p)})
            elif error is not None:
                max_support=max(max_support,error)
        for j,(a,b) in enumerate(zip(points,points[1:])):
            diff=b-a
            if diff.length<1e-5:
                continue
            side=Vector((-diff.y,diff.x,0))
            if side.length:
                side.normalize()
            buffer=path["clearance_m"]
            collisions=[]
            for sw in (0.,buffer,-buffer):
                for height in (.64,1.48):
                    start=a+side*sw+Vector((0,0,height))
                    location=hit(obstacles,start,diff.normalized(),diff.length)
                    rays+=1
                    if location is not None:
                        collisions.append({"world_hit":list(location),"shoulder_m":sw,"height_m":height})
            if collisions:
                issue_counts["obstacle"]+=1
                locations[(path.get("kind"),path.get("level"),"obstacle")]+=1
                errors.append({"path":path["id"],"segment":j+1,"error":"obstacle","collision_rays":collisions})
    contacts=[]
    for row in meta["site_contacts"]:
        p=Vector(row["xyz"])
        r=hit(floors,p+Vector((0,0,.08)),(0,0,-1),.25)
        e=abs(p.z-r.z) if r is not None else None
        contacts.append({"id":row["id"],"surface_difference_m":e})
        if e is None or e>.030:
            issue_counts["contact"]+=1
    supported_elements=[]
    structure_specs=[]
    for u in (-9.55,-6.7,-3.48,3.48,6.7,9.55):
        for v in (14.29,14.55):
            structure_specs.append(("L1-N-PORCH-COLUMNS-ROOF","SITE-NORTH-PORCH-LANDING",
                                    (u,v,LEVELS["L1"]),"北入口柱脚与外趾"))
    for u in SPEC["l1_arcade_columns_u_m"]:
        structure_specs.append(("L1-SOUTH-ARCADE","L1-FLOOR-PLATE",
                                (u,-11.80,LEVELS["L1"]),"南骑楼柱脚"))
    for i,(a,A,count,v) in enumerate(((-36.77,-9.8,6,-4.15),(8.7,27.3,5,-4.94))):
        for j in range(count):
            u=a+(A-a)*(j+.5)/count
            structure_specs.append(("RF-HORIZONTAL-HOTWATER-TANKS","RF-WINGS-MAIN-PLATE",
                                    (u,v,ROOF),"设备钢托与混凝土墩"))
    for u in (-9.55,-3.48,0,3.48,9.55):
        structure_specs.append(("SITE-NORTH-PORCH-LANDING","SITE-NORTH-PORCH-FOUNDATION",
                                (u,14.28,LEVELS["L1"]-.21),"入口铺地与连续台基"))
    assigned_trees={key:tree([idx[key]]) for key in {x for row in structure_specs for x in row[:2]}}
    for item,support,uvz,description in structure_specs:
        point=Vector(world(uvz))
        face=hit(assigned_trees[item],point-Vector((0,0,.09)),(0,0,1),.20)
        foot=hit(assigned_trees[support],point+Vector((0,0,.09)),(0,0,-1),.20)
        gap=abs(face.z-foot.z) if face is not None and foot is not None else None
        if gap is None or gap>.030:
            issue_counts["structural_support"]+=1
        supported_elements.append({"component_id":item,"support_id":support,"purpose":description,
                                   "expected_xyz":list(point),"support_gap_m":gap})
    buried_walls=[]
    context=bpy.data.collections.get("Campus_Context")
    final_terrain=[idx["SITE-GRADE"]]+[o for o in context.all_objects if o.type=="MESH"]
    grade_tree=tree(final_terrain)
    for side,u in zip(("WEST","EAST"),SPEC["north_ramp_u_m"]):
        walls=tree([idx[f"B1-DRIVE-{side}-WALLS"]])
        for sign in (-1,1):
            x=u+sign*2.58
            for v in (-18.2,-15.3,-12.7):
                above=world((x,v,20.0))
                top=hit(walls,above,(0,0,-1),25.0)
                original=hit(grade_tree,above,(0,0,-1),25.0)
                cover=original.z-top.z if top is not None and original is not None else None
                if cover is None or cover<.040:
                    issue_counts["underground_wall_cover"]+=1
                buried_walls.append({"component_id":f"B1-DRIVE-{side}-WALLS","station_uv":[x,v],
                                     "saved_ground_cover_m":cover})
    checks=[]
    for row in meta["control_points"]:
        obj=idx[row["component_id"]]
        actual=obj.matrix_world@obj.data.vertices[row["vertex_index"]].co
        difference=(actual-Vector(row["expected_xyz"])).length
        checks.append({"component_id":row["component_id"],"actual_xyz":list(actual),"difference_m":difference})
        if difference>.010:
            issue_counts["control"]+=1
    room_roles=Counter()
    occupiable=0
    furniture=0
    room_failures=[]
    for room in meta["rooms"]:
        info=room["id"]
        ids=room["fixture_ids"]
        own=[idx[k] for k in ids if k in idx and idx[k].get("room_id")==info]
        room_roles[room["use"]]+=1
        furniture+=len(own)
        if room["use"]=="dormitory":
            occupiable+=1
            if len([obj for obj in own if "-LOFT-" in obj.name])!=4:
                room_failures.append(info)
        if len(ids)!=len(own) or (not ids and room["use"] not in {"circulation","stairwell"}):
            room_failures.append(info)
    issue_counts["fixture"]=len(room_failures)
    face_probe=[]
    for side,bays in (("N",NORTH),("S",SOUTH)):
        for bay in bays:
            if bay.kind!="room":
                continue
            zid=LEVELS["L3"]+1.75
            suffix=f"L3-{side}-{bay.span}-FACADE"
            ob=idx[suffix]
            wall=tree([ob])
            v=13.02 if side=="N" else -13.02
            force=(0,-1,0) if side=="N" else (0,1,0)
            origin=world((0,0,0))
            direction=Vector(world(force))-Vector(origin)
            open_point=world(((bay.start+bay.end)/2,v,zid))
            jamb_point=world((bay.start+.13,v,zid))
            open_true=hit(wall,open_point,direction,1.17) is None
            jamb_present=hit(wall,jamb_point,direction,1.17) is not None
            face_probe.append({"id":suffix,"aperture_empty":open_true,"deep_jamb_readable":jamb_present})
            if not open_true or not jamb_present:
                issue_counts["facade_aperture"]+=1
    return {"passed":not any(issue_counts.values()),"saved_model_sha256":source_hash,
            "components":len(idx),"fixture_meshes":furniture,"modelled_rooms_by_use":dict(room_roles),
            "four_berth_dormitory_rooms":occupiable,"all_path_stations":samples,"checked_shoulder_rays":rays,
            "max_valid_support_difference_m":max_support,"errors":dict(issue_counts),
            "error_groups":[{"route_type":a,"level":b,"kind":c,"count":n} for (a,b,c),n in locations.items()],
            "route_failures":errors,"invalid_fixture_rooms":room_failures,
            "contacts":contacts,"structural_support":supported_elements,"buried_ramp_walls":buried_walls,"control_points":checks,"facade_hole_samples":face_probe,
            "shape_scope":"checked_against_the_final_saved_model; project engineering consistency"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=ROOT)
    p.add_argument("--output",type=Path,default=ROOT/"专项保存网格回读.json")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    report=model_audit(args.folder.resolve())
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:report[k] for k in ("passed","components","errors","all_path_stations","checked_shoulder_rays")}),flush=True)
    print(json.dumps(report["route_failures"][:14],ensure_ascii=False),flush=True)
    if not report["passed"]:
        raise ValueError("Saved model readback failed")

if __name__=="__main__":
    main()
