"""Generate the 357 Garden-in-Garden East Hall from the reviewed R01 design."""
import argparse
import json
import site
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.append(site.getusersitepackages())

from architecture_357 import build_shell
from geometry_357 import AIR, INF, OPERATIONS, PLAN, STALLS, Project
from interiors_357 import populate
from site_357 import build_site


def start_camera(project):
    data=bpy.data.cameras.new("357 site study camera")
    obj=bpy.data.objects.new("357 site study camera",data)
    project.make_group("357 · presentation",outside=True).objects.link(obj)
    target=Vector(project.xyz(24.,16.,15.9))
    obj.location=Vector(project.xyz(-35.,-43.,39.6))
    obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()
    data.type="ORTHO"
    data.ortho_scale=66.
    data.clip_end=450.
    project.scene.camera=obj


def source_rooms(project,counts):
    items=[]
    for lv,rooms in project.plan["partition_rooms"].items():
        for r in rooms:
            room_id=r["id"]
            row={"id":room_id,"level":lv,"name":r["name"],"use":r["use"],"state":"inferred",
                 "fixture_ids":project.fixtures[room_id],"source_ids":[INF,PLAN]}
            if room_id in counts:
                row["seat_count_in_model"]=counts[room_id]
            if r["use"]=="food_service":
                row["program_evidence_state"]="documented"
                row["source_ids"].extend([OPERATIONS,STALLS])
            items.append(row)
    return items


def save(project, counts):
    result={key:project.campus[key] for key in ("part_id","entity_id","geometry_revision")}
    result.update(scene=project.scene.name, collection="Campus_Model", model_revision=project.plan["model_revision"],
                  designation=project.plan["designation"], epoch="2025 after service renovation",
                  model_scope="Independent evidence-constrained representation; V01 footprint preserved as a reference.",
                  levels=[
                      {"id":"L1","floor_z_m":project.z["L1"],"state":"inferred","use":"local flavor cafeteria",
                       "use_state":"documented","source_ids":[OPERATIONS,STALLS,PLAN]},
                      {"id":"L2","floor_z_m":project.z["L2"],"state":"inferred","use":"Northwest-style canteen",
                       "use_state":"documented","source_ids":[OPERATIONS,STALLS,PLAN]},
                      {"id":"L3","floor_z_m":project.z["L3"],"state":"inferred","use":"limited back-of-house and equipment",
                       "use_state":"inferred","source_ids":[PLAN,AIR,INF]}],
                  rooms=source_rooms(project,counts), control_points=project.anchors,
                  paths=project.routes, site_contacts=project.contacts, site=project.site_record,
                  frozen_sha256=project.plan["frozen_sha256"],
                  coordinate_datum=project.campus["coordinates"])
    (project.root/"model.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(project.root/"model.blend"),compress=True)
    print(json.dumps({"mesh_components":len(project.ids),"fixture_groups":sum(map(len,project.fixtures.values())),
                      "declared_room_count":len(result["rooms"]),"modeled_dining_positions":counts,
                      "site":project.site_record,"anchors":len(project.anchors)},ensure_ascii=False))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",default=HERE,type=Path)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    project=Project(args.directory.resolve())
    project.scene.unit_settings.system="METRIC"
    project.scene.unit_settings.scale_length=1.
    project.scene.world=bpy.data.worlds.new("357 studio")
    project.scene.world.color=(.73,.73,.73)
    project.scene["part_id"]=project.campus["part_id"]
    project.scene["location_reference"]="V01 / EPSG:32649 / EGM2008 project display / 1 BU = 1 m"
    collection=bpy.data.collections.new("Campus_Model")
    project.scene.collection.children.link(collection)
    collection["part_id"]=project.campus["part_id"]
    collection["entity_id"]=project.campus["entity_id"]
    collection["geometry_revision"]=project.campus["geometry_revision"]
    collection["model_revision"]=project.plan["model_revision"]
    build_shell(project)
    build_site(project)
    counts=populate(project)
    start_camera(project)
    bpy.context.view_layer.update()
    save(project,counts)


if __name__=="__main__":
    main()


