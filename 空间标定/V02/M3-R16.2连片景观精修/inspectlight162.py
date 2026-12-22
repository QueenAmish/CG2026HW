import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
import compose162
from site_support import world_vertices,triangles,material_indices
from survey_scene162 import pack
import numpy as np
s=compose162.reload(compose162.P2,'样板二修')
targets=('east-upper-glazing','east-rain-portico','east-colonnade','east-portal-frames','entry-canopy-downlights','lobby-fixtures','lights-L1','front-chinese-letters','entry-east-steps')
samp={};lights=[];maps={};mats={};nodes={}
for o in s.objects:
    k=key(o)
    if o.hide_render:continue
    if o.type=='LIGHT':
        a=o.data;lights.append(dict(id=k,name=o.name,loc=list(o.matrix_world.translation),typ=a.type,rgb=list(a.color),watts=a.energy,
            part=o.get("part_id"),drivers=[p.driver.expression for p in a.animation_data.drivers] if a.animation_data else []));continue
    if o.type!='MESH':continue
    mat=[i.material.name if i.material else None for i in o.material_slots]
    if k in targets or k.startswith("R10.GARDEN.shore.north.retaining_tread"):
        m=o.data;m.calc_loop_triangles()
        samp[k]=world_vertices(o)[triangles(o)];samp[k+'slot']=np.array([v.material_index for v in m.loop_triangles]);maps[k]=mat
        for j,name in enumerate(mat):
            if not name:continue
            v=bpy.data.materials[name];t=v.node_tree
            if not t:continue
            nodes[name]=[pack(n) for n in t.nodes if n.type in ('OUTPUT_MATERIAL','BSDF_PRINCIPLED','MIX_SHADER','BSDF_GLASS','BSDF_TRANSPARENT','GROUP','EMISSION')]

    for name in mat:
        if name and name not in mats:
            v=bpy.data.materials[name];t=v.node_tree
            if not t:continue
            mats[name]=dict(tags=list(v.keys()),nodes=len(t.nodes),drivers=len(t.animation_data.drivers) if t.animation_data else 0,
                     emitting=any((n.type=='BSDF_PRINCIPLED' and (n.inputs['Emission Strength'].default_value>0. or n.inputs['Emission Strength'].is_linked)) or n.type=='EMISSION' for n in t.nodes))
write(WORK/'灯光观测.json',dict(lights=lights,slots=maps,nodes=nodes,mats=mats))
np.savez_compressed(WORK/'细部.mp.npz',**samp)
print(len(lights),len(nodes),len(mats),flush=True)
