from pathlib import Path
import bpy,sys
sys.path.insert(0,str(Path(__file__).parent))
from base18 import *
from mathutils.bvhtree import BVHTree
import hashlib
def mask(me):
 rec=read(M4/'母版/359_arcade.json')
 flag=np.zeros(len(me.vertices),'?'); nf=0
 for name,lab,ob,begin,n,fi,nf1,room in rec['ranges']:
    assert ob=='R17_Out_000278_000' and n>0
    flag[begin:begin+n]=True;nf+=nf1
 a=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',a)
 f=np.empty(len(me.polygons),'i');me.polygons.foreach_get('loop_start',f)
 lo=np.minimum.reduceat(flag[a],f);hi=np.maximum.reduceat(flag[a],f)
 assert np.array_equal(lo,hi)and int(lo.sum())==nf
 return flag,nf
def test(memo):
 out=[]
 for i in range(6):
    for t in (.24,.50,.76):
        x=386.55+30.90*(i+t)/6.
        y=368.42-.0124*(x-402)**2-.042*(x-402)
        up=memo['spandrel'].ray_cast((x,y,18.18),(0,0,-1),2.3)[0]
        low=memo['soffit'].ray_cast((x,y,16.74),(0,0,1),2.4)[0]
        assert up and low
        out.append([i+1,x,y,up.z,low.z,round((up.z-low.z)*1000,4)])
        assert .0<out[-1][-1]<25
 return out
def nameobj(o):
 return o.name.split('.')[-1]
def get_bvh(m):
 return BVHTree.FromPolygons([v.co[:] for v in m.vertices],[p.vertices[:] for p in m.polygons],all_triangles=True)
def piece(parent):
 rec=read(M4/'母版/359_arcade.json')
 mat={}
 def get(k):
    if k in mat:return mat[k]
    col={'stone':'b9ac96','skylight_frame':'d6d4cc','shell':'9c5940','roof_light':'aba89d','roof':'306556','metal':'55605a','pilaster':'a86748','frame':'334549','glass':'33505d','slab':'d5d0bd'}[k]
    m=bpy.data.materials.new('南拱券 '+k);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    m.diffuse_color=tuple((v/255)**2.2 for v in bytes.fromhex(col))+(1.,)
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Roughness'].default_value={'roof':.32,'metal':.39,'frame':.42,'glass':.16}.get(k,.74)
    if k=='glass':bs.inputs['Transmission Weight'].default_value=.48
    mat[k]=m;return m
 with np.load(M4/'母版/359_arcade.npz') as data:
    for r in rec['pieces']:
        k=r['key'];tag=r['id'];v,f,mi,sm=[data[tag+a] for a in ('v','f','mat','sm')]
        m=bpy.data.meshes.new(k)
        m.vertices.add(len(v));m.vertices.foreach_set('co',np.asarray(v,'f').ravel())
        m.loops.add(len(f)*3);m.loops.foreach_set('vertex_index',np.asarray(f,'i').ravel())
        m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*3)
        for n in r['slots']:
            if k.endswith(('.pan','.tile.cover')) or (k.endswith('.reformed.eaves') and n=='roof_light'):n='roof'
            m.materials.append(get(n))
        m.polygons.foreach_set('material_index',np.asarray(mi,'i'));m.polygons.foreach_set('use_smooth',np.asarray(sm,'?'));m.update(calc_edges=True)
        o=bpy.data.objects.new(k,m);parent.objects.link(o)
        o['component_id']=k;o['part_id']='SYSU-SC-DRAFT-PART-000278';o['evidence']='photo_estimated';o['source']='R11.359';o['geometry_sha256']=rec['geometry']
        for key in ('entity_id','geometry_revision'):
            o[key]=next(x['properties'][key]for x in read(TAGS/'全校部件XY.json')['features'] if x['properties']['part_id'].endswith('000278'))
def changed(s):
 memo={nameobj(o):get_bvh(o.data)for o in s.objects if o.name in ['R11.359.arcade.spandrel','R11.359.arcade.soffit']}
 return test(memo)
def conceal(s):
 o=next(o for o in s.objects if o.name=='R17_Out_000278_000')
 assert not o.library
 flag,nf=mask(o.data)
 o.data=o.data.copy()
 key='r18_superseded_359'
 o.data.attributes.new(key,'BOOLEAN','POINT').data.foreach_set('value',flag)
 tree=bpy.data.node_groups.new('359 同址原面退让','GeometryNodeTree')
 for a in ['INPUT','OUTPUT']:tree.interface.new_socket(name='Geometry',in_out=a,socket_type='NodeSocketGeometry')
 x=tree.nodes.new('NodeGroupInput');y=tree.nodes.new('NodeGroupOutput')
 z=tree.nodes.new('GeometryNodeDeleteGeometry');z.domain='POINT'
 t=tree.nodes.new('GeometryNodeInputNamedAttribute');t.data_type='BOOLEAN';t.inputs['Name'].default_value=key
 x.location=(-430,260);t.location=(-430,0);y.location=(260,260)
 tree.links.new(x.outputs[0],z.inputs[0]);tree.links.new(t.outputs['Attribute'],z.inputs['Selection']);tree.links.new(z.outputs[0],y.inputs[0])
 mod=o.modifiers.new('359｜原位替换旧雨棚和高窗','NODES');mod.node_group=tree
 o.modifiers.move(len(o.modifiers)-1,0);o['r18_retired_faces']=nf
 return nf
if __name__=='__main__':
 s=op(LIBS/'000278.blend');raw=mask(bpy.data.objects['R17_Out_000278_000'].data)
 bpy.ops.wm.read_factory_settings(use_empty=True)
 c=bpy.data.collections.new('R18_359');bpy.context.scene.collection.children.link(c)
 piece(c);save(D/'拱廊.blend')
 rows=changed(op(D/'拱廊.blend'))
 write(CHECK/'拱肩与檐底.json',dict(removed_faces=raw[1],checks=rows,columns=['跨','X','Y','肩顶','檐底','显示咬合毫米']))
 print(raw[1],len(rows),rows[0])
