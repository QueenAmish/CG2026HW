"""Assemble editable white-model geometry and render or verify the saved Blender file."""

import argparse
import bisect
import gzip
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parent
BLEND = "格兰堂333栋_内外高精度白模.blend"
OUTSIDE = "01 格兰堂 · 建筑外部"
WALK = "06 从踏跺到四楼 · 连续导览"
PORTRAIT = "07 孙中山半身像 · 雕刻检查"
FLOORS = {1:"02 一楼 · 收藏研究剖视",2:"03 二楼 · 入口和首展厅剖视",3:"04 三楼 · 校史展览剖视",4:"05 四楼 · 科学和临展剖视"}

PALETTE = {
    "wall":(.75,.77,.76), "brick":(.79,.802,.793), "trim":(.84,.86,.85), "stone":(.69,.721,.71),
    "tread":(.78,.797,.79), "sash":(.165,.186,.18), "glass":(.66,.71,.70), "roof":(.54,.59,.58),
    "tile":(.69,.735,.718), "tile_dark":(.45,.48,.46), "tile_light":(.78,.80,.784),
    "case":(.34,.37,.356), "paper":(.85,.87,.845), "sculpture":(.655,.671,.659), "concrete":(.54,.57,.56),
    "sculpture_hair":(.275,.295,.282), "sculpture_shade":(.32,.333,.324), "sculpture_eye":(.491,.518,.499),
    "sculpture_detail":(.169,.190,.177),
    "light":(.91,.935,.925), "site":(.57,.585,.559), "road":(.48,.498,.486), "paving":(.61,.64,.62),
    "background":(.73,.75,.723),
}


def require(ok,message):
    if not ok:
        raise ValueError(message)


def source_data(root):
    with gzip.open(root/"白模生成数据.json.gz","rt",encoding="utf-8") as stream:
        return json.load(stream)


def scene_basis(data):
    frame=data["references"]["building_frame"]
    ox,oy=frame["origin_campus_XY_m"]
    ux,uy=frame["east_local_x"]
    vx,vy=frame["inward_local_y"]
    return Matrix(((ux,vx,0,ox),(uy,vy,0,oy),(0,0,1,0),(0,0,0,1)))


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


def white_material(key):
    color=PALETTE[key]
    material=bpy.data.materials.new(key)
    material.diffuse_color=(*color, .45 if key=="glass" else 1.0)
    material.use_nodes=True
    nt=material.node_tree
    principled=nt.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value=(*color,1)
    principled.inputs["Roughness"].default_value=.48 if key in {"sash","sculpture","tile"} else .68
    if key=="glass":
        output=nt.nodes.get("Material Output")
        transparent=nt.nodes.new("ShaderNodeBsdfTransparent")
        transparent.inputs[0].default_value=(.92,.944,.939,1)
        mixed=nt.nodes.new("ShaderNodeMixShader")
        mixed.inputs[0].default_value=.83
        principled.inputs["Roughness"].default_value=.15
        nt.links.new(principled.outputs[0],mixed.inputs[1])
        nt.links.new(transparent.outputs[0],mixed.inputs[2])
        nt.links.new(mixed.outputs[0],output.inputs[0])
    if key=="light":
        principled.inputs["Emission Color"].default_value=(.92,.965,.949,1)
        principled.inputs["Emission Strength"].default_value=.72
    return material


def scene_settings(scene, data):
    world=bpy.data.worlds.new(scene.name)
    world.use_nodes=True
    bg=world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value=(.82,.875,.895,1)
    bg.inputs["Strength"].default_value=.35
    scene.world=world
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1
    scene["source_part"]=data["references"]["part_id"]
    scene["source_geometry_revision"]=data["references"]["geometry_revision"]
    scene["coordinates"]=json.dumps(data["references"]["origin_v01"],ensure_ascii=False)
    scene["horizontal_crs"]="EPSG:32649"
    scene["vertical_display"]="EGM2008, H0_display = 0 m"
    scene["as_built_dimensions_verified"]=False
    scene["active_display_profile"]="null"
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=22
    scene.cycles.adaptive_threshold=.076
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=6
    scene.cycles.transparent_max_bounces=6
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.render.image_settings.file_format="PNG"


