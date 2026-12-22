"""Read the signed building and only the saved water/ground tiles around the south arc."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
SOURCE = STAGE / "实景精修/建筑/材质库/000295.blend"
GROUND = STAGE / "实景精修/装配/南校园地表与景观.blend"
ORIGINAL = STAGE.parent / "全校高精度白模/批次18/000295_熊德龙学生活动中心"
PICTURES = STAGE / "工作/精修/站位初样"
WATER_NAMES = ("E+02 N-01 · 水面参考", "园东湖水平水面到岸脚")
GRADE_NAMES = ("E+02 N-01 · 接地与绿地", "E+02 N-01 · 地面道路与广场", "R03 地表裁切 · 岸弯与步道两侧地表过渡")


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


def cid(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name)


def source_name(material):
    variant_base = material.get("r171_301_original_material")
    if isinstance(variant_base,bpy.types.Material):
        material = variant_base
    src = material.get("r17_source_surface")
    if isinstance(src,bpy.types.Material):
        return src.name
    return material.get("r17_finish_review_source") or material.name


def value(socket):
    if socket.is_linked:
        return [[link.from_node.name,link.from_socket.name] for link in socket.links]
    raw = socket.default_value
    return round(raw,6) if isinstance(raw,float) else [round(x,6) for x in raw]


def material_state(material):
    info = {"id":material.name,"source":source_name(material),"display_color": list(material.diffuse_color)}
    tree = material.node_tree
    if not tree:
        return info
    output = next((node for node in tree.nodes if node.type=="OUTPUT_MATERIAL" and node.is_active_output),None)
    if not output or not output.inputs["Surface"].is_linked:
        return info
    active = output.inputs["Surface"].links[0].from_node
    if active.type != "BSDF_PRINCIPLED":
        return {**info,"surface":active.type}
    data = {key:value(active.inputs[key]) for key in ("Base Color","Roughness","Transmission Weight","IOR","Alpha","Metallic","Normal")}
    group = tree.nodes.get("R17 Surface Finish")
    if group:
        data["surface_group_inputs"] = {key:value(group.inputs[key]) for key in ("Source Color","Color Target","Color Mix","Material Roughness","Micro Relief m","Moisture")}
    return {**info,"settings":data}


def rounded(vec):
    return [round(float(v),6) for v in vec]


def bounds(obj):
    pts = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    return [rounded([f(p[i] for p in pts) for i in range(3)]) for f in (min,max)]


def classifications(scene, objects, frame, x,y, tol=130.):
    matrix = Matrix(frame["projection"])
    dx,dy = x-.5,.5-y
    size = 36./frame["lens"]
    vector = matrix.to_3x3()@Vector((dx*size,dy*size*.625,-1.))
    return intercept(scene,objects,matrix.translation,vector.normalized(),tol)


def intercept(scene, objects, pose, direction, tol=16.):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    distance = 0.
    items = []
    for _ in range(7):
        hit,point,n,face,obj,_ = scene.ray_cast(depsgraph,pose,direction,distance=tol-distance)
        if not hit or face<0:
            break
        valid = obj.name in objects
        distance += (point-pose).length+.0002
        pose = point+direction*.0002
        if not valid:
            continue
        poly = obj.data.polygons[face]
        slot = obj.material_slots[poly.material_index].material
        raw = source_name(slot) if slot else None
        items.append({"id":cid(obj),"material":raw,"xyz":rounded(point),"normal":rounded(n),
                      "role":obj.get("role"),"room":obj.get("room_id"),"distance":round(distance,5)})
        if raw not in {"glass", "door_glass"} and len(items)>=1:
            break
    return items


def arc_probe(scene, component_rows):
    layout = load(ORIGINAL/"layout_xiong.json")["transform"]
    org,u,s = (layout[k] for k in ("origin_local_xy_m","u_axis_east","s_axis_south"))
    center = Vector((*[org[i]+u[i]*30.2+s[i]*49.48 for i in range(2)],0.))
    openings = []
    for obj in component_rows.values():
        if not cid(obj).endswith(".south.curved-window"):
            continue
        to_world = obj.matrix_world
        glazing_indices = {i for i,slot in enumerate(obj.material_slots) if slot.material and source_name(slot.material)=="glass"}
        for poly in obj.data.polygons:
            if poly.material_index not in glazing_indices or poly.area < .14:
                continue
            pane = to_world @ poly.center
            pane_direction = pane-center
            pane_direction.z = 0.
            pane_direction.normalize()
            normal = to_world.to_3x3() @ poly.normal
            if normal.dot(pane_direction) < .7:
                continue
            sequence = intercept(scene,component_rows,pane+1.05*pane_direction,-pane_direction)
            openings.append({"component_id":cid(obj),"pane_face":poly.index,"pane_center":rounded(pane),"hits":sequence})
    return openings


def append_ground(scene):
    with bpy.data.libraries.load(str(GROUND),link=False) as (available,selected):
        selected.objects = [name for name in available.objects if name in WATER_NAMES+GRADE_NAMES]
    for obj in selected.objects:
        scene.collection.objects.link(obj)
    scene.view_layers[0].update()
    return [obj for obj in selected.objects if obj]


def inspect_edge(objects, ground):
    waters = [o for o in ground if o.name in WATER_NAMES]
    solid = [o for o in ground if o.name in GRADE_NAMES]

    def down(obj, x, y):
        m = obj.matrix_world.inverted()
        hit, point, _, _ = obj.ray_cast(m@Vector((x,y,24.)),m.to_3x3()@Vector((0.,0.,-1.)),distance=14.)
        return obj.matrix_world @ point if hit else None

    reports = []
    for obj in objects.values():
        component = cid(obj)
        if not component.startswith(("site.south_terrace.base.","site.west_terrace.base.","site.south.lake-rail","site.south.terrace-piers")):
            continue
        positions = [obj.matrix_world@v.co for v in obj.data.vertices]
        chosen = sorted({tuple(round(c,4) for c in xyz[:2]) for xyz in positions})
        hits = []
        for x,y in chosen:
            for wet in waters:
                if (where := down(wet,x,y)) is not None:
                    hits.append(rounded(where))
                    break
        clearance = []
        if "terrace.base." in component:
            obj.data.calc_loop_triangles()
            triangles = [tri for tri in obj.data.loop_triangles if tri.normal.z > .75]
            for tri in triangles:
                midpoint = sum((positions[i] for i in tri.vertices),Vector((0.,0.,0.)))/3.
                samples = [(item.name, hit.z) for item in solid if (hit:=down(item,midpoint.x,midpoint.y)) is not None]
                if samples:
                    feed,z = max(samples,key=lambda v:v[1])
                    clearance.append({"terrace_xyz":rounded(midpoint),"ground":feed,"ground_z_m":round(z,6),
                                      "terrace_minus_ground_m":round(midpoint.z-z,6)})
        reports.append({"component_id":component,"bounds_world_m":bounds(obj),"tested_xy":len(chosen),
                        "water_projection_hits":hits,"saved_ground_clearance":clearance})
    return {"ground":[{"name":o.name,"id":cid(o),"bounds":bounds(o)} for o in ground],"ledge_and_piers":reports}


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    physical = {o.name:o for o in scene.objects if o.type=="MESH" and not o.hide_render}
    exterior = bpy.data.collections["Exterior_000295"]
    material, components = {}, []
    for obj in exterior.all_objects:
        if obj.type!="MESH":
            continue
        bind = Counter(p.material_index for p in obj.data.polygons)
        effective = []
        for i,slot in enumerate(obj.material_slots):
            if not slot.material or not bind[i]:
                continue
            name = slot.material.name
            material.setdefault(name,material_state(slot.material))
            effective.append([i,source_name(slot.material),name,bind[i],slot.link])
        components.append({"id":cid(obj),"name":obj.name,"role":obj.get("role"),"bounds_world_m":bounds(obj),
                           "render":not obj.hide_render,"evidence":obj.get("evidence_state"),"material_slots":effective})
    sightlines = {}
    for key,values in (("T01",[(.53,.055),(.57,.155),(.68,.145),(.73,.117),(.84,.137),(.90,.15),(.95,.16),(.695,.204),(.74,.206)]),
                       ("E07",[(.82,.221),(.86,.287),(.89,.35),(.91,.427),(.98,.428)])):
        frame = load(PICTURES/(key+"_草皮二次.json"))
        sightlines[key] = [{"screen":(x,y),"hits":classifications(scene,physical,frame,x,y)} for x,y in values]
    arc = arc_probe(scene,physical)
    grade = append_ground(scene)
    coast = inspect_edge(physical,grade)
    result = {"source_sha256":sha(SOURCE),"public_readonly_source_sha256":sha(GROUND),"exterior_components":components,
              "live_materials":material,"published_stations_rays":sightlines,"radial_from_glass":arc,"shore_readback":coast}
    save(HERE/"保存场景原饰面与实洞.json",result)
    print("Exterior",len(components),"materials",len(material),"arc probes",len(arc),flush=True)
    print("Ledge and piers",[(row["component_id"],row["bounds_world_m"],row["tested_xy"],len(row["water_projection_hits"]))
                            for row in coast["ledge_and_piers"]],flush=True)


if __name__=="__main__":
    main()
