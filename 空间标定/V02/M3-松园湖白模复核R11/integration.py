"""Rebuild the Songyuan Lake R11 check scene from the signed local R10 master."""
import json,sys,hashlib,argparse
from pathlib import Path
from collections import Counter
from mathutils import Vector
import bpy
ROOT=Path(__file__).resolve().parent
for name in ("道路","北广场","本体","松涛园交通","善思堂","树草","灯光","湖岸","道路复核","铺石","西侧邻接"):
    sys.path.insert(0,str(ROOT/name))
PARENT=ROOT.parent/"M3-松园湖精修R10"/"松园湖_实景样板R10.blend"
TARGET=ROOT/"松园湖_建筑与场地复核R11.blend"
SHA="974ec07cb1ea08c6929f386b9a2b139435dee206d21b3864cfefe44de50339c7"
def digest(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def read(p):return json.loads(p.read_text(encoding="utf8"))
def write(p,d):p.write_text(json.dumps(d,indent=1,ensure_ascii=False,allow_nan=False,default=lambda a:a.item()),encoding="utf8")
def camera_setup(scene):
    poses=[
        ("25_南弧实景向仰望",[418.65,297.14,14.87],[402.79,303.30,19.42],21.25),
        ("26_北上空屋顶",[399.3,435.11,99.70],[402.36,333.98,24.9],35.0),
        ("27_松涛园西转角",[323.,318.7,29.88],[362.8,324.5,24.54],39.0),
        ("28_新体育馆前场",[469.50,393.5,57.63],[406.6,385.3,12.4],27.0),
        ("29_两馆间步行",[413.72,391.0,11.72],[404.,363.7,20.8],21.6),
        ("30_绿瓦檐口近看",[410.0,299.11,17.01],[403.85,301.96,17.97],29.4),
        ("31_天窗泛水",[394.4,348.8,40.81],[405.1,335.4,33.29],27.3),
        ("32_善思堂东翼屋面",[291.,402.,57.],[224.,372.,24.],34.),
        ("33_北门前场向体育馆",[395.90,370.7,14.99],[419.35,410.53,18.66],26.),
        ("34_样板与邻接全景",[407.,39.,354.],[320.,381.,12.],48.,419.),
        ("35_善思堂与松园路交接",[191.1,311.46,21.55],[217.85,334.75,11.36],25.),
        ("36_南弧行人视线",[389.33,297.62,14.60],[405.86,302.15,19.92],21.0),
        ("37_南翼屋面俯视",[371.11,258.41,63.25],[399.,323.,25.],27.),
        ("38_北门拱肩正面",[401.0,397.3,15.95],[401.86,366.35,16.63],29.5),
        ("39_北拱与雨棚仰视",[411.72,374.74,14.02],[403.6,368.1,16.86],29.0),
        ("40_廊内回看柱顶",[402.94,366.323,15.05],[410.94,367.55,16.69],22.0),
        ("41_南侧弧廊对读",[423.65,293.12,15.42],[404.01,302.06,19.88],21.),
        ("42_松园路西入口",[173.6,321.69,13.36],[207.,317.18,11.2],30.),
        ("43_松园路西续铺低视角",[196.4,320.5,12.76875],[210.5,317.83,11.69163],34.),
        ("44_松园路东接缝低视角",[325.14,299.,17.44189],[337.07,298.78,16.57235],31.),
        ("45_湖东林径低视角",[315.56,352.38,10.25694],[310.1,364.48,9.17786],26.),
        ("46_临水石脚",[289.5,369.9,11.45],[302.0,362.2,8.97],32.),
        ("47_北岸回折",[280.4,378.9,17.2],[257.9,392.5,8.97],31.),
        ("48_亭西软岸",[273.7,348.3,12.35],[284.2,338.,8.96],31.),
        ("49_西夹道横道",[357.,449.,13.4],[369.,452.5,8.6],30.),
        ("50_东球场过街口",[483.,388.5,13.25],[477.,400.2,8.45],29.),
        ("51_松涛园草坡低沿",[424.6,294.20,14.45],[399.2,296.7,14.67],23.0),
        ("52_松涛园正门全景",[409.30,399.5,17.43],[401.9,363.6,22.48],25.),
        ("53_北广场全貌",[407.0,380.3,114.8],[407.,380.6,10.],28.,128.),
        ("54_松涛园东西路俯看",[435.08,251.49,54.4],[393.4,310.65,16.88],26.),
        ("55_湖岸全段",[291.6,325.4,66.0],[275.4,365.7,8.61],26.0),
        ("56_北拱中柱两侧",[402.,382.8,14.23],[402.,367.5,16.82],17.5),
        ("57_斜看四层扶梯",[411.55,325.26,26.92],[390.5,334.25,22.5],25.0),
        ("58_五楼梯段",[438.5,335.72,27.07],[438.5,342.26,27.66],19.),
        ("59_湖东与校友之家",[295.3,361.,16.87],[330.5,370.8,10.1],32.),
        ("60_善衡堂西门",[145.7,360.8,13.1],[164.75,360.30,17.8],22.5),
        ("61_两楼组团与西段",[225.4,302.5,46.8],[181.,354.2,14.2],29.4),
        ("62_北广场步行中轴",[397.27,385.85,11.87],[402.,364.4,17.59],23.5),
        ("63_松园路与湖岸相接",[287.56,289.00,29.55],[281.60,325.21,10.38],30.1),
        ("64_松园湖全域正射",[318.,381.,480.],[318.,381.,10.],47.,414.),
    ]
    group=bpy.data.collections.new("R11 · 片区复核机位")
    scene.collection.children.link(group)
    for name,p,t,f,*extra in poses:
        c=bpy.data.cameras.new(name)
        c.lens=f
        c.sensor_width=36.
        c.clip_start=.05
        c.clip_end=1850
        if extra:c.type="ORTHO";c.ortho_scale=extra[0]
        obj=bpy.data.objects.new(name,c)
        group.objects.link(obj)
        obj.location=p
        obj.rotation_euler=(Vector(t)-Vector(p)).to_track_quat("-Z","Y").to_euler()
    return poses


def gym_context(scene):
    """Reuse only compatible physical finishes for the visibly adjacent 369 exterior."""
    from songtao_shell import map_uv
    gym=[o for o in scene.objects if o.type=="MESH" and o.get("part_id","").endswith("000277")]
    counts=Counter()
    base={o.get("component_id"):o for o in scene.objects if o.type=="MESH" and o.get("part_id","").endswith("000278")}
    def mat(component,j=0):return base[component].material_slots[j].material
    def coated(name,tone,rough,metal):
        v=bpy.data.materials.new(name)
        v.use_nodes=True
        v.diffuse_color=(*tone,1.)
        bs=v.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value=(*tone,1.)
        bs.inputs["Metallic"].default_value=metal
        bs.inputs["Roughness"].default_value=rough
        return v
    painted=coated("369 · 墨绿坡屋面",(.029,.110,.093),.47,.32)
    ribs=coated("369 · 涂层锁缝",(.063,.18,.161),.41,.35)
    panes=coated("369 · 远景烟灰玻璃",(.027,.055,.065),.15,.42)
    white=mat("south-walls")
    red=mat("south-walls",1)
    trim=mat("atrium-skylight-grid")
    mullion=mat("fifth-south-frames")
    metal=mat("fifth-south-frames",1)
    finish={"roof":painted,"seam":ribs,"glass":panes,"wall":red,"trim":trim,"recess":mat("south-details"),
            "plinth":white,"metal":metal,"frame":mullion,"structure":trim,"paver":mat("south-steps"),
            "floor":mat("south-steps"),"wall_inside":white,"screen":mullion,"site":white,"road":mat("south-steps")}
    for o in gym:
        for slot in o.material_slots:
            if not slot.material:continue
            key=slot.material.name.removeprefix("GYM369_").split(".")[0]
            if key not in finish:continue
            slot.link="OBJECT"
            slot.material=finish[key]
            counts[key]+=1
        if len(o.data.polygons):map_uv(o)
        o["context_only"]="建模范围外的原 R09 建筑外壳，色彩按 2024 同址航拍推定"
    return {"geometry":"R09 existing exterior","count":len(gym),"material_slots":dict(counts)}

def build(full):
    if digest(PARENT)!=SHA:raise ValueError("基线文件发生变化")
    bpy.ops.wm.open_mainfile(filepath=str(PARENT),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene["edition"]="R11"
    scene["source_R10_sha256"]=SHA
    scene["geo_display_status"]="R11 display edits in V01, inferred unless photographed"
    scene.name="松园湖 · 松涛园 / 369 入口 / 善思堂 / 同舟轩"
    record={"baseline":SHA,"steps":{},"cameras":camera_setup(scene)}
    def apply(name):
        mod=__import__(name)
        print("APPLY",name,flush=True)
        bpy.context.view_layer.update()
        report=mod.apply(scene)
        record["steps"][name]=report
        bpy.context.view_layer.update()
    for stage in ("songtao_shell","hall_repair","road_repair","plaza_repair","vertical_repair"):
        apply(stage)
    if full:
        check=read(ROOT/"复核/素模实体验收.json")
        if not check["passed"] or check["sha256"]!=read(ROOT/"工作/白模检查.json")["sha256"]:
            raise RuntimeError("白模预审需由同一冻结版本通过")
        record["preflight_scene"]=check["sha256"]
        record["steps"]["gym_context"]=gym_context(scene)
        apply("planting")
        apply("street_detail")
        apply("paving_finish")
        apply("shore_refine")
        apply("gym_edges")
        if "--trial" not in sys.argv:apply("west_context")
        # Within a daylit scene use an occupancy example in the deepest zones only.
        # Exterior sources still have a hard 0.0 daylight multiplier.
        import lighting_control as light
        for key,value in {"359-atrium":.78,"359-L1":.56,"371-foyer":.25,"386-M203":.72}.items():
            name,previous=light.GROUPS[key]
            light.GROUPS[key]=(name,(value,previous[1],previous[2]))
        apply("lighting_control")
        scene.camera=bpy.data.objects["34_样板与邻接全景"]
        scene["R11_review"]="首轮检查可从 38/39 北门、41 南弧、44/45 铺石、46/47 湖岸和 06 西廊开始"
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=="VIEW_3D":
                    area.spaces.active.region_3d.view_perspective="CAMERA"
                    area.spaces.active.region_3d.view_camera_zoom=3.
    scene.frame_set(1)
    bpy.context.view_layer.update()
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    path=TARGET if full else ROOT/"工作/白模检查.blend"
    if "--trial" in sys.argv:path=ROOT/"工作/试装配.blend"
    for image in bpy.data.images:
        if image.type=="IMAGE" and image.source=="FILE" and not image.packed_file and image.has_data:
            image.pack()
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    record["sha256"]=digest(path)
    record["counts"]=dict(Counter(o.type for o in scene.objects))
    record["decision"]="review_candidate" if full else "structural_preflight"
    log=ROOT/"复核/集成记录.json" if full else ROOT/"工作/白模检查.json"
    if "--trial" in sys.argv:log=ROOT/"工作/试装配.json"
    write(log,record)
    print("READY",path,record["sha256"],flush=True)

if __name__=="__main__":
    build("--full" in sys.argv)