def make_camera(scene,basis,name,eye,focus,ratio,ortho=None,lens=23):
    data=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=basis@Vector(eye)
    obj.rotation_mode="QUATERNION"
    obj.rotation_quaternion=((basis@Vector(focus))-obj.location).to_track_quat("-Z","Y")
    data.clip_start=.065
    data.clip_end=380
    if ortho:
        data.type="ORTHO"
        data.ortho_scale=ortho
    else:
        data.lens=lens
    obj["resolution"]=list(ratio)
    return obj


def illuminator(collection,basis,label,kind,position,look,energy,scale):
    data=bpy.data.lights.new(label,kind)
    data.energy=energy
    if kind=="SUN":
        data.angle=scale
    else:
        data.shape="DISK"
        data.size=scale
    obj=bpy.data.objects.new(label,data)
    collection.objects.link(obj)
    obj.location=basis@Vector(position)
    obj.rotation_euler=((basis@Vector(look))-obj.location).to_track_quat("-Z","Y").to_euler()


def autofocus_animation(obj,basis,points,scene):
    p=[Vector(q) for q in points]
    d=[0.]
    for a,b in zip(p,p[1:]):
        d.append(d[-1]+(b-a).length)
    scene.render.fps=24
    scene.frame_start=1
    scene.frame_end=1+round(24*d[-1]/1.40)

    def pos(target):
        idx=min(len(d)-2,max(0,bisect.bisect_right(d,target)-1))
        return p[idx].lerp(p[idx+1],(target-d[idx])/(d[idx+1]-d[idx]))

    prev=None
    for frame in range(scene.frame_start,scene.frame_end+1):
        t=d[-1]*(frame-1)/(scene.frame_end-1)
        center=pos(t)
        forward=pos(min(d[-1],t+1.15))-pos(max(0,t-.38))
        if forward.xy.length<.025:
            forward=p[-1]-p[-2] if prev is None else prev
        if forward.xy.length>.02:
            prev=forward.copy()
        forward.z=-.047*forward.xy.length
        obj.location=basis@(center+Vector((0,0,1.59)))
        q=(basis.to_3x3()@forward).to_track_quat("-Z","Y")
        if frame>1 and obj.rotation_quaternion.dot(q)<0:
            q.negate()
        obj.rotation_quaternion=q
        obj.keyframe_insert("location",frame=frame)
        obj.keyframe_insert("rotation_quaternion",frame=frame)
    scene.frame_set(1)


def select_camera(scene,camera):
    scene.camera=camera
    scene.render.resolution_x,scene.render.resolution_y=camera["resolution"]


def studio_pad(scene,basis,z,material):
    mesh=bpy.data.meshes.new("场地底板")
    mesh.from_pydata([(-110,-120,z),(110,-120,z),(110,120,z),(-110,120,z)],[],[(0,1,2,3)])
    obj=bpy.data.objects.new("场地背景底板 · 仅渲染",mesh)
    scene.collection.objects.link(obj)
    obj.matrix_world=basis
    obj.data.materials.append(material)


