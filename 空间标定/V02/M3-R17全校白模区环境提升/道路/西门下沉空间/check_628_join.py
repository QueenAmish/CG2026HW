"""Integrate the full derived 628 building with the signed local West Gate site."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from repair_628 import DRIVE, LANDING_ID, OUT, VERGE, VISIBLE_GROUPS, candidates, floor_probes, object_state
from west_common import HERE, PLAN, WORK, read, sha, write
from west17 import GROUP, STAIR, TARGET, find, identifier, matrix_of, review
from west_views import framing


FUSED=WORK/"628净空与签名西门场地联测.blend"
REPORT=HERE/"628本体与公共地表追加联测.json"


def effective_ids(scene):
    r={}
    for o in scene.objects:
        if o.type=="MESH" and not o.hide_render:
            r.setdefault(identifier(o),[]).append(o)
    return r


def near_camera(scene):
    eye,focus,lens=framing()["南门洞临阈近看"]
    eye=Vector(eye)
    orient=(Vector(focus)-eye).to_track_quat("-Z","Y")
    origin,axis=matrix_of(read(PLAN))
    deps=bpy.context.evaluated_depsgraph_get()
    rows=[]
    for y in (46,79,107,138,162,192,217,246,276):
        for x in (249,310,410,502,565):
            p=((x/820.-.5)*36./lens,(.5-y/515.)*36./lens*(515./820.),-1.)
            hit=scene.ray_cast(deps,eye,(orient@Vector(p)).normalized(),distance=17.)
            if hit[0]:
                pos=np.asarray(hit[1],dtype=float)
                uv=(pos[:2]-origin)@axis.T
                rows.append({"pixel":[x,y],"first_mesh":identifier(hit[4]),"actual_uv_m":uv.tolist(),"height_m":float(pos[2])})
    return rows


def install(scene):
    before=object_state(find(scene,TARGET))
    sight_before=near_camera(scene)
    original=scene.collection.children.get("000102 · 单栋核对选件")
    if original is None or scene.collection.children.get(GROUP) is None:
        raise ValueError("628 联测仅面向已签名的西门小场景")
    for obj in list(original.objects):
        original.objects.unlink(obj)
    bpy.data.collections.remove(original)
    with bpy.data.libraries.load(str(OUT),link=False) as (incoming,result):
        missing=set(VISIBLE_GROUPS)-set(incoming.collections)
        if missing:
            raise ValueError(f"628 派生材质库缺少原集合命名 {sorted(missing)}")
        result.collections=list(VISIBLE_GROUPS)
    for group in result.collections:
        scene.collection.children.link(group)
    scene.view_layers[0].update()
    installed=effective_ids(scene)
    for key in (DRIVE,VERGE,STAIR,LANDING_ID,TARGET):
        if len(installed.get(key,[]))!=1:
            raise ValueError(f"628 联测活动组件数量异常 {key}")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(FUSED),compress=True)
    write(REPORT,{"source_building_sha256":sha(OUT),"joined_sha256":sha(FUSED),"target_ground_before":before,"before_view_rays":sight_before})


def verify(scene):
    report=read(REPORT)
    _,by=candidates(scene)
    floor=floor_probes(by)
    sight=near_camera(scene)
    floor_fail=sum(x["conflicting_support"] for x in floor)
    obstruction=sum(x["first_mesh"] in (DRIVE,VERGE) for x in sight)
    site=review(scene)
    terrain=object_state(find(scene,TARGET))==report["target_ground_before"]
    before=report["before_view_rays"]
    original_obstruction=sum(x["first_mesh"] in (DRIVE,VERGE) for x in before)
    visible_new_steps=sum(x["first_mesh"]==STAIR for x in sight)
    image_checks={"cards":len(sight),"before_inferred_obstructions":original_obstruction,"after_inferred_obstructions":obstruction,
                  "visible_stair_hits":visible_new_steps,"rays":sight}
    report.update({"checked_case_probes":len(floor),"remaining_stair_interferences":floor_fail,"visible_walkway":image_checks,
                  "surface_passed":site["passed"],"surrounding_public_object_matches":terrain,"remaining_links":len(bpy.data.libraries),
                  "passed":floor_fail==0 and obstruction==0 and original_obstruction>0 and visible_new_steps>0 and site["passed"] and terrain and not bpy.data.libraries})
    write(REPORT,report)
    print("628 joint test",{k:v for k,v in report.items() if k not in {"visible_walkway","before_view_rays"}},
          {k:v for k,v in image_checks.items() if k!="rays"},flush=True)
    if not report["passed"]:
        raise ValueError("628 建筑本体与签名场地的联测不通过")


if __name__=="__main__":
    {"install":install,"verify":verify}[sys.argv[-1]](bpy.context.scene)
