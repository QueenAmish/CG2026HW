"""Reopen a composed R11 copy with auto-execution disabled and verify all lighting states."""

import argparse
from collections import Counter, defaultdict
import importlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np


sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_lighting import BASE, HERE, R11, SHA, digest, open_base
from lighting_control import KEYS, PHASE, apply


WORK=HERE/"取证暂存"
SCENE=WORK/"R11照明独立复件.blend"
OUTPUT=HERE/"照明控制复验.json"
STACK=(("道路","road_repair"),("北广场","plaza_repair"),("松涛园交通","vertical_repair"),("树草","planting"))


def compose(scene):
    rows=[]
    for directory,module in STACK:
        sys.path.insert(0,str(R11/directory))
        stage=importlib.import_module(module).apply(scene)
        rows.append({"module":module,"summary_keys":list(stage)})
        print("LIGHT TEST COMPOSED",module,flush=True)
    return rows


def wave(scene):
    target=next(obj for obj in scene.objects if obj.get("component_id")=="R10/LAKE/VOLUME")
    old=scene.frame_current
    counts=[]
    for frame in (1,19,65,129,192,193):
        scene.frame_set(frame)
        target_keys=target.data.shape_keys.key_blocks
        counts.append([round(float(x.value),8) for x in list(target_keys)[1:]])
    scene.frame_set(old)
    if np.max(np.abs(np.asarray(counts[0])-counts[-1]))>1.e-5 or not any(r!=counts[0] for r in counts[1:-1]):
        raise ValueError("R11 照明检查未能读回原连续水波循环。")
    return {"scene_frame_range":[scene.frame_start,scene.frame_end],"frames":[1,19,65,129,192,193],
            "key_values":counts,"shape_keys":len(counts[0])}


def refresh(scene,phase,frame=None):
    scene[PHASE]=phase
    scene.update_tag()
    scene.frame_set(scene.frame_current if frame is None else frame)
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


def physical_entry(row,scene,graph):
    obj=scene.objects[row["id"]]
    evaluated=obj.evaluated_get(graph).data
    return float(evaluated.energy)


def lens_entry(row,graph):
    mat=bpy.data.materials[row["id"]].evaluated_get(graph)
    tree=mat.node_tree
    return [float(tree.path_resolve(info["path"])) for info in row["sockets"]]


def actual_snapshot(scene,plan,phase,frame):
    graph=refresh(scene,phase,frame)
    actual_lights={row["id"]:physical_entry(row,scene,graph) for row in plan["light_sources"]}
    actual_lenses={row["id"]:lens_entry(row,graph) for row in plan["mesh_lenses"]}
    world=scene.world.evaluated_get(graph).node_tree
    env={key:float(world.path_resolve(plan["world"][key+"_path"])) for key in ("strength","tint")}
    counts=defaultdict(lambda:{"sources_on":0,"sources_off":0,"watts":0.,"emissive_materials_on":0,"emissive_materials_off":0})
    for row in plan["light_sources"]:
        v=actual_lights[row["id"]]
        expected=row["power"][phase]
        if abs(v-expected)>4.e-5:
            raise ValueError(f"光源时段状态错误 {row['id']} {v} != {expected}")
        data=counts[row["zone"]]
        data["sources_on" if v>1.e-5 else "sources_off"]+=1
        data["watts"]+=v
    for row in plan["mesh_lenses"]:
        values=actual_lenses[row["id"]]
        for actual,expected in zip(values,(r["values"][phase] for r in row["sockets"]),strict=True):
            if abs(actual-expected)>2.e-6:
                raise ValueError(f"发光面时段状态错误 {row['id']} {actual} != {expected}")
        counts[row["zone"]]["emissive_materials_on" if max(values)>1.e-5 else "emissive_materials_off"]+=1
    for k,value in env.items():
        if abs(value-plan["world"][k+"_values"][phase])>2.e-6:
            raise ValueError(f"天光时段读回不同 {k}")
    return {"phase":phase,"frame":frame,"groups":dict(counts),"ambient":env,
            "sources":actual_lights,"lens_sockets":actual_lenses}


def subgroup_switches(scene,plan):
    count=Counter()
    for phase,zone,value in ((2,"wall",0),(2,"pole",0),(2,"386-M203",2),(2,"371-salon",0),(1,"359-L2",0),
                              (0,"371-gallery",2)):
        attr=KEYS[zone]
        scene[attr]=value
        graph=refresh(scene,phase)
        lamps=[physical_entry(row,scene,graph) for row in plan["light_sources"] if row["zone"]==zone]
        emission=[v for r in plan["mesh_lenses"] if r["zone"]==zone for v in lens_entry(r,graph)]
        all_power=lamps+emission
        ok=bool(all_power) and (max(all_power)==0. if value==0 else min(all_power)>0.)
        if not ok:
            raise ValueError(f"分组开关无法同步配光和实体灯罩 {zone}, {all_power[:8]}")
        count[zone]+=len(all_power)
        scene[attr]=1
    return dict(count)


