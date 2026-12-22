import sys,bpy,numpy as np
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
def graph_info(mat):
    if mat is None:return {'status':'missing'}
    output={'name':mat.name,'base':list(mat.diffuse_color[:]),'use_nodes':bool(mat.use_nodes),'status':'plain','orig':mat.get('r17_soft_surface_source','')}
    if not mat.node_tree:return output
    n=mat.node_tree.nodes
    p=[x for x in n if x.type=='BSDF_PRINCIPLED']
    dest=[x for x in n if x.type=='OUTPUT_MATERIAL' and x.is_active_output]
    output['sockets']=[dict(name=q.name,color=list(q.inputs['Base Color'].default_value),linked=q.inputs['Base Color'].is_linked)for q in p]
    output['groups']=[x.node_tree.name if x.node_tree else None for x in n if x.type=='GROUP']
    output['status']='node_open'
    if not dest or not dest[0].inputs[0].is_linked:return output
    used=dest[0].inputs[0].links[0].from_node
    output['result']=used.type
    output['status']='group'if used.type=='GROUP' else'network'
    if used.type=='MIX_SHADER':output['mix']=[s.links[0].from_node.type if s.is_linked else 'UNLINKED'for s in used.inputs]
    if used.type=='BSDF_PRINCIPLED'and not used.inputs['Base Color'].is_linked:output['status']='constant'
    if output['status']=='constant'and max(used.inputs[0].default_value[:3])-min(used.inputs[0].default_value[:3])<.005 and min(used.inputs[0].default_value[:3])>.75:output['status']='unpainted'
    return output
def check(src,label):
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    qc={};bytype=Counter();area=Counter()
    for o in list(s.objects):
        if o.type!='MESH' or o.hide_render or not len(o.data.polygons):continue
        name=cid(o)
        if not (name.startswith(('R17/','CAMPUS/TERRAIN/','CAMPUS/PAVE/','CAMPUS/R06','CAMPUS/R05','SYSU-SC/B3A-01','CAMPUS/R17/')) or any(x.name in ['Building_Massing','园东湖东岸 R03 · 精修接入'] for x in o.users_collection)):continue
        if any(x.hide_render for x in o.users_collection)and not any(not x.hide_render for x in o.users_collection):continue
        verts=pull(o.data.vertices,'co','f',3).astype(float)@np.asarray(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
        m=o.data;m.calc_loop_triangles();tri=verts[pull(m.loop_triangles,'vertices','i',3)]
        indices=pull(m.loop_triangles,'material_index','i')
        norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);weight=np.abs(norm[:,2])*.5
        for i in np.unique(indices):
            if i>=len(o.material_slots):continue
            sel=indices==i;mat=o.material_slots[i].material
            if mat is None:continue
            k=mat.name
            if k not in qc:
                qc[k]=graph_info(mat);qc[k].update(objects=0,total_plan=0.,upward=0.,examples=[])
            e=qc[k];e['objects']+=1;e['total_plan']+=float(weight[sel].sum())
            e['upward']+=float(weight[sel&(norm[:,2]>0)].sum())
            if len(e['examples'])<3:e['examples'].append([name,int(i)])
    for k,t in qc.items():
        bytype[t['status']]+=1;area[t['status']]+=t['total_plan']
    write(VER/(label+'.json'),dict(sha=digest(src),mat=qc,counts=bytype,total_plan=area))
    print(label,len(qc),bytype,area)
if __name__=='__main__':check(SITE17,'现有地面材料审计')
