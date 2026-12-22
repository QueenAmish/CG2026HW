import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def overlay(s):
 host=next(o for o in s.objects if cid(o)=='R171/TURF/DISPERSION')
 assert not host.library
 ng=next(m.node_group for m in host.modifiers if m.type=='NODES' and any(n.bl_idname=='GeometryNodeInstanceOnPoints' for n in m.node_group.nodes))
 if ng.get('r182_avoid'):return False
 assert not ng.library
 data=np.load(TMP/'footmask.npz')
 v=data['v'];f=data['f']
 mask=bpy.data.meshes.new('R182 · 矮草通路遮罩')
 mask.from_pydata(v.tolist(),[],f.tolist());mask.update()
 guard=bpy.data.objects.new('R182 · 仅供草根避让 · 不参与渲染',mask)
 guard['component_id']='R182/MASK/GROUND';guard['evidence']='inferred';guard['display_only']=True
 guard.hide_render=True;guard.hide_select=True;guard.display_type='WIRE'
 # Data-only object referenced by the graph. It does not enter the visible scene collection.
 def make(t,x,y,n):
    a=ng.nodes.new(t);a.name='R182 '+n;a.label=n;a.location=(x,y);return a
 ray=make('GeometryNodeRaycast',-2400,-1750,'向下求实际避让面')
 obj=make('GeometryNodeObjectInfo',-2660,-1622,'通行区域投影')
 obj.inputs['Object'].default_value=guard;obj.transform_space='RELATIVE'
 assert np.max(abs(np.asarray(host.matrix_world)-np.eye(4)))<1.e-5
 l=ng.links.new
 l(obj.outputs['Geometry'],ray.inputs['Target Geometry'])
 pos=make('GeometryNodeInputPosition',-2640,-2110,'当前草脚坐标')
 l(pos.outputs[0],ray.inputs['Source Position']);ray.inputs['Ray Direction'].default_value=(0,0,-1)
 ray.inputs['Ray Length'].default_value=240.
 inv=make('FunctionNodeBooleanMath',-2090,-1870,'控制域外才植草');inv.operation='NOT';l(ray.outputs['Is Hit'],inv.inputs[0])
 targets=[n for n in ng.nodes if n.bl_idname=='GeometryNodeInstanceOnPoints']
 assert len(targets)==3,len(targets)
 for i,node in enumerate(targets):
    inp=node.inputs['Selection'];u=inp.links[0].from_socket
    m=make('FunctionNodeBooleanMath',-1810,-1640-i*196,'通路退让 '+str(i));m.operation='AND'
    l(u,m.inputs[0]);l(inv.outputs[0],m.inputs[1]);l(m.outputs[0],inp)
 ng['r182_avoid']=len(f);s['r182_clear_herbs']=len(f)
 s['r182_edition']='R18.2';s['r182_parent']=LOCK['master'];s['r182_approval']='display_only'
 # Save additional inspection cameras without changing the author's active camera.
 import eyes20
 c=bpy.data.collections.new('R18.2 · 街道与树岛复核');s.collection.children.link(c)
 for k in ['亲新广场','亲新俯瞰','北门广场','园东路','南区支路','岭南路','湖岸全景','亲新坐凳','逸夫楼前','图书馆西径','园东路雨箅']:
    p0,p1,focal,_=eyes20.ev.EXTRA[k]
    data=bpy.data.cameras.new('场地 · '+k);data.lens=focal;data.clip_end=5300;data.clip_start=.037
    cam=bpy.data.objects.new('场地 · '+k,data);cam.location=p0;cam.rotation_euler=(Vector(p1)-Vector(p0)).to_track_quat('-Z','Y').to_euler()
    cam['component_id']='R182/CAM/'+k;cam['evidence']='inferred';c.objects.link(cam)
 s.view_layers[0].update()
 print('roots updated',len(f),len(targets),len(c.objects),flush=True)
 return True
if __name__=='__main__':
 for n in sys.argv[sys.argv.index('--')+1:]:
    i=int(n);path=MASTER20 if i==0 else sorted((REL/'连片分区').glob('*.blend'))[i-1]
    s=op(path)
    if overlay(s):save20(path)
    print('OK',i,path.name,flush=True)
