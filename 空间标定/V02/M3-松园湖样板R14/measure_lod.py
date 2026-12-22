"""Directly count evaluated instances at fixed cameras, including terrain shared colour."""
from collections import Counter
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r14 import FINAL,REPORTS,digest,read,write
from turf_detail_r14 import MODE,VIEW_RANGE


def evaluate(scene,value):
    scene[MODE]=value
    scene.update_tag()
    scene.frame_set(1)
    bpy.context.view_layer.update()
    tris={}
    count=Counter()
    detail=Counter()
    leaves=Counter()
    deps=bpy.context.evaluated_depsgraph_get()
    for item in deps.object_instances:
        if not item.is_instance:
            continue
        data=item.object.data
        if not data or "r14_detail" not in data:
            continue
        level=str(data["r14_detail"])
        if data.name not in tris:
            data.calc_loop_triangles()
            tris[data.name]=len(data.loop_triangles)
        count[level]+=1
        detail[level]+=tris[data.name]
        leaves[level]+=int(data["blades"])
    return {"instances":dict(count),"triangles":dict(detail),"blades":dict(leaves),
            "total_triangles":sum(detail.values()),"total":sum(count.values())}


def run():
    bpy.ops.wm.open_mainfile(filepath=str(FINAL),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert scene[MODE]==0 and 0 < scene[VIEW_RANGE] < 100
    record=read(REPORTS/"装配记录.json")
    stamp=digest(FINAL)
    assert stamp==record["scene_hash"]
    # Enlarge the interface range for a headless evaluation of all active patch instances.
    scene[VIEW_RANGE]=520.
    expected=sum(x["points"] for x in record["stages"]["grass_detail"]["fields"].values())
    checks={}
    for n in ("45","80","89"):
        scene.camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(n+"_"))
        a=evaluate(scene,0)
        b=evaluate(scene,1)
        assert a["total"]==b["total"]==expected, (n,a,b,expected)
        assert a["instances"].get("2",0)>1000 and b["instances"]=={"0":expected}
        assert a["total_triangles"]/b["total_triangles"]<.32
        reduction=1-a["total_triangles"]/b["total_triangles"]
        checks[n]={"camera":scene.camera.name,"adaptive":a,"full":b,"triangle_reduction_fraction":reduction}
        print("LOD readback",n,a["instances"],b["total_triangles"],a["total_triangles"],round(reduction,4),flush=True)
    scene.camera=bpy.data.objects["45_湖东林径低视角"]
    scene[VIEW_RANGE]=44.
    pruned=evaluate(scene,0)
    assert 0<pruned["total"]<expected
    print("LOD viewport",pruned["total"],flush=True)
    write(REPORTS/"植被分级实际回读.json",{"scene":stamp,"viewport_radius_held_for_full_evaluation_m":520.,
          "viewers":checks,"normal_44m_viewport":pruned})


if __name__=="__main__":
    run()
