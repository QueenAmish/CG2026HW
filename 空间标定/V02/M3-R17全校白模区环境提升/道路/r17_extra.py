"""Attach and independently check the R17 L06, N01 and East Lake additions."""

import gzip
from hashlib import sha256
import json
from pathlib import Path

import bpy
from mathutils import Vector

from routes17 import cast_mesh, closed_edge_count, indexed_support, mesh_bounds, source_height


HERE = Path(__file__).resolve().parent
PACKAGE = HERE / "R17道路片区补件.json.gz"
ROOT_TAG = "r17_extra_road_package_sha256"
ROLE = "r17_extra_road_geometry"
AREAS = {"L06":"数学楼南横道", "N01":"伍沾德堂东入口", "E03":"园东湖岸缘", "E03-E04":"园东湖岸缘"}
ROOT_NAME = "R17 · 分区校道与园东湖岸缘补件"
DOWN = Vector((0.,0.,-1.))


def load():
    raw = PACKAGE.read_bytes()
    return json.loads(gzip.decompress(raw)), sha256(raw).hexdigest()


def child(container, name):
    group = container.children.get(name)
    if group is None:
        group = bpy.data.collections.new(name)
        container.children.link(group)
    return group


def extra_objects(scene):
    result = {}
    for obj in scene.objects:
        if obj.get("environment_role") != ROLE:
            continue
        key = obj["component_id"]
        if key in result:
            raise ValueError(f"道路补件组件 ID 重复 {key}")
        result[key] = obj
    return result


def add_component(collection, spec, signature):
    mat = bpy.data.materials.get(spec["material"])
    if mat is None:
        raise ValueError(f"R09 白模材质引用缺失：{spec['material']}")
    base = [round(x) for x in spec["vertices"][0]]
    local = [[x-o for x,o in zip(point,base,strict=True)] for point in spec["vertices"]]
    mesh = bpy.data.meshes.new(spec["name"])
    mesh.from_pydata(local,[],spec["faces"])
    mesh.update()
    if mesh.validate(verbose=False) or closed_edge_count(mesh.polygons):
        raise ValueError(f"R17 道路补件网格未闭合 {spec['component_id']}")
    mesh.materials.append(mat)
    source = mesh.attributes.new("source_surface_code","INT","FACE")
    source.data.foreach_set("value",spec["source_face_codes"])
    obj = bpy.data.objects.new(spec["name"],mesh)
    collection.objects.link(obj)
    obj.location = base
    obj["component_id"] = spec["component_id"]
    obj["environment_role"] = ROLE
    obj["r17_extra_surface_kind"] = spec["role"]
    obj[ROOT_TAG] = signature
    obj["geometry_revision"] = "M3-R17-EXTRA-01"
    obj["source_ids_json"] = json.dumps(spec["basis"],ensure_ascii=False)


def apply_geometry(scene):
    plan, signature = load()
    if not indexed_support(scene):
        raise ValueError("场景缺少连续地表。须装在同坐标的 R09 派生场景中")
    group = child(scene.collection,ROOT_NAME)
    existing = extra_objects(scene)
    new_count = 0
    for row in plan["geometry"]:
        key = row["component_id"]
        if key in existing:
            if existing[key].get(ROOT_TAG)!=signature:
                raise ValueError(f"已有道路补件与源包不同 {key}")
            continue
        area = key.split("/")[3]
        add_component(child(group,AREAS[area]),row,signature)
        new_count += 1
    scene[ROOT_TAG] = signature
    return {"package_sha256":signature,"new_components":new_count,"component_count":len(plan["geometry"]),
            "source_TIN_sha256":plan["baseline_terrain_sha256"],
            "domains":[{"component_id":row["component_id"],"area_m2":row["support_area_m2"],
                        "display_fill_m3":row["display_fill_m3"]} for row in plan["geometry"]]}


def pack_obj(obj):
    world = obj.matrix_world.copy()
    inverse = world.inverted()
    return obj, world, inverse, mesh_bounds(obj)


def ray(packed, xy, expected_z):
    obj, world, inverse, limits = packed
    x,y=xy
    if x<limits[0]-.002 or x>limits[2]+.002 or y<limits[1]-.002 or y>limits[3]+.002:
        return None
    xyz=(x,y,expected_z,1.)
    local=Vector(tuple(sum(float(a)*b for a,b in zip(row,xyz,strict=True)) for row in inverse[:3]))
    hit, point, normal, index = obj.ray_cast(local,inverse.to_3x3()@DOWN,distance=6.)
    if not hit or index<0:
        return None
    face=obj.data.polygons[index]
    mat=obj.material_slots[face.material_index].material if len(obj.material_slots) else None
    source_mat=obj.data.materials[face.material_index] if len(obj.data.materials) else None
    label=mat.name if mat else ""
    return {"z":float((world@point).z),"up":float((inverse.transposed().to_3x3()@normal).normalized().z),
            "id":obj.get("component_id") or obj.get("feature_id") or obj.name,
            "material":label,"source_material":source_mat.name if source_mat else label,
            "extra_surface_kind":obj.get("r17_extra_surface_kind")}


