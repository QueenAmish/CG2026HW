"""独立重开保存版逐席和逐条支承检测，输出可定位的网格误差。"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE=Path(__file__).resolve().parent


def tree(object_list):
    p=[]; f=[]; names=[]
    for ob in object_list:
        now=len(p)
        p.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
        f.extend(tuple(now+i for i in face.vertices) for face in ob.data.polygons)
        names.extend([ob["component_id"]]*len(ob.data.polygons))
    return BVHTree.FromPolygons(p,f),names


def beneath(support,names,xyz,z0=.078,max_distance=.26):
    q,_,face,_=support.ray_cast(xyz+Vector((0,0,z0)),Vector((0,0,-1)),max_distance)
    if q is None:
        return [None,None]
    return [round(q.z-xyz.z,7),names[face]]


def point_uv(model,xyz):
    b=model["basis"]; u,v=b["u_axis"],b["v_axis"]; a,b0=b["origin_xy"]
    x,y,z=xyz
    return [round((x-a)*u[0]+(y-b0)*u[1],4),round((x-a)*v[0]+(y-b0)*v[1],4),round(z,5)]


def all_routes(model,mesh):
    support,support_names=tree(ob for ob in mesh.values() if ob.get("walk_role") in ("support","both"))
    obs,obs_names=tree(ob for ob in mesh.values() if ob.get("walk_role") in ("obstacle","both"))
    errors=[]
    site_hits={}
    obstacles={}
    for point in model["site_contacts"]:
        xy=Vector(point["xyz"])
        dz,tag=beneath(support,support_names,xy)
        site_hits[point["id"]]={"difference_m":dz,"support":tag,"uvz":point_uv(model,xy)}
        if dz is None or abs(dz)>.03:
            errors.append([point["id"],"contact",point_uv(model,xy),dz,tag])
    for route in model["paths"]:
        row=route["id"]
        coords=[Vector(p) for p in route["points"]]
        for i,a in enumerate(coords,1):
            dz,name=beneath(support,support_names,a)
            if dz is None or abs(dz)>.03:
                errors.append([row,f"station.{i}",point_uv(model,a),dz,name])
        for i,(a,b) in enumerate(zip(coords,coords[1:]),1):
            diff=b-a
            seen=set()
            if diff.length<.00001:
                continue
            offset=Vector((-diff.y,diff.x,0)).normalized()
            for side in (0,-route["clearance_m"],route["clearance_m"]):
                for z in (.64,1.48):
                    p=a+offset*side+Vector((0,0,z))
                    hit,_,face,distance=obs.ray_cast(p,diff.normalized(),diff.length)
                    if hit is not None and obs_names[face] not in seen:
                        tag=obs_names[face]
                        errors.append([row,f"clearance.{i}",point_uv(model,hit),round(distance,4),tag])
                        seen.add(tag)
                        obstacles[tag]=obstacles.get(tag,0)+1
    return errors, site_hits, obstacles


def seats(model,mesh):
    out={}
    errors=[]
    for room in ("M203","M201"):
        spec=model["expected_room_assembly"][room]
        expected=spec["seats"]
        rows=[ob for name,ob in mesh.items() if name.startswith(spec["seat_prefix"])]
        if len(rows)!=expected:
            errors.append([room,"capacity",len(rows),expected])
        surfaces=[ob for name,ob in mesh.items() if name.startswith("M203.tread.") or name=="slab.L2.main"]
        surface,names=tree(surfaces)
        foot_geometry_errors=[]
        maxdelta=0.
        distribution=Counter()
        all_seats=[]
        for ob in rows:
            pos=ob.matrix_world.translation
            delta,tag=beneath(surface,names,pos,.11,.24)
            if delta is None or abs(delta)>.03:
                foot_geometry_errors.append([ob["component_id"],delta,tag,point_uv(model,pos)])
            else:
                maxdelta=max(maxdelta,abs(delta))
            if ob.get("seat_row"):
                distribution[ob["seat_row"]]+=1
            if room=="M203":
                if (ob.get("room_id")!=room or not ob.get("fixed_to_tread") or len(ob.data.vertices)<65 or
                    abs(pos.z-ob["expected_floor_z_m"])>.005):
                    errors.append([room,"fixed_seat_label_or_mesh",ob["component_id"]])
                low=min(v.co.z for v in ob.data.vertices)
                for x in (0.,-.209,.209):
                    f=ob.matrix_world@Vector((x,.095,low))
                    dz,ground=beneath(surface,names,f,.075,.20)
                    if dz is None or abs(dz)>.03:
                        foot_geometry_errors.append([ob["component_id"],dz,ground,point_uv(model,f)])
            all_seats.append({"id":ob["component_id"],"station_uvz":point_uv(model,pos),"support":tag,"m":delta})
        if foot_geometry_errors:
            errors.extend(foot_geometry_errors)
        if distribution and [distribution[i] for i in range(1,19)]!=spec["individual_row_counts"]:
            errors.append([room,"row_geometry_counts",dict(distribution)])
        out[room]={"seat_meshes":len(rows),"seat_ground_max_difference_m":maxdelta,
                   "rows":dict(distribution),"contacts":all_seats,
                   "saved_seat_depth_probes":3*len(rows) if room=="M203" else 0}
    return errors,out


def piers(model,m):
    water=m["site.lake_surface_near_386"]["display_water_z_m"]
    footing_names=[n for n in m if n.startswith("lake.arc.underwater_footing.")]
    result=[]
    for f in footing_names:
        idx=f[-2:]
        col=m[f"lake.arc.round_column.{idx}"]
        base=m[f]
        bottom=min((col.matrix_world@p.co).z for p in col.data.vertices)
        top=max((base.matrix_world@p.co).z for p in base.data.vertices)
        deck_bottom=min((m["lake.arc.supporting_deck"].matrix_world@p.co).z
                                      for p in m["lake.arc.supporting_deck"].data.vertices)
        head=max((col.matrix_world@p.co).z for p in col.data.vertices)
        result.append({"id":f,"column_embeds_in_footing_m":round(top-bottom,5),
                       "continuous_to_deck_m":round(head-deck_bottom,5),"display_water_above_base_m":round(water-top,5)})
    return result


def aisle_readings(model,m):
    basis=model["basis"]
    north=Vector((*basis["v_axis"],0))
    origin=Vector((*basis["origin_xy"],0))
    by_row={}
    for name,obj in m.items():
        if not name.startswith("M203.fixed_seat."):
            continue
        axis=[(obj.matrix_world@v.co-origin).dot(north) for v in obj.data.vertices]
        row=by_row.setdefault(obj["seat_row"],{})
        group=row.setdefault(obj["seat_section"],[])
        group.append((min(axis),max(axis)))
    measures=[]
    for i in sorted(by_row):
        grp=by_row[i]
        to_min=lambda n: min(x[0] for x in grp[n])
        to_max=lambda n: max(x[1] for x in grp[n])
        measures.append({"row":i,"south_aisle_net_m":round(to_min("middle")-to_max("south"),5),
                         "north_aisle_net_m":round(to_min("north")-to_max("middle"),5)})
    return measures


def wave_support(m):
    wave=m["roof.wave.curved_metal_top"]
    roof,_=tree([wave])
    p=[]
    for name,ob in m.items():
        if not name.startswith("roof.wave.mullion."):
            continue
        coords=[ob.matrix_world@v.co for v in ob.data.vertices]
        top=max(v.z for v in coords)
        xy=sum(coords,Vector((0,0,0)))/len(coords)
        node,_,_,_=roof.ray_cast(Vector((xy.x,xy.y,33.80)),Vector((0,0,1.)),3.4)
        p.append({"component_id":name,"upper_embed_m":round(top-node.z,6) if node is not None else None})
    bottom=min((m["roof.wave.brick_base"].matrix_world@v.co).z
               for v in m["roof.wave.brick_base"].data.vertices)
    tower_top=max((m["tower.L6.south_glazing"].matrix_world@v.co).z
                  for v in m["tower.L6.south_glazing"].data.vertices)
    return {"mullion_connections":p,"brick_tower_to_base_embed_m":round(tower_top-bottom,5)}


def profiles(model,mesh):
    b=model["basis"]
    ox,oy=b["origin_xy"]; vx,vy=b["v_axis"]; ux,uy=b["u_axis"]
    ground,_=tree([mesh["site.land_to_shared_edge"],mesh["site.south_campus_path"]])
    access,_=tree([o for name,o in mesh.items()
          if name.startswith("entry.arc_stair.tread.") or name=="entry.landing"])
    water,_=tree([mesh["site.lake_surface_near_386"]])
    deck,_=tree([mesh[key] for key in ("lake.arc.round_landing","lake.arc.lower_deck_link","lake.arc.apron_floor")])
    upper,_=tree([mesh["lake.arc.supporting_deck"]])
    def cast(group,u,v,z=30.0):
        xyz=Vector((ox+u*ux+v*vx,oy+u*uy+v*vy,z))
        hit,_,_,_=group.ray_cast(xyz,Vector((0,0,-1)),25.)
        return round(hit.z,6) if hit is not None else None
    south=[]
    for i in range(477):
        v=-36.20+.076*i
        south.append({"v":round(v,3),"ground_z":cast(ground,17.875,v),
                           "walk_z":cast(access,17.875,v)})
    lake=[]
    for i in range(201):
        u=45.5+.104*i
        lake.append({"u":round(u,3),"water_z":cast(water,u,3.15),
                     "walk_z":cast(deck,u,3.15),"underside_top_z":cast(upper,u,3.15)})
    return {"south_entry_u":17.875,"lakeside_v":3.15,"south_entry":south,"lakeside":lake}


def facade_details(model,mesh):
    result=[]
    for k in ("L3","L4","L5","L6"):
        parts={}
        for n,key in (("ledge",f"S.{k}.ribbon.ledge_face"),("soffit",f"S.{k}.ribbon.beam_soffit"),
                      ("front_pier",f"S.{k}.ribbon.front_pier.03"),("rear_glazing",f"S.{k}.body.pane.03")):
            ob=mesh[key]
            vs=[point_uv(model,ob.matrix_world@v.co) for v in ob.data.vertices]
            parts[n]={"id":key,"u_min_m":min(p[0] for p in vs),"u_max_m":max(p[0] for p in vs),
                      "v_front_m":min(p[1] for p in vs),"v_back_m":max(p[1] for p in vs)}
        result.append({"level":k,"meshes":parts,
                "window_recess_from_ledge_m":round(parts["rear_glazing"]["v_front_m"]-parts["ledge"]["v_front_m"],4),
                "continuous_ledge_span_m":round(parts["ledge"]["u_max_m"]-parts["ledge"]["u_min_m"],4)})
    plants=[ob.name for ob in bpy.data.collections["内庭景观参考"].all_objects if ob.type=="MESH"]
    return {"south_horizontal_continuity":result,"inner_court_closed_planters":[k for k in mesh if "planting_kerb." in k],
            "inner_court_reference_vegetation_outside_campus_model":plants,
            "plant_meshes_in_campus_model":[key for key in mesh if "reference_palm." in key]}


def shoreline_image_rays():
    scene=bpy.context.scene
    camera=bpy.data.objects["lake_piers"]
    width,height=(int(v) for v in camera["resolution_px"])
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    corners=camera.data.view_frame(scene=scene)
    camera_to_world=camera.matrix_world
    basis=camera_to_world.to_quaternion()
    left,right=min(p.x for p in corners),max(p.x for p in corners)
    low,high=min(p.y for p in corners),max(p.y for p in corners)
    dep=bpy.context.evaluated_depsgraph_get()
    results=[]
    for yy in (700,719,733,747):
        for xx in (966,972,975,978,981,985,992):
            local=Vector((left+(right-left)*(xx+.5)/width,high-(high-low)*(yy+.5)/height,corners[0].z))
            hit,xyz,_,_,obj,_=scene.ray_cast(dep,camera_to_world.translation,
                                            basis@local.normalized(),distance=90.)
            hit_component=obj.get("component_id",obj.name) if hit else None
            results.append({"image_pixel":[xx,yy],"component":hit_component,
                            "world_xyz":[round(v,6) for v in xyz] if hit else None})
    for xx,yy in ((250,521),(300,521),(420,516),(500,516),(730,497),(746,497)):
        local=Vector((left+(right-left)*(xx+.5)/width,high-(high-low)*(yy+.5)/height,corners[0].z))
        hit,xyz,_,_,obj,_=scene.ray_cast(dep,camera_to_world.translation,
                                        basis@local.normalized(),distance=90.)
        results.append({"image_pixel":[xx,yy],"component":obj.get("component_id",obj.name) if hit else None,
                        "world_xyz":[round(v,6) for v in xyz] if hit else None,
                        "support_zone":"lower_room_plinth"})
    return results


def main():
    params=argparse.ArgumentParser()
    params.add_argument("--allow-fail",action="store_true")
    args=params.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    model=json.loads((HERE/"model.json").read_text(encoding="utf8"))
    blend=HERE/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    bpy.context.view_layer.update()
    mesh={ob["component_id"]:ob for ob in bpy.data.collections["Campus_Model"].all_objects
          if ob.type=="MESH"}
    issues,sites,parts=all_routes(model,mesh)
    seat_errors,seat_results=seats(model,mesh)
    supports=piers(model,mesh)
    aisle=aisle_readings(model,mesh)
    waves=wave_support(mesh)
    facade=facade_details(model,mesh)
    bank=shoreline_image_rays()
    bank_fail=[r for r in bank if r["component"]!=("lake.arc.lower_room_plinth" if r.get("support_zone")
                                                  else "site.lakeshore_transition")]
    min_aisle=min(min(r["south_aisle_net_m"],r["north_aisle_net_m"]) for r in aisle)
    wave_gaps=[r for r in waves["mullion_connections"] if r["upper_embed_m"] is None or r["upper_embed_m"] < -.01]
    pier_fail=[r for r in supports if min(r[k] for k in ("column_embeds_in_footing_m","continuous_to_deck_m",
                                                                   "display_water_above_base_m"))<=0.]
    with blend.open("rb") as f:
        signature=hashlib.file_digest(f,"sha256").hexdigest()
    record={"blend_sha256":signature,"overall_passed":not any((issues,seat_errors,pier_fail,wave_gaps,min_aisle<1.18,
          facade["plant_meshes_in_campus_model"],bank_fail)),
       "lakeside_support_columns":supports,"site":sites,"venues":seat_results,
       "M203_between_seat_aisles":{"rows":aisle,"minimum_actual_mesh_clearance_m":min_aisle},
       "glazed_wave_roof_support":waves,
       "representative_site_sections":profiles(model,mesh),
       "facade_and_court_review":facade,
       "lakeshore_closeup_rays":bank,
       "route_issues":issues,"seat_issues":seat_errors,"pier_issues":pier_fail,"route_obstacles_by_component":parts}
    (HERE/"模型专项复核.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("Saved mesh checks",len(issues),"route issues,",len(seat_errors),"seat issues,",len(pier_fail),"pier issues")
    print("M203 minimum measured design mesh aisle m",min_aisle,"wave gaps",len(wave_gaps))
    for issue in issues[:85]:
        print(*issue,sep=" | ")
    for issue in seat_errors[:18]:
        print(*issue,sep=" | ")
    if not args.allow_fail and not record["overall_passed"]:
        raise RuntimeError("保存件尚有专项复核问题")


if __name__=="__main__":
    main()

