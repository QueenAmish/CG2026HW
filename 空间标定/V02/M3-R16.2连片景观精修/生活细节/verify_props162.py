"""Small support extraction, independent reopening and close-up asset inspection."""

import argparse
import json
import sys
from hashlib import file_digest
from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

import props162 as props
from calibrate162 import BASE, NORTH_WHITE, ROOT, append_meshes, read_json
from prop_assets162 import make, yaw
from prop_mesh162 import Mesh


WORK = HERE / "工作"
BASE_WHITE = BASE.with_name("北湖西侧岭南学院_西廊白模R16.1.blend")
SCOPES = ("indoor", "north", "alumni", "gym", "rack")
GROUPS = {"north": "NORTH/", "alumni": "SONGYUAN/371/", "gym": "SONGYUAN/GYM/", "rack": "LINGNAN/583/EAST-VERGE/"}


def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle,"sha256").hexdigest()


def json_file(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def scope_rows(scope):
    src = props.rows()
    if scope=="indoor":
        return [p for p in src if p["support_type"]!="outdoor_ground"]
    return [p for p in src if p["id"].startswith(GROUPS[scope])]


def fixture(scope, records):
    db = json.loads(read_json(ROOT / "工作" / "全景索引.json"))
    if scope=='rack':
        keepers = {"R16/WALK/STONE","R16/WALK/BRICK"}
        base = BASE_WHITE
    elif scope=='gym':
        keepers = {"369-south-square-pavers"}
        base = BASE
    else:
        keepers = {c for p in records for c in p["support"]}
        base = NORTH_WHITE if scope=='north' else BASE
    subset = [row for row in db if row["active"] and row["id"] in keepers and row.get("faces")]
    print(f"{scope}: appending {len(subset)} meshes from {base.name}",flush=True)
    append_meshes(base,subset)
    # Nearby tree survey anchors are copied as coordinates for the small fixture only.
    trees = json.loads(read_json(ROOT / "工作" / "乔木索引.json"))
    for tree in trees:
        x,y,z = tree["root"]
        if not any(p["support_type"]=="outdoor_ground" and abs(x-p["center_m"][0])<8.
                   and abs(y-p["center_m"][1])<8. for p in records):
            continue
        o=bpy.data.objects.new("样片树根 · "+tree["id"],None)
        o.location=(x,y,z)
        o["role"]="tree_root"
        o["component_id"]=tree["id"]
        if "dbh_m" in tree["profile"]:
            o["dbh_m"]=tree["profile"]["dbh_m"]
        bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    return base,[r["id"] for r in subset]


def save_fixture(scope):
    records = scope_rows(scope)
    base, owners = fixture(scope,records)
    scene = bpy.context.scene
    scene.name = "R162 生活细节独立样片 · " + scope
    summary = props.apply(scene,records)
    readback = props.review(scene,records)
    scene["source_blend"] = base.name
    scene["support_owners"] = ", ".join(owners)
    print(summary, readback["faults"],flush=True)
    json_file(WORK / f"{scope}_before_save.json", readback)
    bpy.context.preferences.filepaths.save_version = 0
    path = WORK / f"{scope}_fixture.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    if not readback["passed"]:
        raise SystemExit(2)


def reopen(scope):
    path = WORK / f"{scope}_fixture.blend"
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    report = props.review(scene,scope_rows(scope))
    report.update(test_file=path.name,test_sha256=digest(path),source_submesh=scene["source_blend"],
                  source_submesh_owners=scene["support_owners"],method="independent fixture reopen")
    json_file(HERE / f"回读_{scope}.json",report)
    print(f"{scope}: {report['triangle_contacts']} contacts, {report['max_abs_gap_m']:.5f} m",report['faults'],flush=True)
    if not report["passed"]:
        raise SystemExit(2)


def sample_object(scene, label, kind, center, head=0., **style):
    shape = make(dict(style, kind=kind))
    obj = shape.object(label)
    scene.collection.objects.link(obj)
    obj.location = center
    obj.rotation_euler = yaw(head).to_euler()
    return obj


def sample_box(scene, label, place, size, code):
    g=Mesh()
    g.box((0,0,0),size,code,.016)
    obj=g.object(label)
    scene.collection.objects.link(obj)
    obj.location=place
    return obj


def sample_camera(scene, key, coords, target, lens):
    data=bpy.data.cameras.new(key)
    cam=bpy.data.objects.new(key,data)
    scene.collection.objects.link(cam)
    cam.location=coords
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
    return cam


def light(scene, name, pos, focus, energy, size, color):
    info=bpy.data.lights.new(name,'AREA')
    ob=bpy.data.objects.new(name,info)
    scene.collection.objects.link(ob)
    info.energy=energy
    info.shape='DISK'
    info.size=size
    info.color=color
    ob.location=pos
    ob.rotation_euler=(Vector(focus)-ob.location).to_track_quat('-Z','Y').to_euler()


def visual(round_id):
    scene = bpy.context.scene
    scene.name = "生活细节近景抽验"
    if not scene.world:
        scene.world=bpy.data.worlds.new("漫射天空")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.48,.53,.61,1.)
    scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.31
    surface = sample_box(scene,"样片承托",(0.,0.,-.14),(22.,18.,.28),"granite")
    surface["purpose"]="material and detail inspection surface"
    pavers = Mesh()
    for i in range(22):
        for j in range(18):
            pavers.box((-5.+i*.47+(j%2)*.235,-3.8+j*.45,-.041),(.467,.444,.082),"granite",.002)
    paving = pavers.object("独立比照底板")
    scene.collection.objects.link(paving)
    sample_object(scene,"木与石长椅","bench",(-3.15,.14,0.),7.)
    sample_object(scene,"双分类桶","bin",(-3.10,.03,0.),-11.,color="brown").location.y=2.82
    sample_object(scene,"同舟轩小牌","marker",(-.67,2.52,0.),-2.)
    sample_object(scene,"黄铜木台说明","stand",(1.59,2.50,0.),-11.)
    sample_object(scene,"双轨停车架","rack",(-.35,-1.55,0.),0.)
    sample_object(scene,"试验单车甲","bicycle",(-.75,-1.01,0.),-90.,variant="diamond")
    sample_object(scene,"试验单车乙","bicycle",(.05,-1.01,0.),-90.,variant="step_through",stand_side=1.)
    sample_object(scene,"阅览周转车","cart",(2.10,.10,0.),-11.)
    sample_box(scene,"阅览桌试片",(3.78,-2.01,.743),(1.82,1.08,.058),"oak")
    for x in (3.04,4.52):
        sample_box(scene,"桌脚",(x,-2.01,.355),(.047,.80,.710),"black")
    sample_object(scene,"摊开阅读笔记","notebook",(3.29,-2.15,.771),-10.,cover="red")
    sample_object(scene,"编辑书摞","books",(3.79,-1.95,.771),12.)
    sample_object(scene,"关屏电脑","laptop",(4.26,-2.14,.771),-6.)
    sample_object(scene,"来访折页","brochure",(3.38,-1.61,.771),11.)
    sample_object(scene,"会议文件夹","portfolio",(4.21,-1.63,.771),-8.)
    sample_object(scene,"两讲堂讲台讲义","papers",(3.84,-2.34,.771),-18.)
    light(scene,"高处漫射日光",(-4.,-7.,9.),(0.,0.,0.),1250.,6.,(1.,.88,.75))
    light(scene,"高窗散射",(7.,-4.,7.),(0.,0.,0.),930.,7.,(.80,.89,1.))
    cam = [sample_camera(scene,"北门木石长凳",(-1.45,-2.02,1.45),(-3.15,.13,.41),58),
           sample_camera(scene,"分类桶及开口",(-1.54,-.56,1.55),(-2.95,2.55,.49),61),
           sample_camera(scene,"同舟轩牌面和支座",(.21,-.14,1.23),(-.67,2.52,.54),67),
           sample_camera(scene,"单车停放和轮组",(1.61,-3.22,1.33),(-.32,-1.12,.50),43),
           sample_camera(scene,"阅览桌同侧近景",(3.53,-3.50,1.48),(3.76,-2.04,.79),34),
           sample_camera(scene,"图书周转书车",(1.31,-1.35,1.21),(2.10,.10,.47),57)]
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.cycles.denoising_use_gpu=False
    scene.render.threads_mode='FIXED'
    scene.render.threads=3
    scene.render.resolution_x=670
    scene.render.resolution_y=435
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='AgX'
    dest=WORK / f"第{round_id}轮构件近景"
    dest.mkdir(exist_ok=True)
    for c in cam:
        scene.camera=c
        scene.render.filepath=str(dest / f"{c.name}.png")
        bpy.ops.render.render(write_still=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('step',choices=("build","reopen","visual"))
    p.add_argument('scope',nargs='?',choices=SCOPES)
    p.add_argument('--round',default=1,type=int)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    WORK.mkdir(exist_ok=True)
    if args.step in {"build","visual"}:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    if args.step=='visual':
        visual(args.round)
    elif args.step=='build':
        save_fixture(args.scope)
    else:
        reopen(args.scope)


if __name__=='__main__':
    main()
