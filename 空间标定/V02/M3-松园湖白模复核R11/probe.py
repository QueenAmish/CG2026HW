"""Read the untouched R10 candidate. Export its own mesh boundaries to the local QA work area."""
from pathlib import Path
import bpy,json,sys,hashlib
import numpy as np
from mathutils import Vector
from collections import Counter

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/"M3-松园湖精修R10"
SOURCE=BASE/"松园湖_实景样板R10.blend"
def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    save={}
    surfaces={}
    lights={}
    for o in scene.objects:
        if o.type=="LIGHT":
            lights[o.name]=[o.data.energy,o.data.type,list(o.matrix_world.translation),o.get("source_component","")]
        if o.type!="MESH" or o.hide_render:continue
        key=o.get("component_id",o.name)
        part=o.get("part_id","")[-6:]
        if part in ("000287","000278"):
            take=(part=="000287" and key.startswith(("roof.","slab.","lake.arc.","S.","entry."))) or (
                part=="000278" and (key.startswith(("south-","slab-","north-","roof-","west-","east-","fifth-","atrium-skylight","terrace-"))))
            if take:
                mesh=o.data
                v=np.empty(len(mesh.vertices)*3,np.float32)
                mesh.vertices.foreach_get('co',v)
                mw=np.asarray(o.matrix_world)
                p=v.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]
                mesh.calc_loop_triangles()
                t=np.empty(len(mesh.loop_triangles)*3,np.int32)
                mesh.loop_triangles.foreach_get("vertices",t)
                save[key+'-p']=p
                save[key+'-t']=t.reshape(-1,3)
                surfaces[key]={"part":part,"bounds":[p.min(0).tolist(),p.max(0).tolist()],"n":len(p),
                               "mats":[s.name for s in o.material_slots],"role":o.get('role','')}
    lamps={}
    for m in bpy.data.materials:
        if not m.node_tree:continue
        emit=[]
        for n in m.node_tree.nodes:
            field={'BSDF_PRINCIPLED':'Emission Strength','EMISSION':'Strength'}.get(n.type)
            if field and (n.inputs[field].default_value or n.inputs[field].is_linked):
                emit.append([n.name,field,round(n.inputs[field].default_value,3),n.inputs[field].is_linked])
        if emit:
            users=[o for o in scene.objects if o.type=='MESH' and m.name in o.data.materials]
            lamps[m.name]={'emit':emit,'count':len(users),'objects':[(o.get('component_id',o.name),list(o.matrix_world @ (sum((Vector(v) for v in o.bound_box),Vector())/8))) for o in users]}
    np.savez_compressed(ROOT/'工作/原件剖读.npz',**save)
    summary={'surfaces':surfaces,'lights':lights,'lamps':lamps}
    (ROOT/'工作/剖读.json').write_text(json.dumps(summary,ensure_ascii=False,indent=1),encoding='utf8')
    print(len(surfaces),len(lights),[(k,b['count']) for k,b in lamps.items()])
if __name__=="__main__":main()