def check_native(scene,plan):
    kinds=Counter()
    all_blocks=[scene.world.node_tree,*[bpy.data.lights[r["data"]] for r in plan["light_sources"]],
                *[bpy.data.materials[r["id"]].node_tree for r in plan["mesh_lenses"]]]
    for b in all_blocks:
        for fcurve in b.animation_data.drivers:
            driver=fcurve.driver
            if not driver.is_simple_expression or not driver.is_valid:
                raise ValueError(f"无自动脚本的打开方式不能运行 {b.name} / {fcurve.data_path}")
            if any(v.targets[0].id!=scene or v.type!="SINGLE_PROP" for v in driver.variables):
                raise ValueError("照明驱动引用了非本场景属性。")
            kinds[b.bl_rna.identifier]+=1
    for obj in scene.objects:
        if obj.type=="LIGHT" and obj.name not in {r["id"] for r in plan["light_sources"]}:
            raise ValueError(f"场景额外未经分时控制的光源 {obj.name}")
    return dict(kinds)


def same_camera(scene,phase,width,samples):
    refresh(scene,phase,1)
    scene.camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith("06_"))
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=width
    scene.render.resolution_y=round(width*.625)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.cycles.samples=samples
    scene.cycles.adaptive_min_samples=min(6,samples)
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.045
    label={0:"白天",1:"傍晚",2:"夜间"}[phase]
    out=HERE/f"371西廊_{label}.png"
    scene.render.filepath=str(out)
    bpy.ops.render.render(write_still=True)
    return {"phase":phase,"file":out.relative_to(HERE).as_posix(),"sha256":digest(out),
            "camera":scene.camera.name,"lens_mm":scene.camera.data.lens,"world_matrix":[list(row) for row in scene.camera.matrix_world],
            "width":width,"height":scene.render.resolution_y,"samples":samples,"frame":scene.frame_current,"threads":scene.render.threads}


def comparison(scene,width,samples):
    shots=[same_camera(scene,p,width,samples) for p in (0,2)]
    if any(shots[0][k]!=shots[1][k] for k in ("camera","world_matrix","lens_mm","frame","width","height","samples")):
        raise ValueError("371 预览不是同一摄像机和渲染条件。")
    return shots


def main():
    options=argparse.ArgumentParser(description=__doc__)
    options.add_argument("--light-only",action="store_true",help="debug direct light installation on R10 only")
    options.add_argument("--compose-input",type=Path,help="use an already composed R11 candidate geometry")
    options.add_argument("--render",action="store_true")
    options.add_argument("--render-existing",action="store_true")
    options.add_argument("--width",type=int,default=960)
    options.add_argument("--samples",type=int,default=18)
    args=options.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.render_existing:
        previous=json.loads(OUTPUT.read_text(encoding="utf-8"))
        if digest(SCENE)!=previous["verified_scene_sha256"]:
            raise ValueError("出图输入与照明验收指纹不符。")
        bpy.ops.wm.open_mainfile(filepath=str(SCENE),load_ui=False,use_scripts=False)
        previous["comparison"]=comparison(bpy.context.scene,args.width,args.samples)
        OUTPUT.write_text(json.dumps(previous,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
        print("R11 LIGHTING SAME CAMERA",previous["comparison"],flush=True)
        return
    if args.compose_input:
        source=args.compose_input.resolve()
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
        stage=[{"precomposed_readonly_input":str(source),"sha256":digest(source)}]
    else:
        scene=open_base()
        stage=[] if args.light_only else compose(scene)
    prior=wave(scene)
    plan=apply(scene)
    if plan!=apply(scene):
        raise ValueError("R11 分时光源重复接入产生额外对象。")
    print("LIGHT DRIVERS",len(plan["light_sources"]),len(plan["mesh_lenses"]),plan["sources_by_group"],flush=True)
    WORK.mkdir(exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    scene[PHASE]=0
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE),compress=True,relative_remap=False)

    bpy.ops.wm.open_mainfile(filepath=str(SCENE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if scene[PHASE]!=0 or scene.frame_current!=1:
        raise ValueError("重开场景的默认时段与起始帧不符。")
    frames_after=wave(scene)
    if prior!=frames_after:
        raise ValueError("R11 灯光改动了水波帧、键值或循环。")
    checks=[actual_snapshot(scene,plan,p,1) for p in range(3)]
    off_timeline=actual_snapshot(scene,plan,0,129)
    if off_timeline["sources"]!=checks[0]["sources"] or off_timeline["lens_sockets"]!=checks[0]["lens_sockets"]:
        raise ValueError("日间照明随水波帧改变。")
    subgroup=subgroup_switches(scene,plan)
    native=check_native(scene,plan)
    gym=[obj for obj in scene.objects if obj.get("part_id","").endswith("000277")]
    shots=comparison(scene,args.width,args.samples) if args.render else []
    if digest(BASE)!=SHA:
        raise ValueError("灯光试验期间 R10 母件被改动。")
    document={"verified_scene_sha256":digest(SCENE),"base_r10_sha256":SHA,"prior_assembly_steps":stage,
              "auto_execute_disabled":not bpy.context.preferences.filepaths.use_scripts_auto_execute,
              "autoexec_fail":bool(bpy.app.autoexec_fail),"default_phase":0,"light_control":plan,"native_drivers":native,
              "water_frames":frames_after,"day_second_water_frame_verified":off_timeline["frame"],
              "manual_subgroups":subgroup,"adjacent_gym_objects":len(gym),"lighting_modes":checks,"comparison":shots}
    OUTPUT.write_text(json.dumps(document,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    print("R11 LIGHTING VERIFIED",native,"water keys",frames_after["shape_keys"],"gym",len(gym),"images",len(shots),flush=True)


if __name__=="__main__":
    main()
