"""Build, render and re-open the integrated elevation revision in Blender."""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/"格兰堂高精度白模"
sys.path.insert(0,str(PREVIOUS))
import grant_blender as base


BLEND="格兰堂333栋_立面接地与船模修订.blend"
SHIP_SCENE="08 中山大学极地号 · 船模详视"
OLD_BLEND="格兰堂333栋_内外高精度白模.blend"
BASELINE_VIEW="B0_修订前西南墙脚"


def corner_camera(scene,data,label):
    a=data["site"]["width"]/2
    f1=data["site"]["floors"][0]
    return base.make_camera(scene,base.scene_basis(data),label,(-a-5.2,-6.55,f1+1.88),(-a+.58,.54,f1+.62),
                            (1300,850),4.1)


def add_views(data):
    outfile=HERE/"相机与渲染.json"
    views=json.loads(outfile.read_text(encoding="utf-8"))
    scene=bpy.data.scenes[base.OUTSIDE]
    walk=bpy.data.scenes[base.WALK]
    basis=base.scene_basis(data)
    a=data["site"]["width"]/2
    d=data["site"]["depth"]
    f1,f2,_,_=data["site"]["floors"]
    z=f2+4.65

    def remember(camera,owner):
        views[camera.name]={"scene":owner.name,"camera":camera.name,"size":list(camera["resolution"])}

    for key,x,y,major in (("A1_南立面",0,-55,True),("A2_东立面",a+44,d*.5,False),
                          ("A3_北立面",0,d+55,True),("A4_西立面",-a-44,d*.5,False)):
        eye_z=z if major else z+1.24
        camera=base.make_camera(scene,basis,key,(x,y,eye_z),(0,d*.5,eye_z),
                                (1540,920) if major else (1250,940),44.8 if major else 33.1)
        remember(camera,scene)
    remember(corner_camera(scene,data,"B1_修订后西南墙脚"),scene)
    remember(base.make_camera(scene,basis,"B2_北台阶与土面",(7.3,d+10.7,f1+4.96),(.42,d+1.8,f2+.01),
                              (1360,890),11.4),scene)

    ship_scene=bpy.data.scenes.new(SHIP_SCENE)
    base.scene_settings(ship_scene,data)
    ship=data["elevation_revision"]["ship"]
    sx,sy,floor=ship["exhibit_origin_local_m"]
    for ob in scene.objects:
        if ob.get("room_id")==ship["room_id"] and any(token in ob.get("stable_id","") for token in ("实物比例陈列几何","船体两座托架")):
            ship_scene.collection.objects.link(ob)
            ob["reference_source_ids"]="GH-SH01; GH-SH02; GH-SH03; GH-SH04"
    base.studio_pad(ship_scene,basis,floor-.003,bpy.data.materials["background"])
    base.illuminator(ship_scene.collection,basis,"船模检视顶光","AREA",(1.1,sy-3.,floor+5.5),(0.,sy,floor+1.2),470,3.9)
    base.illuminator(ship_scene.collection,basis,"艉设备背光","AREA",(-3.68,sy+2.1,floor+3.98),(0.,sy,floor+1.4),328,2.48)
    front=base.make_camera(ship_scene,basis,"C1_极地号船桥和船艏",(3.44,sy+4.87,floor+3.14),(.13,sy,floor+1.14),
                           (1510,1000),3.99)
    back=base.make_camera(ship_scene,basis,"C2_极地号艉部和A架",(-3.48,sy-4.27,floor+3.41),(-.09,sy,floor+1.129),
                          (1510,1000),4.03)
    base.select_camera(ship_scene,front)
    remember(front,ship_scene)
    remember(back,ship_scene)
    remember(base.make_camera(walk,basis,"C3_四楼科考展品",(3.22,6.78,floor+1.64),(.10,sy,floor+1.20),
                              (1320,870),lens=21),walk)
    for name,key in (("North","北面依据 GH-F02、GH-F03。后门台阶数为显示设计"),
                     ("East","东面依据见 GH-F04。遮挡段使用推定窗列"),
                     ("West","西面依据见 GH-F05、GH-F06。遮挡段使用推定窗列")):
        bpy.data.collections["Exterior / "+name]["evidence_summary"]=key
    bpy.context.window.scene=scene
    base.write(outfile,views)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/BLEND),compress=True)


def create(data):
    base.BLEND=BLEND
    base.build(HERE,data)
    add_views(data)


