"""Read back the shared grass palette and the substrate independently at the same real location."""
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from site152 import CHECK, OUT, WORK, digest, write


def run():
    source=digest(OUT)
    bpy.ops.wm.open_mainfile(filepath=str(OUT),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    sc.camera=sc.objects["F03_北门步道路缘草叶"]
    sc.render.engine="CYCLES"
    sc.cycles.samples=16
    sc.cycles.use_denoising=True
    sc.render.use_persistent_data=True
    sc.render.resolution_x=960;sc.render.resolution_y=600;sc.render.resolution_percentage=100
    sc.render.use_border=True;sc.render.use_crop_to_border=True
    sc.render.border_min_x=.12;sc.render.border_max_x=.35
    sc.render.border_min_y=.31;sc.render.border_max_y=.54
    sc.render.image_settings.file_format="PNG"
    sc.view_settings.exposure=.05
    directory=WORK/"草叶草底联动"
    directory.mkdir(parents=True,exist_ok=True)
    grass=[o for o in sc.objects if o.get("component_id","").startswith("R152/TURF/")]
    hue=bpy.data.node_groups["R15.2 · 草叶草底湿度与斑块"]
    all_grass=[bpy.data.materials["R15.2 · "+n] for n in ("日晒草叶","背阴草叶","陈叶与茎鞘")]
    assert all(any(n.type=="GROUP" and n.node_tree==hue for n in m.node_tree.nodes) for m in all_grass)
    soil=bpy.data.node_groups["R15.2 · 草叶与土层的微表面"]
    assert any(n.type=="GROUP" and n.node_tree==hue for n in soil.nodes)
    report={}
    for label,col,ratio in (("青绿",(.09,.259,.049),.035),("偏枯黄",(.232,.190,.045),.73)):
        sc["草坪 · 01 叶色"]=list(col);sc["草坪 · 02 枯黄比例"]=ratio
        sc.update_tag();sc.frame_set(1);bpy.context.view_layer.update()
        evaluated=bpy.data.node_groups["R13 · 草叶与草底共用的色场"].evaluated_get(bpy.context.evaluated_depsgraph_get())
        assert np.allclose(evaluated.nodes["草色"].outputs[0].default_value[:3],col,atol=1e-5)
        report[label]={}
        for layer,hidden in (("实体叶",False),("草底",True)):
            for obj in grass: obj.hide_render=hidden
            bpy.context.view_layer.update()
            file=directory/(label+"_"+layer+".png")
            sc.render.filepath=str(file)
            bpy.ops.render.render(write_still=True)
            im=bpy.data.images.load(str(file),check_existing=False)
            rgb=np.empty(im.size[0]*im.size[1]*4,np.float32);im.pixels.foreach_get(rgb)
            rgb=rgb.reshape(-1,4)[:,:3].astype(float)
            # Pixel arrays of the saved beauty PNG are read in scene-linear space.
            c=np.median(rgb,axis=0)
            report[label][layer]={"median_scene_linear_rgb":c.tolist(),"green_red_chroma":float((c[1]-c[0])/(c[1]+c[0]+1.e-7)),
                                  "sha256":digest(file)}
            bpy.data.images.remove(im)
    for layer in ("实体叶","草底"):
        assert report["青绿"][layer]["green_red_chroma"]>report["偏枯黄"][layer]["green_red_chroma"]+.035
    assert digest(OUT)==source
    write(CHECK/"修剪草叶与草底颜色联动复验.json",{"source":source,"camera":sc.camera.name,"states":report,"passed":True})
    print("R152 palette visual pass",flush=True)


if __name__=="__main__":
    run()
