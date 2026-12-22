import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from herb21 import *
from mathutils import Vector
import grass21 as base
ALLOW={m['name'] for m in read(WORK21/'before.json.gz')['materials']}
def ground(m,soil):
 if m.name not in ALLOW:return
 if m.library or not m.node_tree:return
 if not any(k in m.name for k in ('R17 · 校园土草过渡','南庭土草','湿岸绵延','季润裸地与草底 · 局部花植','R182 · 树床')):return
 g=m.node_tree;out=next(n for n in g.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
 prev=out.inputs[0].links[0].from_node
 target=out.inputs[0]
 if '湿岸绵延'in m.name:
    # Preserve the solid wet edge and its mask.
    assert prev.type=='GROUP'
    g=prev.node_tree;last=next(n for n in g.nodes if n.type=='GROUP_OUTPUT'and n.is_active_output)
    prev=last.inputs[0].links[0].from_node
    target=prev.inputs[2]
    assert prev.type=='MIX_SHADER'
 elif '南庭土草'in m.name or '季润裸地'in m.name:
    assert prev.type=='MIX_SHADER',(m.name,prev.type)
    target=prev.inputs[1]
 n=groupref(g,soil,target.node.location.x-300,target.node.location.y+472)
 n.label='R18.3 · 同源地表'
 g.links.new(n.outputs[0],target)
 m['r183_terrain']='shared_habitat';m['r183_prev_tint']=colorstr(m.diffuse_color);m.diffuse_color=colarr(TONE)
 return True
def pieces(s,p,soil):
 mats=[m.name for m in bpy.data.materials if ground(m,soil)]
 changes=[]
 for o in s.objects:
    k=str(cid(o))
    if o.type!='MESH' or o.library or not k.startswith(('CAMPUS/TERRAIN/','R15/CITY/GROUND/','CAMPUS/R17/EXTRA','R171/162/SITE')):continue
    for j,sl in enumerate(o.material_slots):
        m=sl.material
        if not (m and m.get('r183_terrain')):continue
        old=o.data.materials[j]
        if old==m:continue
        assert not o.data.library and sl.link=='OBJECT',(k,j,o.data.library)
        if o.data.users>1:
            other=[u for u in bpy.data.objects if u.data==o.data and u!=o]
            assert all(u.material_slots[j].link=='OBJECT'and u.material_slots[j].material==m for u in other),(k,len(other))
        if old and not old.library:old.use_fake_user=True
        changes.append((k,j,old.name if old else None,m.name))
        o.data.materials[j]=m
 print('terrain',p.name,len(mats),len(changes),flush=True)
 return dict(materials=mats,mesh_slot_changes=changes)
def libraries():
 for p in [ENV21,ROADS21]:
    s=base.op(REL/'装配'/p.name)
    z,soil=link(p)
    record=pieces(s,p,soil);assert record['materials']
    save21(p)
    write(QC21/(p.stem+'.json'),record)
def stubble(s,z):
 host=next(o for o in s.objects if cid(o)=='R171/TURF/DISPERSION')
 g=next(m.node_group for m in host.modifiers if m.type=='NODES'and m.node_group.get('r182_avoid'))
 assert not g.library
 a=Graph(g)
 ims=[next(i for i in bpy.data.images if i.name=='R183 '+k)for k in ['zone','aux']]
 d=np.load(WORK21/'field.npz');p=a.node('GeometryNodeInputPosition').outputs[0]
 vigor,tall,duff,hue,shade,wear,wet,lawn=a.field(ims,d['low'],d['size'],p)
 # Keep the exact exclusion tests of the source, including all route ends.
 plants=[n for n in g.nodes if n.bl_idname=='GeometryNodeInstanceOnPoints']
 assert len(plants)==3
 for j,n in enumerate(plants):
    prior=n.inputs['Selection'].links[0].from_socket
    if '腐' in n.label or '落叶'in n.label:
        acceptance=a.fade(duff,.06,.7,.34,1.)
    else:
        acceptance=a.mul(a.fade(vigor,.034,.92,.009,.818),a.fade(tall,.02,.9,1.,.67))
        orig=n.inputs['Scale'].links[0].from_socket
        gain=a.mul(a.fade(vigor,.04,.86,.25,.945),a.fade(lawn,.05,.87,1.,.74))
        a.pair(n,('Scale',a.vec('MULTIPLY',orig,a.triple(1.,1.,gain))))
    a.pair(n,('Selection',a.mul(prior,a.lt(a.var(947+j),acceptance))))
 a.layout(-4900,-3440);g['r183_habitat']=True
 count=0;live=set()
 imported={}
 bank=[]
 for nd in list(g.nodes):
    if nd.bl_idname!='GeometryNodeCollectionInfo':continue
    port=nd.inputs['Collection'];original=port.default_value
    if not original or not any(str(cid(o)).startswith('R171/TURF/HABIT/') for o in original.objects):continue
    updated=bpy.data.collections.new('R183 · 调整旧株 '+original.name)
    for item in original.objects:
        obj=item.copy();obj.data=item.data.copy()
        for j,m in enumerate(obj.data.materials):
            if m and m.name.startswith('R17.1 · 短叶'):
                if m not in imported:imported[m]=m.copy()
                obj.data.materials[j]=imported[m]
        updated.objects.link(obj);bank.append(obj)
    port.default_value=updated
 for ob in bank:
    me=ob.data;assert not me.library
    count+=1
    q=np.empty((len(me.vertices),3),'f');me.vertices.foreach_get('co',q.ravel())
    blades=q.reshape(int(me['blades']),-1,3,3)
    rng=np.random.default_rng(99861+count)
    mid=blades[:,:,1:2,:].copy()
    t=np.linspace(0.,1.,blades.shape[1])[None,:,None,None]
    w=rng.uniform(.36,.73,(len(blades),1,1,1))*(1.-.59*t**4)
    blades[:]=mid+(blades-mid)*w
    blades[:,:,:,:2]+=rng.normal(0.,.006,(len(blades),1,1,2))*t**1.87
    me.vertices.foreach_set('co',q.ravel());me.update()
    live.update([m for m in me.materials if m and m.name.startswith('R17.1 · 短叶')])
 for m in live:
    assert not m.library
    tree=m.node_tree;orig=[n for n in tree.nodes if n.type in ('BSDF_PRINCIPLED','BSDF_TRANSLUCENT','BSDF_DIFFUSE')and n.inputs[0].links]
    if not orig:continue
    b=groupref(tree,z,-620,-985)
    for j,n in enumerate(orig):
        old=n.inputs[0].links[0].from_socket
        x,y=n.location;col=mix(tree,.39,old,b.outputs[0],x-315,y-412-255*j)
        value=mix(tree,.27,col,old,x-124,y-819-235*j,'MULTIPLY')
        tree.links.new(value,n.inputs[0])
        if n.type=='BSDF_PRINCIPLED':n.inputs['Specular IOR Level'].default_value=.13
 print('stubble',count,len(live),flush=True)
 assert count==48
 return dict(prototypes=count,materials=len(live))
def scene(i):
 from cams21 import CAMS
 p=dest(i);before=PANELS[i-1]if i else MASTER20
 # Rebuild each scene from its own archived input, resolving dependencies at the new destination.
 assert p.resolve().is_relative_to(DIST)
 if digest(p)!=digest(before):shutil.copyfile(before,p)
 s=base.op(p)
 with bpy.data.libraries.load(str(BUNDLE),link=True)as (l,r):
    r.collections=[GM];r.node_groups=[ZONE,SOIL]
 z,soil=r.node_groups;col=r.collections[0]
 col.library.filepath='//'+os.path.relpath(BUNDLE,p.parent).replace(os.sep,'/')
 s.collection.children.link(col)
 record=pieces(s,p,soil)
 record.update(stubble(s,z))
 cams=bpy.data.collections.new('R18.3 · 全校草层复核');s.collection.children.link(cams)
 for k,(a,b,lens,_)in CAMS.items():
    ca=bpy.data.cameras.new('草下 · '+k);ca.lens=lens;ca.clip_start=.027;ca.clip_end=4200.
    ob=bpy.data.objects.new(ca.name,ca);ob.location=a;ob.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('-Z','Y').to_euler()
    ob['component_id']='R183/CAM/'+k;ob['evidence']='inferred';cams.objects.link(ob)
 s['r183_edition']='R18.3';s['r183_parent']=digest(before);s['r183_approval']='display_only'
 s.view_layers[0].update()
 print('inputs',len(bpy.data.libraries),[l.filepath for l in bpy.data.libraries if l.is_missing],flush=True)
 save21(p)
 write(QC21/f'装配{i}.json',record)
if __name__=='__main__':
 for task in sys.argv[sys.argv.index('--')+1:]:
    if task=='libs':libraries()
    else:scene(int(task))
