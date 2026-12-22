from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context199 import *
from origin196 import camlog
from probe19 import Surface,groups,xyz
def node_dump(g):
 def vec(v):
    if type(v) in (int,bool,float,str):return v
    if hasattr(v,'name'):return v.name
    if v is None:return None
    return list(v)
 return {n.name:[n.bl_idname,n.label,getattr(n,'operation',''),[(k.name,k.identifier,vec(getattr(k,'default_value',None)),[j.from_node.name+'|'+j.from_socket.name for j in k.links])for k in n.inputs if k.is_linked or k.enabled],getattr(getattr(n,'node_tree',None),'name','')]for n in g.nodes}
def run():
 sig=sha(M8)
 assert sig==s198==read8('交付汇总')['sha']==read8('总图独立回读')['sha']
 q=read8('细部实面复核')
 assert not q['intersections'] and not any(a[2]for a in q['roads']+q['paving'])
 s=openfile(M8);note('opened',s.name)
 cams=camlog(s);h=Surface(s)
 surf=[];ground=[];sold=[]
 for o,k,b,_ in h.sources:
    if k not in ('soil','road','paving'):continue
    if not o.data.polygons:continue
    surf.append([o.name,k,b,[m.name if m else ''for m in o.data.materials]])
    v=xyz(o);m=o.data;m.calc_loop_triangles()
    faces=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',faces.ravel())
    if not len(faces):continue
    t=v[faces];normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    fl=t[normal[:,2]>.00005]
    if len(fl): (ground if k=='soil'else sold).append(fl.astype('f'))
 stash('surfaces',surf)
 for label,rows in [('green',ground),('road',sold)]:np.save(T9/(label+'.npy'),np.vstack(rows))
 note('surface',len(surf))
 mats={};gn={};trees=[];points=[];objects=[];extras=[];L=groups(s)
 for obj in read(job/'field.json'):
    ob=s.objects[obj['name']];m=ob.data;w=xyz(ob);m.calc_loop_triangles();a=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',a.ravel())
    np.savez(T9/('field'+str(obj['index'])+'.npz'),v=w,f=a,mat=np.array(ob.matrix_world))
    for md in ob.modifiers:
        if md.type=='NODES':gn[md.node_group.name]=node_dump(md.node_group)
 for ob in s.objects:
    if ob.type!='MESH'or ob.hide_render:continue
    m=ob.data
    if not len(m.polygons)and len(m.vertices):
        idx=len(points);v=xyz(ob);points.append(v)
        row=[ob.name,key(ob),L.get(ob,''),len(v),list(m.attributes.keys()),idx]
        objects.append(row)
    elif ('主干'in ob.name or ob.get('r194_role')=='trunk'or any('树皮' in t.name for t in m.materials if t))and len(m.vertices)>100:
        v=xyz(ob);p=v[v[:,2]<v[:,2].min()+.67];b=bounds(ob)
        trees.append([ob.name,key(ob),b,p.min(0),p.max(0),len(p)])
        if '主干' in ob.name or ('古榕形' in ob.name and '枝上'not in ob.name):
            vv=v[v[:,2]<v[:,2].min()+1.39]
            extras.append([ob.name,len(vv)]);np.save(T9/f'trunk{len(extras)-1}.npy',vv)
 for m in bpy.data.materials:
    if m.get('r198_layer')=='soil' and m.node_tree:mats[m.name]=node_dump(m.node_tree)
 for n in bpy.data.node_groups:
    if any(p in n.name for p in ['R183 · 承托','R182 · 根颈','R17 · CC0 土']):mats[n.name]=node_dump(n)
 stash('mat',mats);stash('gn',gn);stash('objects',objects);stash('trees',trees);stash('rootset',extras)
 np.savez_compressed(T9/'pts.npz',*points)
 save9('原位预审',dict(base=sig,scope='R19.8 · 原 14 区范围',roads=len(q['roads']),trips=read8('室内漫游核验')['camera_samples'],cameras=cams['collections'],soil=len(ground),paving=len(sold),meshes=len(objects),trees=len(trees),lightwell=read8('窗洞内外及接校道复测')['windows']))
 note('done',len(mats),len(gn),len(objects),len(trees))
if __name__=='__main__':run()
