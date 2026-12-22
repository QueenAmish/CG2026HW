from pathlib import Path
from collections import Counter
import gzip
import hashlib
import json
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from geometry_415 import Builder
from exterior_415 import facade
from interior_415 import add_building_interior
from site_415 import grade_and_site


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def setup_routes(b,levels):
    z=levels[0]
    def ground(points):
        return [(x,y,b.site_floor(x,y)) for x,y in points]
    north=ground([(47.33,36.75),(47.33,30.55),(42.34,28.34),(42.34,19.52),
                  (43.39,16.10),(47.315,13.06)])
    entry=north+b.site_paths["N"]+[(47.315,8.08,z),(47.315,5.46,z),(47.315,0.10,z)]
    west=[(43.0,3.95,z),(34.7,3.95,z),(24.7,3.95,z),(10.05,3.95,z),
          (6.30,3.95,z),(6.30,0,z)]
    b.route("YUANNAN-NORTH-LOBBY-L1","L1",entry)
    b.route("L1-HALL-TIERED-AISLE","L1",entry+west[:-2]+[(10.02,3.94,z),(10.02,2.22,z),(10.86,2.22,z)]+[
                (11.10+(i+.50)*.92,2.22,z+(i+1)*.11) for i in range(12)],.15)
    for side in ("west","east"):
        path = (entry+west[:]) if side=="west" else entry+[(57.1,0,z),(72.3,0,z),(87.41,0,z)]
        for i,zt in enumerate(levels[1:]):
            tail = b.stair_points[side,i]
            path=path+tail
            if i==0:
                goal=(29.3,0,zt) if side=="west" else (64.0,0,zt)
            elif i==1:
                goal=(31.0,0,zt) if side=="west" else (68.7,0,zt)
            else:
                goal=(33.0,0,zt) if side=="west" else (47.1,0,zt)
            b.route(f"NORTH-{side.upper()}-STAIR-L{i+2}",f"L{i+2}",path+[goal],.17)
    south=[(47.25,0.075,z),(47.25,-5.22,z),(47.28,-8.12,z)]
    south+=list(reversed(b.site_paths["S"]))+ground([
        (47.34,-14.1),(47.34,-17.5),(46.7,-21.5),(43.12,-23.25),
        (36.92,-23.39),(32.36,-24.45),(30.4,-26.56),(30.07,-28.60),
    ])
    b.route("L1-SOUTH-CAMPUS-WALK-TOWARD-408","L1",south,.19)
    west_landing=ground([(-8.19,-5.8),(-5.46,-5.8),(-5.46,3.48),(-3.43,5.93),(-1.52,5.89)])
    west_local=west_landing+b.site_paths["W"]+[
        (-1.52,-1.59,z),(-1.52,-5.52,z),(-1.04,-6.36,z),(.68,-6.36,z),
        (6.09,-6.36,z),(6.09,-3.07,z),(6.30,-2.7,z),(6.30,0,z)]
    b.route("L1-WEST-SIDE-WALK-AND-STAIR","L1",west_local,.15)
    east_path=ground([(104.4,-.27)])
    east_path += [(98.41+(i+.50)*.49,-.27,15.46+.141*(i+1)) for i in reversed(range(10))]
    east_path += ground([(98.401,-.27)])
    east_path += b.site_paths["E"]
    east_path += [(96.98,-.26,z),(94.35,-.25,z),(93.74,0,z),(91.20,0,z),(88.05,0,z),(87.37,0,z)]
    b.route("L1-EAST-GARDEN-VESTIBULE","L1",east_path,.15)
    # The north end seats and the 417 doorway are inspected on three-dimensional mesh.
    last=b.stair_points["west",2]
    b.route("L4-WEST-STAIR-TO-417","L4",last+[(23.1,0,levels[3]),(35.17,0,levels[3]),
               (35.17,1.80,levels[3]),(35.17,2.46,levels[3])],.15)