def verify_piece(spec, obj, ground, tolerance, signature):
    if obj is None:
        return {"component_id":spec["component_id"],"passed":False,"error":"component_missing"}
    packed=pack_obj(obj)
    checks=[]
    for item in spec["surface_controls"]:
        planned_z=item["target_z_m"]
        xy=item["xy"]
        actual=ray(packed,xy,planned_z+.55)
        old=source_height(xy,item["old_tin_z_m"],ground)
        observed=actual["z"] if actual else None
        current_diff=old-item["old_tin_z_m"] if old is not None else None
        recast=None
        if current_diff is not None and abs(current_diff)>tolerance:
            _,world,inverse,_=packed
            bottom,_=cast_mesh(obj,world,inverse,(*xy,item["old_tin_z_m"]-1.4),Vector((0.,0.,1.)),4.)
            under_z=float(bottom.z) if bottom is not None else None
            anchored=(under_z is not None and observed is not None and under_z-.004<=old<=observed-.002)
            recast={"source_z_delta_m":current_diff,"component_bottom_z_m":under_z,"pass_support":anchored}
        else:
            anchored=current_diff is not None and observed is not None and old<=observed-.002
        good=(actual is not None and actual["up"]>.49 and abs(observed-planned_z)<=tolerance and anchored)
        checks.append({"xy":xy,"target_z_m":planned_z,"saved_z_m":observed,"current_ground_z_m":old,
                       "original_ground_z_m":item["old_tin_z_m"],"changed_ground_check":recast,"passed":good})
    attribute=obj.data.attributes.get("source_surface_code")
    correct_sources=attribute is not None and [item.value for item in attribute.data]==spec["source_face_codes"]
    closed=len(obj.data.vertices)==len(spec["vertices"]) and not closed_edge_count(obj.data.polygons)
    errors=[item for item in checks if not item["passed"]]
    altered=[item for item in checks if item["changed_ground_check"] is not None]
    return {"component_id":spec["component_id"],"passed":not errors and correct_sources and closed and obj.get(ROOT_TAG)==signature,
            "faces":len(obj.data.polygons),"closed":closed,"source_face_codes_match":correct_sources,
            "controls":len(checks),"max_readback_error_m":max((abs(item["saved_z_m"]-item["target_z_m"]) for item in checks
                   if item["saved_z_m"] is not None),default=None),"ground_z_rechecks":altered,"failures":errors}


def road_body(scene):
    kinds={"continuous_surface","axis_granite_units","granite_slabs","entry_stone_paving",ROLE}
    return [pack_obj(obj) for obj in scene.objects if obj.type=="MESH" and obj.get("environment_role") in kinds]


def hard_hit(hit):
    if hit["extra_surface_kind"]:
        return hit["extra_surface_kind"]=="hard"
    label=hit["source_material"].lower()
    return any(token in label for token in ("铺","石面","步行","石缝","切石边","景观道缝底","road","paving","granite","花岗岩"))


def inspect_route(scene, records, faces, key):
    start_z=23.0 if key=="L06" else 11.0
    rows=[]
    for rec in records:
        found=[result for obj in faces if (result:=ray(obj,rec["xy"],start_z)) is not None]
        best=max(found,key=lambda t:t["z"],default=None)
        rows.append(rec|{"hit":best,"passed":best is not None and hard_hit(best) and best["up"]>.76})
    jumps=[]
    for axis in (-.60,-.42,0.,.42,.60):
        heights=[r["hit"]["z"] for r in rows if r["offset_m"]==axis and r["hit"] is not None]
        jumps.extend(abs(b-a) for a,b in zip(heights,heights[1:]))
    max_delta=max(jumps,default=0.)
    return {"hard_hits":sum(row["passed"] for row in rows),"total":len(rows),"max_adjacent_height_change_m":max_delta,
            "passed":all(row["passed"] for row in rows) and max_delta<=.17,
            "failed":[r for r in rows if not r["passed"]]}


