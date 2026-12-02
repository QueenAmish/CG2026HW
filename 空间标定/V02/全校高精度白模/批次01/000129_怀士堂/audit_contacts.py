"""Read the north threshold and forecourt from the saved Blender meshes."""

import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
DOWN=Vector((0,0,-1))
MODEL=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
FRAME=MODEL["design_representation"]["campus_basis_transform"]
ORIGIN=Vector((*FRAME["origin"],0))
X=Vector((*FRAME["x_hat"],0))
Y=Vector((*FRAME["y_hat"],0))
Z=Vector((0,0,1))


def world(x,y,z):
    return ORIGIN+x*X+y*Y+z*Z


def object_points(obj):
    return [obj.matrix_world@v.co for v in obj.data.vertices]


def faces_of(obj):
    return [tuple(face.vertices) for face in obj.data.polygons]


def mesh_tree(obj):
    return BVHTree.FromPolygons(object_points(obj),faces_of(obj))


def edge_valence(obj):
    return Counter(tuple(sorted((a,b))) for p in faces_of(obj) for a,b in zip(p,p[1:]+p[:1]))


def vertical(tree,x,y,z,distance):
    return tree.ray_cast(world(x,y,z),DOWN,distance)


def require(assertion,message):
    if not assertion:
        raise ValueError(message)


def threshold_checks(mesh):
    settings=MODEL["design_representation"]["north_threshold"]
    slab_id=settings["slab_component_id"]
    floor=mesh[slab_id]
    z=settings["top_level_m"]
    require(settings["merged_component_id"] not in mesh,"Superseded overlapping floor survived")
    require(set(edge_valence(floor).values())=={2},"Threshold slab is not a closed, joined solid")
    candidates={}
    for name,obj in mesh.items():
        if obj.get("walk_role") not in {"support","both"}:
            continue
        heights=[(obj.matrix_world@Vector(p)).z for p in obj.bound_box]
        if min(heights)<=z+.1 and max(heights)>=z-.01:
            candidates[name]=mesh_tree(obj)
    xs=(-.973,-.727,-.463,-.209,.033,.278,.537,.763,.986)
    sections={
        "door_front":(-1.95,-2.045,-2.105),
        "door_reveal":(-2.157,-2.270,-2.345,-2.420,-2.510,-2.565),
        "door_back":(-2.617,-2.623,-2.695,-2.780),
    }
    hits=[]
    for section,ys in sections.items():
        for y in ys:
            for x in xs:
                layers=[]
                for name,tree in candidates.items():
                    hit,normal,idx,_=vertical(tree,x,y,z+.09,.12)
                    if hit is not None:
                        layers.append((name,hit,normal,idx))
                require(len(layers)==1 and layers[0][0]==slab_id,f"Threshold support is ambiguous at {x,y}")
                _,hit,normal,idx=layers[0]
                require(abs(hit.z-z)<.00005 and normal.z>.9999,f"Threshold plane broke at {x,y}")
                finish=floor.data.materials[floor.data.polygons[idx].material_index].name
                expected="plaster" if y<settings["finish_join_local_y_m"] else "stone"
                require(finish==expected,f"Threshold finish seam changed at {x,y}")
                hits.append({"section":section,"local_xy_m":[x,y],
                             "world_xyz_m":[round(v,7) for v in hit],
                             "surface_components":[slab_id],"finish":finish})
    low=vertical(candidates[slab_id],.033,-2.345,z-.02,.35)[0]
    require(low is not None and abs(z-low.z-.223)<.00005,"Threshold has no slab thickness")
    stair=mesh["north-stone-steps"]
    require(set(edge_valence(stair).values())=={2},"Entrance steps are not one closed section")
    stair_tree=mesh_tree(stair)
    # Split 2 mm either side of the last tread joint and compare actual height.
    join_y=.216
    seam=[vertical(tree,.053,y,z+.09,.15)[0] for tree,y in
          ((stair_tree,join_y+.002),(candidates[slab_id],join_y-.002))]
    require(all(p is not None for p in seam) and abs(seam[0].z-seam[1].z)<.00005,
            "Highest stair tread and landing are not flush")
    return {"stations":len(hits),"stations_by_section":dict(Counter(row["section"] for row in hits)),
            "nominal_slab_top_m":z,"actual_slab_thickness_m":round(z-low.z,8),
            "max_absolute_height_error_m":max(abs(row["world_xyz_m"][2]-z) for row in hits),
            "highest_tread_to_porch_joint_gap_m":abs(seam[0].z-seam[1].z),"stations_read_back":hits}


