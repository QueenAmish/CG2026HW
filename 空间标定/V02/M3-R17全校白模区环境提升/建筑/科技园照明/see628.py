"""Compare two local cameras from the independently reopened 628 lighting trial."""

import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check628 import REOPEN,file_sha,load,power_state
import park628 as park

SHOTS=HERE/"同机位试样"
STATIONS={
    "报告厅":dict(eye=(26.23,20.68,20.18),look=(10.36,20.55,20.73),lens=20.0,stage=0,rooms=(park.HALL,)),
    "西大堂首段":dict(eye=(1.17,13.22,15.76),look=(2.27,19.23,16.38),lens=21.0,stage=1,rooms=(park.LOBBY,park.L1_PATH)),
}


def camera(scene,label,station):
    data=bpy.data.cameras.new(label)
    obj=bpy.data.objects.new(label,data)
    scene.collection.objects.link(obj)
    obj.location=park.xyz(*station["eye"])
    obj.rotation_euler=(park.xyz(*station["look"])-obj.location).to_track_quat("-Z","Y").to_euler()
    data.lens=station["lens"]
    data.clip_start=.05
    scene.camera=obj
    bpy.context.view_layer.update()
    return obj


def render_options(scene,stage):
    day=stage==0
    w=bpy.data.worlds.new("628 同机位检验世界")
    w.use_nodes=True
    sky=w.node_tree.nodes.get("Background")
    sky.inputs[0].default_value=(.59,.70,.86,1.) if day else (.40,.47,.63,1.)
    sky.inputs[1].default_value=.76 if day else .22
    scene.world=w
    if day:
        sun=bpy.data.lights.new("628 验看 · 日间天空阳面",type="SUN")
        sun.energy=.72
        sun.angle=.14
        external=bpy.data.objects.new(sun.name,sun)
        scene.collection.objects.link(external)
        external.rotation_euler=(-park.U*.39-park.V*.40-park.UP*.78).to_track_quat("-Z","Y").to_euler()
    scene.render.engine="CYCLES"
    scene.render.threads_mode="FIXED"
    scene.render.threads=2
    scene.render.resolution_x,scene.render.resolution_y=640,432
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.use_persistent_data=False
    scene.render.film_transparent=False
    scene.cycles.device="CPU"
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.062
    scene.cycles.max_bounces=5
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=.31 if day else .52


def main():
    SHOTS.mkdir(exist_ok=True)
    report={"code":park.CODE,"source_sha256":file_sha(REOPEN),"resolution":[640,432],"views":{}}
    target=SHOTS/"同机位与房间开关.json"
    for label,station in STATIONS.items():
        views={}
        for name,using in (("同机位待用",0),("实际使用",1)):
            scene=load(REOPEN)
            eye=camera(scene,label,station)
            render_options(scene,station["stage"])
            result=park.apply(scene,park.CODE,section=park.ZONE,rooms=station["rooms"])
            assert result["passed"] and set(result["rooms"])==set(station["rooms"])
            state=power_state(scene,station["stage"],using if station["stage"]==0 else 0,
                              using if station["stage"]==1 else 0)
            image=SHOTS/(label+"-"+name+".png")
            scene.render.filepath=str(image)
            print("Reviewing 628",label,name,flush=True)
            bpy.ops.render.render(write_still=True)
            views[name]={"file":image.name,"sha256":file_sha(image),"state":state,
                         "world_camera":[list(row) for row in eye.matrix_world],"focal_length_mm":eye.data.lens}
            report["views"][label]=views
            target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        values=list(views.values())
        assert values[0]["world_camera"]==values[1]["world_camera"]


if __name__=="__main__":
    main()