def source_conflict_text(out):
    path=out/"资料与建模依据.md"
    txt=path.read_text(encoding="utf-8")
    add="\n## 规划总图层数标注\n\n2022 年生命科学楼群批后总图将既有楼背景在旧生物楼附近印为 6 层。该记号的所指范围、建筑分段及成图时点未从公开附件明确。图则四面、2024 正面和航拍同一 415 建筑均见四层，2018 年校方停电分配逐层列 1、2、3、4 层，校方无线网和 2025 年博雅学院地点也支持四层。模型的四层仅依 415 同址可定位事实。 [2022 批后总图](https://ghzyj.gz.gov.cn/attachment/7/7204/7204772/8689540.jpg) · [2018 校方楼层记录](https://lifesciences.sysu.edu.cn/zh-hans/article/2828) · [2024 修后正面](https://lifesciences.sysu.edu.cn/sites/default/files/inline-images/306.png)\n"
    if "## 规划总图层数标注" not in txt:
        path.write_text(txt.rstrip()+"\n"+add,encoding="utf-8")
    filepath=out/"evidence.json"
    evidence=read_json(filepath)
    evidence["stage"]="saved_preview_for_independent_review"
    if "S415-2022-CONFLICT" not in {x["id"] for x in evidence["records"]}:
        evidence["records"].append({
             "id":"S415-2022-CONFLICT","title":"2022 年生命科学楼群批后总图既有楼背景注记",
             "relationship":"旧生物楼处附近旧总图印6层；范围及成图时点未知，现状用同址四套证据明确的四层",
             "url":"https://ghzyj.gz.gov.cn/attachment/7/7204/7204772/8689540.jpg",
             "rights":"public_reference_only","local_evidence":[],
             "locators":["地块外旧生物楼附近的既有建构筑物标注",
                         "四层实景和用层参照S415-HZ、S415-NORTH、S415-BUILDING-USES",
                         "https://lifesciences.sysu.edu.cn/zh-hans/article/2828"],
        })
    filepath.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def build():
    campus=read_json(ROOT/"campus_input.json")
    plan=read_json(ROOT/"开工图坐标.json")
    for name,digest in plan["input_hash_sha256"].items():
        actual=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
        if actual!=digest:
            raise ValueError(f"Frozen input checksum changed: {name}")
    builder=Builder(campus,plan)
    levels=[z["floor_z_m"] for z in plan["levels"]]
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as source:
        terrain=json.load(source)
    facade(builder,levels)
    add_building_interior(builder,levels)
    grade_and_site(builder,terrain,levels[0])
    setup_routes(builder,levels)
    builder.scene.view_settings.view_transform="Standard"
    builder.scene.render.engine="BLENDER_WORKBENCH"
    builder.scene.render.image_settings.file_format="PNG"
    builder.scene.display.shading.light="STUDIO"
    builder.scene.display.shading.show_cavity=True
    for s in bpy.data.screens:
        for a in s.areas:
            for space in a.spaces:
                if space.type=="VIEW_3D":
                    space.region_3d.view_location=Vector(builder.xyz((47.3,0,23.4)))
                    space.region_3d.view_distance=110.0
                    viewing=Vector((-.7,-.95,-.65))
                    space.region_3d.view_rotation=viewing.to_track_quat('-Z','Y')
    source_conflict_text(ROOT)
    manifest={
        **{k:campus[k] for k in ["part_id","entity_id","geometry_revision"]},
        "alias":"415栋旧生物楼",
        "design_variant":plan["design_variant"],
        "scene":builder.scene.name,"collection":builder.root.name,"levels":plan["levels"],
        "rooms":builder.rooms,"room_gates":builder.room_gates,"control_points":builder.controls,"paths":builder.paths,
        "site_contacts":builder.contacts,"sample_site":builder.stats,
    }
    (ROOT/"model.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    print(json.dumps({"built":True,"roles":dict(Counter(o["role"] for o in builder.parts.values())),
                      "rooms":len(builder.rooms),"paths":len(builder.paths),"site":builder.stats},ensure_ascii=False))


if __name__=="__main__":
    build()