def support_verification(payload):
    base.BLEND=BLEND
    base.verify(HERE,payload)
    backup=json.loads((HERE/"几何与动线回读.json").read_text(encoding="utf-8"))
    scene=bpy.data.scenes[base.OUTSIDE]
    found={o["stable_id"]:o for o in scene.objects if o.get("stable_id")}
    revised=payload["elevation_revision"]
    ground=base.mesh_tree(found.values(),lambda o:"局部挖填与接地过渡" in o["stable_id"])
    toe=base.mesh_tree(found.values(),lambda o:"连续石质台基" in o["stable_id"] and o.data.materials[0].name=="stone")
    basis=base.scene_basis(payload)
    matrix=basis.to_3x3()
    bounds=revised["grade"]["boundary"]
    xx,yy=zip(*bounds)
    x0,x1,y0,y1=min(xx),max(xx),min(yy),max(yy)
    offsets=[]
    for x,y,z in revised["grade"]["contact_samples"]:
        _,nx,ny=min((abs(x-x0),-1.,0.),(abs(x-x1),1.,0.),(abs(y-y0),0.,-1.),(abs(y-y1),0.,1.))
        p=basis@Vector((x+nx*.035,y+ny*.035,z+.55))
        on_ground=ground.ray_cast(p,Vector((0,0,-1)),1.1)[0]
        if on_ground is None:
            raise ValueError(f"墙脚外侧没有地面 {(x,y,z)}")
        p.z=on_ground.z-.013
        contact=toe.ray_cast(p,matrix@Vector((-nx,-ny,0.)),.17)[0]
        if contact is None:
            raise ValueError(f"台基外缘与地面没有实接 {x,y,p.z}")
        offsets.append((on_ground.z-z,(p-contact).length-.035))
    if max(abs(h) for h,g in offsets)>.05 or max(abs(g) for h,g in offsets)>.002:
        raise ValueError("墙脚与地面读回结果超出允许误差")

    ship=revised["ship"]
    sx,sy,sz=ship["exhibit_origin_local_m"]
    hull=base.mesh_tree(found.values(),lambda o:ship["room_id"] in o["stable_id"] and "实物比例陈列几何" in o["stable_id"]
                        and o.data.materials[0].name=="sculpture")
    stands=base.mesh_tree(found.values(),lambda o:"船体两座托架" in o["stable_id"])
    overlap=[]
    for st in ship["cradles"]:
        a=basis@Vector((sx+st["x_m"],sy,sz+ship["plinth_top_from_floor_m"]+.035))
        b=basis@Vector((sx+st["x_m"],sy,sz+1.13))
        h=hull.ray_cast(a,Vector((0,0,1)),.38)[0]
        s=stands.ray_cast(b,Vector((0,0,-1)),.47)[0]
        if h is None or s is None or not(.001<s.z-h.z<.024):
            raise ValueError("船体和托架未正确接触")
        overlap.append(s.z-h.z)
    verify={"passed":True,"blender_core":backup,"wall_to_ground_points":len(offsets),
            "max_sampled_grade_height_difference_m":max(abs(h) for h,g in offsets),
            "max_sampled_horizontal_ground_to_footing_deviation_m":max(abs(g) for h,g in offsets),
            "ship_saddles_mesh_contact_overlap_m":overlap,"bust_reopens":base.PORTRAIT in bpy.data.scenes,
            "display_cut_m3":revised["grade"]["negative_cut_m3"],"display_fill_m3":revised["grade"]["positive_fill_m3"]}
    base.write(HERE/"本轮Blender复核.json",verify)
    print(json.dumps(verify,ensure_ascii=False))


def technical(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    style=scene.display.shading
    style.light="STUDIO"
    style.studio_light="outdoor.sl"
    style.color_type="MATERIAL"
    style.show_specular_highlight=False
    style.show_shadows=True
    style.show_cavity=True
    style.cavity_type="BOTH"
    style.background_type="WORLD"
    scene.world.color=(.73,.75,.735)


def render(data,keys):
    bpy.ops.wm.open_mainfile(filepath=str(HERE/BLEND),load_ui=False)
    views=json.loads((HERE/"相机与渲染.json").read_text(encoding="utf-8"))
    chosen=keys or [key for key in views if key.startswith(("A","B","C"))]
    target=HERE/"修订视图"
    target.mkdir(exist_ok=True)
    for key in chosen:
        signature=views[key]
        scene=bpy.data.scenes[signature["scene"]]
        bpy.context.window.scene=scene
        base.select_camera(scene,bpy.data.objects[signature["camera"]])
        if key.startswith(("A","B")):
            technical(scene)
        else:
            scene.cycles.samples=12 if key.startswith("C3") else 18
            scene.cycles.adaptive_threshold=.112
            scene.render.resolution_percentage=80 if key.startswith("C3") else 88
        scene.render.filepath=str(target/(key+".png"))
        bpy.ops.render.render(write_still=True,scene=scene.name)


def baseline(data):
    path=PREVIOUS/OLD_BLEND
    if path.is_file():
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    else:
        import tempfile
        root=Path(tempfile.gettempdir()).resolve()
        with tempfile.TemporaryDirectory(dir=root,prefix="gh-old-view-") as directory:
            temp=Path(directory).resolve()
            if temp.parent!=root:
                raise ValueError("旧场景回放目录超出临时目录")
            base.build(temp,base.source_data(PREVIOUS))
    scene=bpy.data.scenes[base.OUTSIDE]
    bpy.context.window.scene=scene
    base.select_camera(scene,corner_camera(scene,data,BASELINE_VIEW))
    technical(scene)
    dst=HERE/"修订视图"
    dst.mkdir(exist_ok=True)
    scene.render.filepath=str(dst/(BASELINE_VIEW+".png"))
    bpy.ops.render.render(write_still=True,scene=scene.name)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","verify","render","baseline"))
    parser.add_argument("--views",nargs="*")
    arg=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    payload=base.source_data(HERE)
    if arg.action=="render":
        render(payload,arg.views)
    else:
        {"build":create,"verify":support_verification,"baseline":baseline}[arg.action](payload)
