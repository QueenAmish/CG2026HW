"""Read only the visible R03 stage surfaces and the stable world coordinates."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy


ROOT = Path(__file__).resolve().parent
R03 = ROOT.parent / "M3-园东湖岸实景03" / "园东湖东岸_岸边与步道精修03.blend"
R03_SHA = "161a15bae9827af10fd26307b0dc30ad7f1a7b8854cfcee43bdc746661ee539c"
ACTIVE = "R03 · 岸边铺装与接点精修"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def snapshot(obj, deps, window):
    evaluated=obj.evaluated_get(deps)
    mesh=evaluated.data
    xyzs=[tuple(evaluated.matrix_world @ item.co) for item in mesh.vertices]
    mesh.calc_loop_triangles()
    x0,y0,x1,y1=window
    result=[]
    used={}
    points=[]
    for triangle in mesh.loop_triangles:
        ids=tuple(triangle.vertices)
        a,b,c=(xyzs[i] for i in ids)
        if max(a[0],b[0],c[0])<x0 or min(a[0],b[0],c[0])>x1:
            continue
        if max(a[1],b[1],c[1])<y0 or min(a[1],b[1],c[1])>y1:
            continue
        face=[]
        for i in ids:
            if i not in used:
                used[i]=len(points)
                points.append(xyzs[i])
            face.append(used[i])
        result.append([*face,triangle.material_index])
    if not result:
        return None
    palette=[{"name":m.name,"rgba_linear":list(m.diffuse_color)} if m else
             {"name":"空位","rgba_linear":[.5,.5,.5,1.]} for m in mesh.materials]
    return {"name":obj.name,"vertices":points,"faces":result,"materials":palette,
            "role":obj.get("role"),"feature_id":obj.get("feature_id"),
            "source_mesh":obj.get("source_mesh"),"source_ids_json":obj.get("source_ids_json"),
            "display_state":obj.get("display_state",obj.get("review_state"))}


def build(root):
    window=json.loads((root/"环境配置.json").read_text("utf-8-sig"))["eastbank_window"]
    if digest(R03)!=R03_SHA:
        raise ValueError("R03 保存版指纹与已复核来源不同")
    bpy.ops.wm.open_mainfile(filepath=str(R03),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    deps=bpy.context.evaluated_depsgraph_get()
    active=bpy.data.collections[ACTIVE]
    records=[]
    for obj in sorted(active.all_objects,key=lambda item:item.name):
        if obj.type=="MESH":
            data=snapshot(obj,deps,window)
            if data:
                records.append(data)
    cameras={}
    for name in ("R02 · 步道与岸弯正向","R03 · 从园东路进入","R03 · 南端平台转接",
                 "R03 · 林荫试配眼高","R03 · 压顶与水际近景"):
        cam=scene.objects[name]
        cameras[name]={"world":list(map(list,cam.matrix_world)),
                       "lens":cam.data.lens,"sensor_width":cam.data.sensor_width}
    selected={"source_sha256":R03_SHA,"window":window,"records":records,"camera_anchor_world":cameras}
    with gzip.open(root/"园东湖R03保存版提取.json.gz","wt",encoding="utf-8",compresslevel=5) as stream:
        json.dump(selected,stream,ensure_ascii=False,separators=(",",":"))
    print(f"R03 readback: {len(records)} visible site mesh objects.",flush=True)


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    build(Path(args[0]).resolve() if args else ROOT)
