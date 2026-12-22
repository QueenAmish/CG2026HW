"""Fixed-camera trial from the script-disabled 488 save, on two living levels only."""

import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check488 import TEMP,sha,watts
from inspect488 import PACKED,load,xyz
import dorm488 as dorm

OUT=HERE/"同机位试样"
VIEWS=(
    ("首层门厅",(27.20,.76,17.43),(25.85,5.15,17.87),23.,(dorm.LOBBY,dorm.GROUND_PATH),(0,1)),
    ("二层东廊",(26.09,12.23,20.82),(38.83,12.34,21.17),21.,("L02-HALL-E",),(1,)),
    ("代表寝室",(27.58,10.40,20.81),(28.32,7.43,21.02),20.,(dorm.ROOM,),(0,1)),
)


def camera(scene,label,eye,look,lens):
    data=bpy.data.cameras.new(label)
    view=bpy.data.objects.new(label,data)
    scene.collection.objects.link(view)
    view.location=xyz(*eye)
    view.rotation_euler=(xyz(*look)-view.location).to_track_quat("-Z","Y").to_euler()
    data.lens=lens
    data.clip_start=.054
    scene.camera=view
    bpy.context.view_layer.update()
    return view


def options(scene):
    world=bpy.data.worlds.new("488 · 傍晚核灯用外界")
    world.use_nodes=True
    bg=world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value=(.50,.61,.86,1.)
    bg.inputs[1].default_value=.21
    scene.world=world
    scene.render.engine="CYCLES"
    scene.render.threads_mode="FIXED"
    scene.render.threads=2
    scene.render.resolution_x,scene.render.resolution_y=620,425
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.use_persistent_data=False
    scene.render.film_transparent=False
    scene.cycles.device="CPU"
    scene.cycles.samples=11
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.055
    scene.cycles.max_bounces=5
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=.35


def main():
    OUT.mkdir(exist_ok=True)
    record={"code":dorm.PART,"phase":1,"pixels":[620,425],"derivative_sha256":sha(TEMP),"images":{}}
    target=OUT/"同机位与使用状态.json"
    for label,eye,look,lens,rooms,phases in VIEWS:
        shots={}
        for active in phases:
            scene=load(TEMP)
            view=camera(scene,label,eye,look,lens)
            options(scene)
            lamps=dorm.apply(scene,dorm.PART,section=dorm.ZONE,rooms=rooms)
            assert lamps["passed"] and set(lamps["rooms"])==set(rooms)
            private=dorm.ROOM in rooms
            check=watts(scene,1,active if not private else 0,active if private else 0)
            phase="局部使用" if active else "待用"
            filename=OUT/(label+"-"+phase+".png")
            scene.render.filepath=str(filename)
            print("488 preview",label,phase,flush=True)
            bpy.ops.render.render(write_still=True)
            shots[phase]={"file":filename.name,"sha256":sha(filename),"camera_world_matrix":[list(row) for row in view.matrix_world],
                          "focal_length_mm":lens,"light_state":check}
            record["images"][label]=shots
            target.write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        samples=list(shots.values())
        assert samples[0]["camera_world_matrix"]==samples[-1]["camera_world_matrix"]


def detail():
    scene=load(PACKED)
    view=camera(scene,"风扇与灯条同框",(28.43,7.42,20.88),(27.86,10.08,21.62),18.0)
    options(scene)
    result=dorm.apply(scene,dorm.PART,section=dorm.ZONE,rooms=(dorm.ROOM,))
    assert result["passed"] and result["areas"]==1
    check=watts(scene,1,0,1)
    filename=OUT/"代表寝室-风扇与灯条同框.png"
    scene.render.filepath=str(filename)
    bpy.ops.render.render(write_still=True)
    target=OUT/"同机位与使用状态.json"
    report=json.loads(target.read_text(encoding="utf-8"))
    report["detail"]={"file":filename.name,"camera_world_matrix":[list(row) for row in view.matrix_world],
                      "source_sha256":sha(PACKED),"sha256":sha(filename),"light_state":check}
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    detail() if "--detail" in sys.argv else main()