def toe_check(scene, records, surfaces):
    stair=next((obj for obj in scene.objects if obj.type=="MESH" and obj.get("component_id")=="entry-east-steps"
                and str(obj.get("part_id", "")).endswith("000011")),None)
    old_step=pack_obj(stair) if stair is not None else None
    north=Vector((.97558647,-.21961566))
    checks=[]
    for rec in records:
        results=[item for obj in surfaces if (item:=ray(obj,rec["xy"],9.8)) is not None]
        ground=max(results,key=lambda t:t["z"],default=None)
        left=(Vector(rec["xy"])-north*.17)[:2]
        first=ray(old_step,left,8.9) if old_step else None
        grade=ground["z"] if ground else None
        difference=first["z"]-grade if first is not None and grade is not None else None
        okay=grade is not None and abs(grade-rec["target_z_m"])<=.031 and (first is None or .12<=difference<=.18)
        checks.append({"xy":rec["xy"],"ground_z_m":grade,"first_step_z_m":first["z"] if first else None,
                       "remaining_step_rise_m":difference,"passed":okay})
    return {"passed":all(item["passed"] for item in checks),"actual_000011_stair_loaded":stair is not None,
            "checks":checks}


def inspect_water(scene, planned, surfaces):
    level=planned["water_display_level_m"]
    additional_water=[pack_obj(obj) for obj in scene.objects if obj.type=="MESH" and
                      obj.get("environment_role") in {"water","water_connection"}]
    checks=[]
    for record in planned["wet_dry_controls"]:
        wet_out=[hit for p in [*surfaces,*additional_water] if (hit:=ray(p,record["wet_xy"],level+1)) is not None]
        dry_out=[hit for p in surfaces if (hit:=ray(p,record["dry_xy"],level+1)) is not None]
        wet=max(wet_out,key=lambda hit:hit["z"],default=None)
        dry=max(dry_out,key=lambda hit:hit["z"],default=None)
        good=(wet is not None and abs(wet["z"]-level)<.01 and not wet["extra_surface_kind"] and
              dry is not None and dry["extra_surface_kind"] in {"bank","bank_stone"} and
              .003<dry["z"]-level<.14 and dry["up"]>.71)
        checks.append(record|{"wet":wet,"dry":dry,"passed":good})
    return {"passed":all(item["passed"] for item in checks),"preserved_display_level_m":level,
            "rounded_coverage_m2":planned["candidate_bank_over_original_water_m2"],
            "preserved_R03_domain":planned["held_R03_domain"],"wet_dry_probes":len(checks),
            "failures":[item for item in checks if not item["passed"]]}


def bearing_contacts(scene, records, surface):
    obj=next((o for o in scene.objects if o.type=="MESH" and o.get("component_id")=="base-east-bearing"
              and str(o.get("part_id", "")).endswith("000011")),None)
    native=pack_obj(obj) if obj else None
    installed=pack_obj(surface) if surface else None
    check=[]
    for record in records:
        xy=record["xy"]
        top=ray(installed,xy,record["target_z_m"]+.6) if installed else None
        foot=None
        if native is not None:
            raw,_,frame,_=native
            point,_=cast_mesh(raw,raw.matrix_world,frame,(*xy,record["bearing_bottom_z_m"]-1.),Vector((0.,0.,1.)),2.)
            foot=float(point.z) if point is not None else None
        above=(top["z"]-(foot if foot is not None else record["bearing_bottom_z_m"])) if top is not None else None
        valid=above is not None and -.005<=above<=.031 and (native is None or foot is not None)
        check.append({"xy":xy,"surface_z_m":top["z"] if top else None,"old_bearing_bottom_z_m":foot,
                      "ground_penetrates_bearing_by_m":above,"passed":valid})
    return {"passed":all(row["passed"] for row in check),"actual_bearing_loaded":native is not None,"checks":check}


def review_geometry(scene):
    plan, signature=load()
    active=extra_objects(scene)
    terrain=indexed_support(scene)
    components=[verify_piece(row,active.get(row["component_id"]),terrain,plan["control_z_tolerance_m"],signature)
                for row in plan["geometry"]]
    surfaces=road_body(scene)
    walks={key:inspect_route(scene,checks,surfaces,key) for key,checks in plan["routes"].items()}
    toes=toe_check(scene,plan["n01_step_toe"],surfaces)
    bearing=bearing_contacts(scene,plan["n01_outer_bearing"],active.get("CAMPUS/R17/EXTRA/N01/EAST-FOOTING"))
    lake=inspect_water(scene,plan["east_lake"],surfaces)
    good=(scene.get(ROOT_TAG)==signature and len(active)==len(components) and
          all(item["passed"] for item in components) and all(item["passed"] for item in walks.values()) and
          toes["passed"] and bearing["passed"] and lake["passed"])
    return {"passed":good,"package_sha256":signature,"components":components,"routes":walks,"N01_toe":toes,
            "N01_outer_bearing":bearing,"east_lake":lake}
