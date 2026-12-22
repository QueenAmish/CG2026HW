"""Rebuild the candidate display geometry for SYSU building 496."""

import gzip
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon


ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from circulation_496 import STAIR_HOLE, circulation
from exterior_496 import roof, shell
from geometry_496 import Building, Parts, slab_geometry
from interior_496 import dining
from site_496 import build_site


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def save_report(name,result):
    (ROOT/name).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def hash_file(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()


def area(ring):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(ring,ring[1:]+ring[:1])))/2


def ceiling_beams(builder):
    for level,v0,v1,more in (("B1",18.2,34.54,(4.4,11.15)),("L1",18.,43.29,(-7.8,-.7,5.2)),
                             ("L2",18.1,43.24,(-7.8,-.7,5.2))):
        z_top={"B1":14.011,"L1":17.538,"L2":20.911}[level]
        beam=Parts()
        for u in more:
            beam.box(u-.125,v0,z_top-.217,u+.125,v1,z_top,"plaster")
        for v in (20.05,25.56,32.10,38.58):
            if v<v1-.15:
                west=-8 if level=="B1" else -10.99
                beam.box(west,v-.109,z_top-.215,17.5,v+.109,z_top,"plaster")
        builder.add(f"496.{level}.DownstandStructure",beam,level,"beam","inferred",["496-LAYOUT"],level=level,walk="obstacle")


def floors(builder):
    thickness={"B1":.245,"L1":.23,"L2":.242}
    for level,polygon in builder.design["projections"].items():
        if level not in builder.floors:
            continue
        z=builder.floors[level]
        mesh=slab_geometry(polygon,z,thickness[level],STAIR_HOLE if level!="B1" else None)
        builder.add(f"496.{level}.StructuralSlab",mesh,level,"floor","inferred",
                    ["496-PAPER15","496-ZWC19","496-GZ19","496-LAYOUT"],level=level,walk="support")
    builder.control("496.L1.StructuralSlab",(-11.3,43.5,builder.floors["L1"]))
    builder.control("496.L2.StructuralSlab",(24.3,7.4,builder.floors["L2"]))
    ceiling_beams(builder)


def frozen_comparison(builder):
    xy=[tuple(p) for p in builder.campus["frozen_plan"]["coordinates"][0][:-1]]
    z_top=builder.campus["display_roof_z_m"]
    low=min(builder.campus["display_ground_contact_range_m"])
    top=[Vector((x,y,z_top)) for x,y in xy]
    top_index={tuple(p):j for j,p in enumerate(top)}
    lid=[tuple(p if isinstance(p,int) else top_index[tuple(p)] for p in f) for f in tessellate_polygon([top])]
    n=len(xy)
    faces=lid+[tuple(i+n for i in reversed(f)) for f in lid]+[(j,j+n,(j+1)%n+n,(j+1)%n) for j in range(n)]
    mesh=bpy.data.meshes.new("496 Frozen outline and original display height")
    mesh.from_pydata([tuple(p) for p in top]+[(*p,low) for p in xy],[],faces)
    mesh.update()
    obj=bpy.data.objects.new("冻结平面与原先验檐高 · 仅比较",mesh)
    builder.diagnostics.objects.link(obj)
    obj.hide_render=True
    obj.hide_set(True)
    obj.display_type="WIRE"
    obj["reference_mode"]="V01 perimeter and prior roof height; base shown at minimum of frozen contact range"
    obj["geometry_revision"]=builder.campus["geometry_revision"]


def default_camera(builder):
    data=bpy.data.cameras.new("496 Revision Review Camera")
    obj=bpy.data.objects.new("496 Revision Review Camera",data)
    builder.diagnostics.objects.link(obj)
    obj.location=builder.world((-48,-45,36))
    target=Vector(builder.world((5.75,21,15.0)))
    obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()
    data.type="ORTHO"
    data.ortho_scale=67
    data.clip_end=500.
    builder.scene.camera=obj
    for area_ref in bpy.context.screen.areas if bpy.context.screen else ():
        if area_ref.type=="VIEW_3D":
            region=area_ref.spaces.active.region_3d
            region.view_rotation=obj.rotation_euler.to_quaternion()
            region.view_location=target
            region.view_distance=53.0
            region.view_perspective="ORTHO"


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    design,campus=read("design_496.json"),read("campus_input.json")
    terrain_file=ROOT/campus["context_terrain"]
    with gzip.open(terrain_file,"rt",encoding="utf-8") as stream:
        terrain=json.load(stream)
    builder=Building(design,campus)
    floors(builder)
    shell(builder)
    roof(builder)
    circulation(builder)
    dining(builder)
    site=build_site(builder,terrain)
    frozen_comparison(builder)
    default_camera(builder)
    record=builder.record()
    record["geometry_selection"]={
        "display_source_ids":["496-CAD24","496-SAT","496-DRONE24","496-WALK21"],
        "frozen_projected_area_m2":campus["frozen_plan_area_m2"],
        "candidate_main_wall_areas_m2":{level:round(area(design["projections"][level]),3) for level in ("B1","L1","L2")},
        "frozen_prior_roof_z_m":campus["display_roof_z_m"],"candidate_roof_z_m":design["roof_z_m"],
        "notes":"L1 主墙身面积不含西转角短玻璃体和南轻棚。顶部有平、坡屋面和机房。显示修订独立于冻结几何。",
    }
    record["frozen_input_sha256"]={p.name:hash_file(p) for p in (ROOT/"campus_input.json",terrain_file)}
    record["terrain_display"]=site
    builder.scene["display_revision"]=design["design_id"]
    builder.scene["campus_building_number"]=design["campus_number"]
    builder.scene["coordinate_note"]="EPSG:32649, V01 local origin; 1 BU=1 m; EGM2008 project display"
    save_report("model.json",record)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"))
    print(f"496 saved with {len(builder.objects)} components, {len(builder.rooms)} rooms, and {len(builder.routes)} routes")


if __name__=="__main__":
    main()
