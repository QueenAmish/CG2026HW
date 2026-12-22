import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector25 import *
import shutil,bmesh
from mathutils import Vector
from cut23 import key
from hold24 import isolate
from facade23 import finish
src=read(SCR/'base.json.gz')['objects']
def finalpath(p):return OUT/p.relative_to(OUT24)
def finishfile(p):
 if p.exists():assert p.stat().st_nlink==1 and p.resolve().is_relative_to(OUT.resolve())
 save(p,False)
def terrain(s,i):
 row=src[i];o=next(o for o in s.objects if str(cid(o))==row['k'])
 m=o.data
 assert not o.library and not m.library and not o.get('r187_cut') and np.max(abs(np.array(o.matrix_world)-np.eye(4)))<.0001
 ref=np.load(SCR/row['file']);d=np.load(SCR/f'cut{i}.npz')
 ids=d['changed'].astype(int)
 names={int(b):j for j,b in enumerate(ref['pi'])}
 shape=ref['t'][[names[j]for j in ids]]
 m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
 face=np.empty(len(f),'i');m.loop_triangles.foreach_get('polygon_index',face)
 v=xyz(o);p=v[f]
 keep=np.where((p[:,:,0].min(1)<40)&(p[:,:,0].max(1)>-105)&(p[:,:,1].min(1)<84)&(p[:,:,1].max(1)>20))[0]
 markers={tuple(h):int(face[j])for j,h in zip(keep,key(p[keep]))}
 ix=[markers.get(tuple(h),-1)for h in key(shape)]
 assert min(ix)>=0 and len(ix)==len(set(ix)),(i,min(ix),len(ix))
 bm=bmesh.new();bm.from_mesh(m);bm.faces.ensure_lookup_table()
 old={n:bm.faces[j]for n,j in zip(ids,ix)}
 assert all(len(a.verts)==3 for a in old.values())
 def point(x):return tuple(float(t)for t in np.asarray(x,'f'))
 aligned={point(a.co):a for t in old.values()for a in t.verts}
 valid=0;bad=0
 for polys,refs in [(d['t'],d['source']),(d['side'],d['side_source'])]:
    for poly,parent in zip(polys,refs):
        verts=[]
        for a in poly:
            ref=point(a)
            if ref not in aligned:aligned[ref]=bm.verts.new(ref)
            verts.append(aligned[ref])
        if len(set(verts))<len(verts)or bm.faces.get(verts):
            bad+=1;continue
        prior=old[parent];add=bm.faces.new(verts,prior);add.material_index=prior.material_index;add.smooth=False if len(verts)==4 else prior.smooth
        valid+=1
 assert bad==0,(i,bad)
 bmesh.ops.delete(bm,geom=list(old.values()),context='FACES')
 bm.normal_update();bm.to_mesh(m);bm.free();m.update()
 o['r187_cut']=len(ids);o['r187_floor_count']=valid
 print('grade',i,len(ids),valid,flush=True)
def mask(linked):
 changed=[]
 for ob in list(bpy.data.objects):
    k=str(cid(ob))
    if ob.library or not k.startswith(('R185/MASK/new/','R185/MASK/short/')):continue
    i=int(k[-1]);d=np.load(SCR/f'margin{i}.npz')
    m=ob.data;v=xyz(ob);m.calc_loop_triangles()
    t=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',t.ravel())
    assert np.max(abs(np.asarray(ob.matrix_world)-np.eye(4)))<.000001
    m.clear_geometry();m.from_pydata(np.r_[v,d['v']].tolist(),[],np.r_[t,d['f']+len(v)].tolist());m.update()
    ob['r187_guard']=len(d['f']);changed.append(k)
 assert len(changed)==(2 if linked else 1),changed
def pave(s):
 col=bpy.data.collections.new('R18.7 · 史达理堂与十友堂 · 入口及接道');s.collection.children.link(col)
 mats=[]
 for j,h in enumerate(['655d50','b1a698','b8ac9c','ad9f8c','988e7b']):
    m=finish('granite',h);m.name='R187 · 花岗石道板 '+str(j);del m['r185_basis'];m['r187_evidence']='inferred';mats.append(m)
 pieces=read(SCR/'flagstones.json.gz');q=0
 for rec in read(REPORT/'门前五路.json'):
    v=[];f=[];mi=[];lab=[]
    for k,d,points in pieces[q:q+rec['subpanels']]:
        n=len(points);j=len(v);v.extend(points);v.extend([[x,y,z-d]for x,y,z in points]);f.extend([list(range(j,j+n)),list(range(j+2*n-1,j+n-1,-1))])
        for a in range(n):
            b=(a+1)%n;f.append([j+a,j+a+n,j+b+n,j+b])
        mi.extend([k]*(n+2));lab.extend([1]+[0]*(n+1))
    q+=rec['subpanels']
    name=rec['key'];code,side=name.split('-')
    me=bpy.data.meshes.new(('史达理堂'if code=='000005'else '十友堂')+dict(east='东阶',north='北阶',west='西阶')[side]+' · 顺坡接道')
    me.from_pydata(v,[],f);me.update()
    for m in mats:me.materials.append(m)
    me.polygons.foreach_set('material_index',np.array(mi,'i'));me.polygons.foreach_set('use_smooth',np.zeros(len(f),'?'))
    me.attributes.new('r187_paver_top','BOOLEAN','FACE').data.foreach_set('value',np.array(lab,bool))
    me.validate();me.update()
    ob=bpy.data.objects.new(me.name,me);col.objects.link(ob)
    ob['component_id']='R187/ENTRY/'+name;ob['part_id']='SYSU-SC-DRAFT-PART-'+code;ob['entity_id']='SYSU-SC-DRAFT-BLDG-'+code;ob['geometry_revision']='SYSU-SC-DRAFT-GEOM-'+code+'-R001'
    ob['display_revision']='R18.7';ob['evidence']='inferred'
 assert q==len(pieces)
def green(s):
 by={str(cid(o)):o for o in s.objects}
 for row in read(REPORT/'门阶避让.json'):
    ob=by[row['key']];v=xyz(ob);ix=row['ids']
    assert len(v)==row['size']and np.max(abs(v[ix]-row['xy']))<.0001
    if ob.data.library or ob.data.users>1:ob.data=ob.data.copy()
    attr=ob.data.attributes['plant_scale']
    for j in ix:attr.data[j].vector=(0.,0.,0.)
    ob['r187_lanes']=len(ix);ob.data.update()
def run(what):
 p={'land':active24(GEO),'short':active24(GROUNDCOVER),'shrubs':active24(GREEN),'mass':OUT24/'装配/原位体量与屋面.blend'}[what]
 s=op(p)
 if what=='land':terrain(s,36)
 if what=='mass':
    before=[o for o in bpy.data.objects if any(str(cid(o))=='SYSU/R172/'+k+'/body' for k in CODES)]
    assert len(before)==2
    for o in before:o.hide_render=True;o.hide_viewport=True;o['r187_replaced']=True
 if what=='short':mask(True)
 if what=='shrubs':green(s)
 finishfile(finalpath(p))
if __name__=='__main__':
 for what in sys.argv[sys.argv.index('--')+1:]:run(what)