def build(root, payload):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    exterior=bpy.context.scene
    exterior.name=OUTSIDE
    walk=bpy.data.scenes.new(WALK)
    portrait=bpy.data.scenes.new(PORTRAIT)
    floors={i:bpy.data.scenes.new(name) for i,name in FLOORS.items()}
    basis=scene_basis(payload)
    for scene in (exterior,walk,portrait,*floors.values()):
        scene_settings(scene,payload)
    palette={k:white_material(k) for k in PALETTE}
    groups={}
    for row in payload["records"]:
        name=row["layer"]
        if name not in groups:
            coll=bpy.data.collections.new(name)
            groups[name]=coll
            for scene in (exterior,walk):
                scene.collection.children.link(coll)
            if name.startswith("L") and "Ceilings" not in name:
                floors[int(name[1])].collection.children.link(coll)
        mesh=bpy.data.meshes.new(row["id"])
        mesh.from_pydata(row["vertices"],[],row["faces"])
        mesh.update()
        mesh.materials.append(palette[row["material"]])
        if row["smooth"]:
            mesh.polygons.foreach_set("use_smooth",[True]*len(mesh.polygons))
        obj=bpy.data.objects.new(row["name"]+" · "+row["material"],mesh)
        groups[name].objects.link(obj)
        obj.matrix_world=basis
        obj["stable_id"]=row["id"]
        obj["evidence_status"]=row["evidence"]
        obj["evidence_note"]=payload["evidence_classes"][row["evidence"]]
        obj["source_part"]=payload["references"]["part_id"]
        if row["room"]:
            obj["room_id"]=row["room"]
        if "轴心铜像与多层台座白模" in row["name"]:
            portrait.collection.objects.link(obj)
            obj["reference_source_ids"]="GH-P05 · 校史馆馆舍图"

    f1,f2,f3,f4=payload["site"]["floors"]
    sun=bpy.data.collections.new("Studio / 外部主照明")
    for scene in (exterior,walk):
        scene.collection.children.link(sun)
    illuminator(sun,basis,"南西向日光","SUN",(-30,-25,57),(0,6,f2),2.35,.19)
    illuminator(sun,basis,"立面补光","AREA",(20,-17,43),(0,7,f2+4),520,13)
    interior_light=bpy.data.collections.new("Studio / 室内参观照明")
    walk.collection.children.link(interior_light)
    for room in payload["rooms"]:
        left,bottom,right,top=room["bounds"]
        x,z=(left+right)/2,room["head"]-.19
        locations=[(x,(bottom+top)/2)]
        if room["mode"]=="corridor":
            locations=[(x,8.45) for x in (-13,-5.1,4.95,13.02)]
        if room["mode"]=="foyer":
            locations=[(0,3.10),(0,5.35)]
        for n,(u,v) in enumerate(locations):
            illuminator(interior_light,basis,f"{room['id']}·灯 {n+1}","AREA",(u,v,z),(u,v,room["z"]),
                        135 if room["mode"]=="foyer" else (97 if room["level"]==4 else 175),
                        min(2.68,max(1.55,(top-bottom)*.63)))
    studio_pad(exterior,basis,payload["site"]["site_base_z"]-.021,palette["background"])
    studio_pad(walk,basis,payload["site"]["site_base_z"]-.021,palette["background"])
    portrait.world.node_tree.nodes.get("Background").inputs["Strength"].default_value=.116
    portrait.view_settings.look="AgX - Medium High Contrast"
    illuminator(portrait.collection,basis,"左前雕刻掠射主光","AREA",(-.99,5.17,f2+2.37),(0,6.34,f2+1.44),68,.80)
    illuminator(portrait.collection,basis,"右后肩颈轮廓光","AREA",(.79,6.98,f2+2.12),(0,6.34,f2+1.38),35,.87)
    illuminator(portrait.collection,basis,"面部暗部回光","AREA",(.41,5.57,f2+1.39),(0,6.34,f2+1.57),9,.68)
    views={}

    def view(key,scene,eye,look,ratio,ortho=None,lens=23):
        obj=make_camera(scene,basis,key,eye,look,ratio,ortho,lens)
        views[key]={"scene":scene.name,"camera":obj.name,"size":list(ratio)}
        return obj

    camera_out=view("01_格兰堂外立面",exterior,(-25,-47,f2+20.5),(0,6.1,f2+6.65),(1680,1130),51.5)
    view("02_踏跺与券石近景",exterior,(-7.96,-14.5,f2+2.78),(0.12,1.0,f2+3.0),(1600,1050),lens=31)
    view("03_二楼门厅",walk,(-.065,2.37,f2+1.68),(.158,6.79,f2+1.65),(1620,1060),lens=14.25)
    view("04_首展厅",walk,(-16.64,6.625,f2+1.61),(-13.45,2.98,f2+1.34),(1620,1060),lens=20)
    view("05_四楼科考陈列",walk,(3.35,6.78,f4+1.62),(.06,2.88,f4+1.22),(1620,1060),lens=20)
    e=payload["site"]["eaves"]
    d=payload["site"]["depth"]
    view("06_钟楼与正脊收口",exterior,(6.4,d*.50-7.33,e+7.86),(0.,d*.50,e+4.28),(1520,1240),7.65)
    cam_portrait=view("07_孙中山半身像正面",portrait,(0,4.77,f2+1.52),(0,6.34,f2+1.395),(1220,1380),1.082)
    view("08_孙中山半身像侧前方",portrait,(-.93,4.95,f2+1.53),(0,6.34,f2+1.402),(1220,1380),1.076)
    select_camera(portrait,cam_portrait)
    for level,scene in floors.items():
        z=payload["site"]["floors"][level-1]
        illuminator(scene.collection,basis,"模型剖视顶光","AREA",(-12,-13,z+29),(0,8,z),7200,17)
        illuminator(scene.collection,basis,"模型剖视柔光","SUN",(-28,-19,z+40),(0,3,z),1.70,.28)
        cam=view(f"L{level}_楼层剖视",scene,(-17,-26,z+39),(0,8.25,z+.75),(1680,1140),46.7)
        select_camera(scene,cam)
    route=payload["routes"]["public_walk"]
    pc=make_camera(walk,basis,"建筑连续导览相机",(0,0,f2+1.59),(0,6,f2+1.55),(1440,960),lens=21)
    autofocus_animation(pc,basis,route,walk)
    select_camera(walk,pc)
    select_camera(exterior,camera_out)
    bpy.context.window.scene=exterior
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active
                space.region_3d.view_perspective="CAMERA"
                space.overlay.show_overlays=False
                space.shading.color_type="MATERIAL"
                space.clip_end=600
    write(root/"相机与渲染.json",views)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/BLEND),compress=True)