def shade_ground_checks(scene,mesh):
    ground=mesh["campus-ground"]
    actual=mesh_tree(ground)
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as source:
        native=json.load(source)
    frozen=BVHTree.FromPolygons(native["vertices"],native["faces"],all_triangles=True)
    samples=[]
    slopes=[]
    for x in (-10.2,-7.15,-4.1,3.22,4.1,7.15,10.2):
        section=[]
        for k in range(37):
            y=1.15+k/6
            before=vertical(frozen,x,y,22,10.)[0]
            after=vertical(actual,x,y,22,10.)[0]
            require(before is not None and after is not None,f"No forecourt surface at {x,y}")
            section.append({"x_m":x,"y_m":y,"frozen_z_m":before.z,"display_z_m":after.z})
        slopes.extend((abs(b[key]-a[key])*6,key) for a,b in zip(section,section[1:])
                      for key in ("frozen_z_m","display_z_m"))
        samples.extend(section)
    slope_maxima={key:max(s for s,k in slopes if key==k) for key in ("frozen_z_m","display_z_m")}
    require(slope_maxima["display_z_m"]<slope_maxima["frozen_z_m"],"Forecourt slope still has the sharper break")
    # Shared geometric vertices, particularly on the boundary at x=±3.5.
    xy=[((p-ORIGIN).dot(X),(p-ORIGIN).dot(Y)) for p in object_points(ground)]
    zone_edges=[degree for edge,degree in edge_valence(ground).items()
                if all(abs(xy[i][0])<14.8 and 4.10<xy[i][1]<10.55 for i in edge)]
    require(zone_edges and set(zone_edges)=={2},"Paving transition has unmatched interior edges")
    camera=scene.objects["wall_site"]
    scene.render.resolution_x=1470
    scene.render.resolution_y=1010
    frame=camera.data.view_frame(scene=scene)
    lo,hi=[tuple(f(v[i] for v in frame) for i in (0,1)) for f in (min,max)]
    view_ray=camera.matrix_world.to_quaternion()@DOWN
    dg=bpy.context.evaluated_depsgraph_get()
    pixels=[]
    for v in (.791,.849,.921,.965,.992):
        for u in (.025,.127,.276,.491,.647,.816,.978):
            p=Vector((lo[0]+u*(hi[0]-lo[0]),hi[1]-v*(hi[1]-lo[1]),frame[0].z))
            hit,xyz,_,_,obj,_=scene.ray_cast(dg,camera.matrix_world@p,view_ray,distance=100.)
            require(hit and obj.get("component_id")=="campus-ground",f"Clipped floor in lower photo at {u,v}")
            pixels.append({"fraction_xy":[u,v],"hit_component_id":"campus-ground",
                           "world_xyz_m":[round(a,7) for a in xyz]})
    return {"section_stations":len(samples),"slope_max_m_per_m":slope_maxima,
            "maximum_absolute_display_edit_m":max(abs(s["display_z_m"]-s["frozen_z_m"]) for s in samples),
            "checked_two_face_forecourt_edges":len(zone_edges),
            "foreground_camera_rays":len(pixels),"camera_samples":pixels,"section_samples":samples}


def main():
    scene_path=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(scene_path),load_ui=False)
    mesh={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    output={"passed":True,"part_id":MODEL["part_id"],
            "model_sha256":hashlib.sha256(scene_path.read_bytes()).hexdigest(),
            "threshold":threshold_checks(mesh),
            "forecourt":shade_ground_checks(bpy.context.scene,mesh)}
    (ROOT/"接合专项回读.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Threshold {output['threshold']['stations']} stations; foreground {output['forecourt']['foreground_camera_rays']} rays")


if __name__=="__main__":
    main()
