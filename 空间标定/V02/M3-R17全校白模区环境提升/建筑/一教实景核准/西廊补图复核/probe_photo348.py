"""Compare the new 348 photo's inferred optical axes with the current signed geometry."""

from collections import Counter
import json
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from audit348 import SOURCE, cid, sha

ROOT = HERE.parents[2]
GROUND = ROOT/"实景精修/装配/南校园地表与景观.blend"
PUBLIC_NAMES = ("E+00 N+00 · 接地与绿地", "E+00 N+00 · 地面道路与广场", "E+00 N+01 · 接地与绿地",
                "E+00 N+01 · 地面道路与广场", "一教西门 · 找平平台与实体石铺地",
                "中轴东道 · 一教及北草坪 · 花岗岩与平接边石")
PHOTO_PIXELS = {
    "edge_left_red_wall":(295,360),"rear_red_left":(517,360),"rear_red_right":(656,348),
    "stairs_in_porch":(650,425),"under_beam":(550,230),"first_pier_pale_face":(564,388),
    "window_shade":(531,141),"parapet_raised_shape":(610,146),"across_step":(505,503),
}
Photo_rail_x = (281,297,313,335,354,377,409,449,487,529,566,616,657,719,834)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def xyz(v):
    return [round(float(x),6) for x in v]


def world(u,v,z):
    return Vector((ORIGIN[0]+U[0]*u+V[0]*v,ORIGIN[1]+U[1]*u+V[1]*v,z))


def local(point):
    d = (point[0]-ORIGIN[0],point[1]-ORIGIN[1])
    return Vector((U[0]*d[0]+U[1]*d[1],V[0]*d[0]+V[1]*d[1],point[2]))


def frame_direction(rotation,pixel,principal):
    h,v = pixel
    w,y = principal["native_pixels"]
    f = principal["lens_35_mm"]*w/36.
    return (rotation@Vector(((h-w/2.)/f,(y/2.-v)/f,-1.))).normalized()


def material_at(obj,face):
    if face<0 or face>=len(obj.data.polygons):
        return None
    slot = obj.data.polygons[face].material_index
    return obj.material_slots[slot].material.name if slot < len(obj.material_slots) and obj.material_slots[slot].material else None


def scan_public(scene):
    with bpy.data.libraries.load(str(GROUND),link=False) as (available,selected):
        selected.objects = [name for name in available.objects if name in PUBLIC_NAMES]
    for obj in selected.objects:
        scene.collection.objects.link(obj)
    return selected.objects


def height_at(obj,x,y):
    inv = obj.matrix_world.inverted()
    hit,pos,_,face = obj.ray_cast(inv@Vector((x,y,24.6)),inv.to_3x3()@Vector((0.,0.,-1.)),distance=19.)
    if hit:
        return round((obj.matrix_world@pos).z,6),face
    return None


def components(scene):
    keep = []
    for obj in scene.objects:
        if obj.type!="MESH":
            continue
        key = cid(obj)
        if not ("west_" in key and any(t in key for t in ("portico","lightwell","annex_stair","310_311_312"))):
            continue
        points = [local(obj.matrix_world@v.co) for v in obj.data.vertices]
        bounding = [xyz([f(v[i] for v in points) for i in range(3)]) for f in (min,max)]
        use = Counter(p.material_index for p in obj.data.polygons)
        keep.append({"component_id":key,"obj":obj.name,"role":obj.get("role"),"layout_local_xyz":bounding,
                     "faces_from_slot":{m.material.name:use[i] for i,m in enumerate(obj.material_slots) if m.material},
                     "collections":[c.name for c in obj.users_collection],"render":not obj.hide_render})
    return keep


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    objects = scan_public(scene)
    scene.view_layers[0].update()
    p = read(HERE/"新图取景候选.json")
    eye = Vector(p["position"])
    normal = (Vector(p["target"])-eye).to_track_quat("-Z","Y")@Quaternion(Vector((0.,0.,1.)),p["roll_rad"])
    deps = bpy.context.evaluated_depsgraph_get()
    probe_rays = {}
    for label,pixel in PHOTO_PIXELS.items():
        ray = frame_direction(normal,pixel,p)
        first = []
        pose = eye.copy()
        for _ in range(5):
            ok,point,n,face,obj,_ = scene.ray_cast(deps,pose,ray,distance=65.)
            if not ok or obj.type!="MESH":
                break
            first.append({"component_id":cid(obj),"location_world_m":xyz(point),"local_xyz_m":xyz(local(point)),
                          "normal_world":xyz(n),"slot":material_at(obj,face),"role":obj.get("role")})
            pose=point+ray*.005
        a,b = local(eye),local(eye+ray)-local(eye)
        stations = {str(u):xyz(a+b*((u-a.x)/b.x)) for u in (.55,1.03,3.8,5.2,7.2,8.45,12.5)}
        probe_rays[label] = {"pixel":pixel,"saved_mesh_hits":first,"intersected_assembly_planes_local":stations}
    rail = []
    for x in Photo_rail_x:
        a = local(eye)
        # x pixel plus an approximate traced top from the perspective front line. The u of the slab is checked later.
        ray = frame_direction(normal,(x,351.5-.353*x),p)
        d = local(eye+ray)-a
        result = a+d*((.60-a.x)/d.x)
        rail.append({"x_px":x,"u_v_z_m":xyz(result)})
    tiles = [p["position"][:2],(126.5,241.),(127.5,244.),(127.,249.),(129.5,252.),(130.1,258.),(128.5,263.),(127.5,268.5)]
    stands = [{"xy":list(xy),"visible_hits":[[cid(o),h[0]] for o in objects if (h:=height_at(o,*xy)) is not None]} for xy in tiles]
    value = {"original":sha(SOURCE),"land":sha(GROUND),"eye_local_xyz_m":xyz(local(eye)),"scene_component_geometry":components(scene),
             "camera_pixels_probes":probe_rays,"rail_post_station_indicators":rail,"terrain_for_camera_and_approach":stands}
    (HERE/"实网剖视与照片射线.json").write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("Photo section results",len(value["scene_component_geometry"]),"eye",stands[0],flush=True)


camera = read(HERE/"新图取景候选.json")
ORIGIN,U,V = (camera["frame"][key] for key in ("origin","east","north"))

if __name__=="__main__":
    main()
