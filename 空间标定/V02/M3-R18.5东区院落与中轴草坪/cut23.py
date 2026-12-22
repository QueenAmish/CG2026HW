import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
import bmesh
def key(v):
 # Compare metre coordinates to 0.1 mm as an unordered triangle. Source meshes use float32.
 x=np.rint(v.astype('f').astype('d')*10000).astype(np.int64)
 return np.sort((x[:,:,0]*1000000000039)^(x[:,:,1]*1000033)^(x[:,:,2]*20311),axis=1)
def patch(ob,row):
 j=row['id'];d=np.load(WORK/f'tile{j}.npz')
 me=ob.data;assert not ob.library and not me.library and me.users==1
 mat=ob.material_slots[0].material
 assert mat and mat.get('r183_terrain'),(j,mat)
 v=xyz(ob);me.calc_loop_triangles()
 n=len(me.loop_triangles);f=np.empty((n,3),'i');pi=np.empty(n,'i')
 me.loop_triangles.foreach_get('vertices',f.ravel());me.loop_triangles.foreach_get('polygon_index',pi)
 mi=np.empty(n,'i');me.loop_triangles.foreach_get('material_index',mi)
 cand=np.nonzero(np.isin(mi,d['slots']))[0]
 refs={tuple(h):int(t)for h,t in zip(key(v[f[cand]]),pi[cand])}
 def find(which):
    codes=key(d[which])
    return [refs.get(tuple(c),-1)for c in codes]
 full=find('all');cut=find('cut')
 miss=full.count(-1)+cut.count(-1)
 print('patch',j,ob.name,len(full),len(cut),'missing',miss,'poly',len(me.polygons),n,flush=True)
 if miss or len(set(full+cut))!=len(full+cut):
    np.savez_compressed(WORK/f'debug{j}.npz',v=v,f=f,mi=mi,pi=pi)
    print('matrix',str(ob.matrix_world),flush=True)
    return ['miss',j,miss]
 assert np.max(abs(np.asarray(ob.matrix_world)-np.eye(4)))<.00005
 bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
 assert all(len(bm.faces[x].verts)==3 for x in cut)
 for p in full:bm.faces[p].material_index=0
 subs=d['new'];kind=d['types'];owner=d['owners']
 def coord(v):return tuple(float(c)for c in np.asarray(v,dtype='f'))
 originals=[bm.faces[j]for j in cut]
 points={coord(v.co):v for q in originals for v in q.verts}
 cnt=0;skipped=0;loss=0.
 for tri,state,ix in zip(subs,kind,owner):
    corners=[]
    for v in tri:
        loc=coord(v)
        if loc not in points:points[loc]=bm.verts.new(loc)
        corners.append(points[loc])
    if len(set(corners))<3 or bm.faces.get(corners):
        skipped+=1;loss+=abs(float(np.cross(tri[1]-tri[0],tri[2]-tri[0])[2]))*.5;continue
    a=bm.faces.new(corners,originals[ix])
    a.material_index=0 if state else originals[ix].material_index
    a.smooth=originals[ix].smooth;cnt+=1
 bmesh.ops.delete(bm,geom=originals,context='FACES')
 assert loss<.003,(j,loss)
 bm.normal_update();bm.to_mesh(me);me.update();bm.free()
 ob['r185_site']=j;ob['r185_reassigned']=row['area'];ob['r185_split']=len(cut)
 return [j,len(full),len(cut),cnt,skipped,loss]
def fix(s,side):
 obs={str(cid(q)):q for q in s.objects}
 data=[]
 for r in read(QA/'场地分类.json'):
    if (r['id']>=309)!=(side=='local'):continue
    data.append(patch(obs[r['key']],r))
 return data
def env():
 s=op(was(GEO))
 results=fix(s,'env')
 retired=[]
 for o in s.objects:
    if cid(o)in ('CAMPUS/R06/ENTRY/000129','CAMPUS/R06/HUAISHI/CURB'):
        o.hide_render=True;o.hide_viewport=True;o['r185_replaced']='curved forecourt';retired.append(cid(o))
 assert len(retired)==2
 assert not any(r[0]=='miss' for r in results)
 save23(GEO)
 write(QA/'共享地表实装.json',dict(tiles=results,retired=retired))
if __name__=='__main__':env()