def mesh_tree(objects, predicate):
    vertices,faces=[],[]
    for o in objects:
        if predicate(o):
            start=len(vertices)
            vertices.extend(o.matrix_world@v.co for v in o.data.vertices)
            faces.extend([start+v for v in f.vertices] for f in o.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def verify(root,payload):
    bpy.ops.wm.open_mainfile(filepath=str(root/BLEND),load_ui=False)
    scene=bpy.data.scenes[OUTSIDE]
    bpy.context.window.scene=scene
    bpy.context.view_layer.update()
    found={obj["stable_id"]:obj for obj in scene.objects if obj.get("stable_id")}
    rows={row["id"]:row for row in payload["records"]}
    require(len(found)==len(rows) and found.keys()==rows.keys(),"场景构件 ID 不完整")
    basis=scene_basis(payload)
    counts=defaultdict(set)
    maximum=0.
    for sid,obj in found.items():
        row=rows[sid]
        verts=obj.data.vertices
        require(len(verts)==len(row["vertices"]) and len(obj.data.polygons)==len(row["faces"]),f"网格读回不一致 {sid}")
        require(row["evidence"]==obj["evidence_status"],f"数据可信状态不一致 {sid}")
        for v in (0,len(verts)//3,len(verts)//2,len(verts)-1):
            maximum=max(maximum,(obj.matrix_world@verts[v].co-basis@Vector(row["vertices"][v])).length)
        if row["room"]:
            require(obj["room_id"]==row["room"],f"房间 ID 未保留 {sid}")
            counts[row["room"]].add(row["name"])
    require(maximum<.001,"世界参考坐标不一致")
    require(all(counts[r["id"]]==set(r["assemblies"]) and len(counts[r["id"]])>=2 for r in payload["rooms"]),"存在空置房间或陈设没有保存")

    def layer(o):
        return o["stable_id"].split("/")[0].strip()

    def mostly_floor(o):
        label=o["stable_id"]
        return layer(o)=="Site" or "/ Floor/" in label or "Exterior / Entry/" in label or (
            any(k in label for k in ("上行梯段","中间平台与扶手","上层落地平台栏杆","楼梯侧梁")) and o.data.materials[0].name in {"tread","stone","concrete"})

    ground=mesh_tree(found.values(),mostly_floor)
    walls=mesh_tree(found.values(),lambda o: "/ Partitions/" in o["stable_id"] or "Exterior / South/" in o["stable_id"])
    support=[]
    for description,points in payload["routes"].items():
        for j,p in enumerate(points):
            q=basis@Vector(p)
            hit=ground.ray_cast(q+Vector((0,0,.09)),Vector((0,0,-1)),.275)[0]
            d=abs(q.z-hit.z) if hit is not None else 100.
            support.append((description,j,d))
    bad=[s for s in support if s[2]>.029]
    require(not bad,f"实际网格路线支撑异常 {bad[:15]}")
    collision=[]

    def segment(tree,a,b,lift):
        q=basis@Vector(a)
        d=(basis@Vector(b))-q
        if d.length<1e-5:
            return False
        return tree.ray_cast(q+Vector((0,0,lift)),d.normalized(),d.length)[0] is not None

    public=payload["routes"]["public_walk"]
    for i,(a,b) in enumerate(zip(public,public[1:])):
        for h in (.79,1.56):
            if segment(walls,a,b,h):
                collision.append([i,h,a,b])
    require(not collision,f"导览轴线碰到门墙 {collision[:10]}")
    checked=0
    for r in payload["rooms"]:
        low=r["section"]=="south"
        y=7.35 if low else 9.65
        for a,b,head in r["doors"]:
            x=(a+b)*.5
            require(not segment(walls,(x,y-.39,r["z"]),(x,y+.39,r["z"]),1.30),f"房间门洞被阻挡 {r['id']}")
            checked+=1
    walk=bpy.data.scenes[WALK]
    require(walk.camera.animation_data is not None and not scene["as_built_dimensions_verified"],"导览或测量状态错误")
    report={"passed":True,"blender_version":bpy.app.version_string,**payload["summaries"],
            "room_count_missing_functional_assemblies":0,"reopened_rooms":len(counts),"door_apertures_tested":checked,
            "route_support_checks":len(support),"worst_route_support_error_m":max(s[2] for s in support),
            "route_wall_intersections":len(collision),"tested_geometry_world_roundtrip_max_m":maximum,
            "walkthrough_duration_s":(walk.frame_end-1)/walk.render.fps,
            "as_built_dimensions_verified":False,"active_display_profile":None}
    write(root/"几何与动线回读.json",report)
    print(json.dumps(report,ensure_ascii=False))


def render(root,keys,quick):
    bpy.ops.wm.open_mainfile(filepath=str(root/BLEND),load_ui=False)
    views=json.loads((root/"相机与渲染.json").read_text(encoding="utf-8"))
    output=root/"白模视图"
    output.mkdir(exist_ok=True)
    for key in keys or views:
        view=views[key]
        scene=bpy.data.scenes[view["scene"]]
        bpy.context.window.scene=scene
        select_camera(scene,bpy.data.objects[view["camera"]])
        if key.startswith("L"):
            scene.render.engine="BLENDER_WORKBENCH"
            style=scene.display.shading
            style.color_type="MATERIAL"
            style.light="STUDIO"
            style.studio_light="paint.sl"
            style.show_specular_highlight=False
            style.show_shadows=True
            style.show_cavity=True
            style.cavity_type="BOTH"
            style.background_type="WORLD"
            scene.world.color=(.39,.41,.405)
            percent,samples=(50,9) if quick else (100,16)
        elif quick:
            percent,samples=50,9
        elif key.startswith("03_"):
            percent,samples=70,12
            scene.cycles.adaptive_threshold=.123
        elif key.startswith(("04_","05_","02_")):
            percent,samples=62,10
            scene.cycles.adaptive_threshold=.14
        else:
            percent,samples=100,24
        scene.render.resolution_percentage=percent
        scene.cycles.samples=samples
        scene.render.filepath=str(output/(key+("_快速" if quick else "")+".png"))
        bpy.ops.render.render(write_still=True,scene=scene.name)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","verify","render"))
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--quick",action="store_true")
    p.add_argument("--views",nargs="*")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if a.action=="render":
        render(a.root,a.views,a.quick)
    else:
        {"build":build,"verify":verify}[a.action](a.root,source_data(a.root))
