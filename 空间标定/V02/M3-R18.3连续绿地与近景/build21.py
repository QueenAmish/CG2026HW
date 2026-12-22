import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from herb21 import *
def build():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 ims,lo,sz=packed();z=vegetation(ims,lo,sz);soil(z)
 mats=[blade(z,i) for i in range(9)]
 col=bpy.data.collections.new(GM);bpy.context.scene.collection.children.link(col)
 data=np.load(WORK21/'grow.npz');v,f=data['v'],data['f']
 me=bpy.data.meshes.new('R183 全校 · 实际草根生长面')
 me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel())
 me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel())
 me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
 me.update(calc_edges=True)
 for key,attr in [('r183_radius','radius'),('r183_bed','bed')]:me.attributes.new(key,'FLOAT','FACE').data.foreach_set('value',data[attr].astype('f'))
 host=bpy.data.objects.new('R183 · 近地层随相机细化',me);col.objects.link(host)
 host['component_id']='R183/TURF';host['evidence']='inferred';host['r183_model']='world-metric ground habitat';host['r183_parent']=digest(MASTER20)
 g=bpy.data.node_groups.new('R183 · 叶层随距离和生境生长','GeometryNodeTree')
 for mode in ['INPUT','OUTPUT']:g.interface.new_socket(name='Geometry',in_out=mode,socket_type='NodeSocketGeometry')
 a=Graph(g);pair=a.pair;node=a.node;lt=a.lt;var=a.var;mul=a.mul;add=a.add;fade=a.fade
 geo=node('NodeGroupInput').outputs[0];out=node('NodeGroupOutput')
 cam=node('GeometryNodeInputActiveCamera')
 q=node('GeometryNodeObjectInfo','相机米制视距');q.transform_space='RELATIVE';pair(q,('Object',cam.outputs[0]))
 p=node('GeometryNodeInputPosition').outputs[0];dist=a.vec('DISTANCE',p,q.outputs['Location'])
 vigor,tall,duff,hue,shade,wear,wet,lawn=a.field(ims,lo,sz,p)
 r=a.attr('r183_radius');bed=a.attr('r183_bed')
 join=node('GeometryNodeJoinGeometry');pair(out,(0,join.outputs[0]))
 unique=pair(node('GeometryNodeSetID'),(0,geo),('ID',node('GeometryNodeInputIndex').outputs[0]))
 safe=[a.safe(p,j) for j in range(3)]
 common=lt(.5,add(bed,safe[2]))
 rate=[mul(vigor,add(.59,mul(bed,.54))),mul(vigor,add(.62,mul(bed,.49))),
       mul(tall,fade(vigor,.11,.82,.015,1.08)),mul(vigor,add(.09,mul(tall,.81)),add(.54,wet)),
       add(.019,mul(duff,add(.54,mul(wear,.96)))),mul(tall,tall,fade(vigor,.24,.79)),
       mul(fade(shade,.30,.71),fade(wet,.13,.72,.32,1.),fade(vigor,.028,.44),fade(lawn,.06,.25,1.,0.),fade(duff,.24,.82,.09,1.0))]
 rows=[]
 for j,(name,density,start,end,count) in enumerate(BANKS):
    catalog=bpy.data.collections.new('R183 · '+name+'原型')
    for k in range(count):catalog.objects.link(grow(j,k,mats))
    pts=node('GeometryNodeDistributePointsOnFaces','生长面 / '+name)
    pair(pts,('Mesh',unique.outputs[0]),('Selection',lt(dist,add(r,end+.1))),('Density',mul(density,add(1.,mul(bed,2.81 if j==0 else 1.23 if j==1 else .0)))),('Seed',18305+143*j))
    active=mul(common,safe[int(j in (2,3,5,6))],lt(dist,end),lt(var(j+118),rate[j]))
    bank=pair(node('GeometryNodeCollectionInfo',name),('Collection',catalog),('Separate Children',True),('Reset Children',True))
    inst=pair(node('GeometryNodeInstanceOnPoints',name),('Points',pts.outputs['Points']),('Selection',active),('Instance',bank.outputs[0]),('Pick Instance',True),('Instance Index',a.math('FLOOR',var(2811+j,0.,count-.001),0.)))
    rot=node('FunctionNodeRotateRotation');rot.rotation_space='LOCAL'
    spin=pair(node('FunctionNodeEulerToRotation'),(0,a.triple(0.,0.,var(j+278,-pi,pi))))
    pair(rot,('Rotation',pts.outputs['Rotation']),('Rotate By',spin.outputs[0]))
    hz=mul(fade(dist,start,end,1.,.009),var(j+831,.73,1.21))
    if j not in (4,6):hz=mul(hz,fade(vigor,.17,.92,.52,1.),fade(tall,.12,.8,.84,1.22))
    if j==6:hz=mul(hz,fade(vigor,.04,.47,.38,.85),fade(wet,.24,.82,.71,1.22))
    w=mul(var(191+j,.78,1.17),fade(dist,.85*end,end,1.,.009))
    pair(inst,('Rotation',rot.outputs[0]),('Scale',a.triple(w,mul(w,var(j+87,.87,1.12)),hz)))
    pair(join,(0,inst.outputs[0]))
    heights=[o.data['zmax']for o in catalog.objects]
    rows.append(dict(bank=j,layer=name,count=count,prototype_faces=sum(len(o.data.polygons)for o in catalog.objects),range_m=[start,end],median_top_m=float(np.median(heights)),max_density=density))
 a.layout(-2800,1550)
 host.modifiers.new(name='R183 · 多层实叶',type='NODES').node_group=g
 write(QC21/'草叶几何.json',rows);print(rows,flush=True)
 save21(BUNDLE)
if __name__=='__main__':build()
