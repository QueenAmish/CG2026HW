"""Verify the common swatch at the *evaluated* material sockets and photograph both layers."""
import sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from settings import *
from colour import TINT,AGING,LIGHT,TITLE,LIVE,DEFAULT


def run():
    m=load(ROOT/"复核/装配记录.json")
    assert digest(FINAL)==m["scene"]
    bpy.ops.wm.open_mainfile(filepath=str(FINAL),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    grass=[o for o in sc.objects if o.get("component_id","").startswith("R13/TURF/")]
    ng=bpy.data.node_groups[TITLE]
    fields=[b for b in bpy.data.materials if b.get("r13_palette")==TITLE]
    assert len(fields)==5 and len(grass)==5
    def contains(node,known):
        if node==known:return True
        return any(contains(w.from_node,known) for inlet in node.inputs for w in inlet.links)
    for mat in fields:
        node=mat.node_tree.nodes["R13_SHARED_SWATCH"]
        assert node.node_tree==ng
        bs=next(b for b in mat.node_tree.nodes if b.type=='BSDF_PRINCIPLED')
        assert contains(bs.inputs["Base Color"].links[0].from_node,node)
    proof={"scene":m['scene'],"materials":[f.name for f in fields],"trials":[]}
    folder=ROOT/"复核/共色测试"
    folder.mkdir(exist_ok=True,parents=True)
    sc.camera=bpy.data.objects["80_松园路剪边"]
    sc.render.resolution_x=960;sc.render.resolution_y=600;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_depth="8"
    sc.render.use_persistent_data=True
    sc.cycles.samples=15
    sc.cycles.adaptive_threshold=.031
    sc.cycles.use_animated_seed=False
    sc.frame_set(1)
    for label,tint,ratio,gain in (("01_青绿",(.094,.249,.052),.016,1.07),
                                  ("02_常态",LIVE,DEFAULT,1.0),("03_偏枯黄",(.240,.217,.039),.84,.982)):
        sc[TINT]=list(tint);sc[AGING]=float(ratio);sc[LIGHT]=float(gain)
        sc.update_tag()
        sc.frame_set(1)
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get()
        nodes=ng.evaluated_get(deps).nodes
        data=list(nodes["草色"].outputs[0].default_value[:3])+[nodes[x].outputs[0].default_value for x in ("枯黄比例","明度")]
        goal=list(tint)+[ratio,gain]
        print("READ",label,data,goal,flush=True)
        assert max(abs(float(a)-float(b)) for a,b in zip(data,goal))<1e-5
        drivers=ng.animation_data.drivers
        assert len(drivers)==5 and all(f.driver.is_valid and f.driver.is_simple_expression for f in drivers)
        trial={"id":label,"expected":goal,"read":data,"shots":{}}
        for kind,off in (("叶层",False),("草底",True)):
            for obj in grass:obj.hide_render=off
            bpy.context.view_layer.update()
            dest=folder/(label+"_"+kind+".png")
            sc.render.filepath=str(dest)
            bpy.ops.render.render(write_still=True)
            trial["shots"][kind]={"file":dest.name,"sha256":digest(dest)}
        proof["trials"].append(trial)
    assert digest(FINAL)==m['scene']
    save(folder/"交叉回读.json",proof)
    print("SWATCH VERIFIED",m['scene'],flush=True)
if __name__=='__main__':run()
