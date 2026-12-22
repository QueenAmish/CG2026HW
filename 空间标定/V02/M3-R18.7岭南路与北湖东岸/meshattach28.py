import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
from surgery28 import single
from cut23 import key
import bmesh
def storepart(file,do):
 dest=LIB/file
 assert dest.is_file() and dest.stat().st_nlink==1
 s=op(dest);s.view_layers[0].update();r=do(s)
 tmp=dest.with_name('live28-'+dest.name)
 assert not tmp.exists()or tmp.stat().st_nlink==1
 saved(tmp);os.replace(tmp,dest)
 return r
def terrain(s):
 by={str(cid(o)):o for o in s.objects};rec=[]
 for row in read(TALK/'网球场替换.json'):
    o=by[row['key']];me=o.data
    assert not o.library and not me.library and not o.hide_render
    prior={u['key']:u for u in read(TRACE/'219地形改接.json')}
    projected=prior[row['key']]['final']if row['key']in prior else row['source_count']
    assert len(me.polygons)==projected,(row,len(me.polygons),projected)
    if row['hold_all']:
        o.hide_render=True;o.hide_viewport=True;o['r189_retired_tennis']=row['cut']
        rec.append(dict(key=str(cid(o)),moved_out=True,before=len(me.polygons),after=len(me.polygons)))
        continue
    d=np.load(SR/('replace%d.npz'%row['index']));v=xyz(o)
    assert np.max(abs(np.asarray(o.matrix_world)-np.eye(4)))<.00001
    me.calc_loop_triangles();f=np.empty((len(me.loop_triangles),3),'i');p=np.empty(len(f),'i')
    me.loop_triangles.foreach_get('vertices',f.ravel());me.loop_triangles.foreach_get('polygon_index',p)
    rows={tuple(t):j for t,j in zip(key(v[f]),p)};ids=[rows[tuple(i)]for i in key(d['drop'])]
    assert len(ids)==len(set(ids))and all(len(me.polygons[i].vertices)==3 for i in ids)
    bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table();orig=[bm.faces[i]for i in ids];keep=set()
    pool={tuple(v.co):v for t in orig for v in t.verts};lost=0.;made=0;before=len(me.polygons)
    for tri,k in zip(d['v'],d['owners']):
        sel=[]
        for u in tri:
            pt=tuple(map(float,u.astype('f')))
            if pt not in pool:pool[pt]=bm.verts.new(pt)
            sel.append(pool[pt])
        if len(set(sel))<3:
            lost+=.5*abs(np.cross(tri[1]-tri[0],tri[2]-tri[0])[2]);continue
        cur=bm.faces.get(sel)
        if cur is not None:
            assert cur in orig;keep.add(cur);continue
        front=bm.faces.new(sel,orig[k]);front.material_index=orig[k].material_index;front.smooth=orig[k].smooth;made+=1
    assert lost<.001
    removed=[t for t in orig if t not in keep]
    bmesh.ops.delete(bm,geom=removed,context='FACES');bm.normal_update();bm.to_mesh(me);bm.free();me.update()
    assert len(me.polygons)==before+made-len(removed)
    rec.append(dict(key=str(cid(o)),before=before,after=len(me.polygons),deleted=len(removed),cut=row['cut'],lost=lost,moved_out=False))
    o['r189_tennis_works']=row['cut']
    print(rec[-1],flush=True)
 holds=[]
 for k,o in by.items():
    if k.startswith('R17/SPORT/way-658734217/'):
        o.hide_render=True;o.hide_viewport=True;o['r189_replaced']=True;holds.append(k)
 assert len(holds)==5
 g=read(SR/'host.json');me=bpy.data.meshes[g['name']]
 assert not me.library
 d=np.load(SR/'height8.npz')
 for j,pt,old,z in zip(d['iv'],d['xy'],d['old'],d['new']):
    v=me.vertices[int(j)]
    assert np.linalg.norm(np.array(v.co)-[pt[0],pt[1],old])<.0001,(j,v.co,pt)
    v.co.z=z
 me['r189_grade']=len(d['iv']);me.update()
 return dict(touched=rec,holds=holds,earthwork=len(d['iv']))
def patches(s):
 changes={}
 for o in bpy.data.objects:
    if o.library or not str(cid(o)).startswith(('R185/MASK/new/','R185/MASK/short/')):continue
    m=o.data
    assert not m.library
    if o.get('r189_ext_353'):continue
    v=xyz(o);j=int(cid(o)[-1])
    m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
    for tag in ['353','tennis']:
        d=np.load(TEMP/(tag+'guard%d.npz'%j))
        f=np.r_[f,d['f']+len(v)];v=np.r_[v,d['v']];o['r189_ext_'+tag]=len(d['f'])
    m.clear_geometry();m.from_pydata(v.tolist(),[],f.tolist());m.update()
    changes[str(cid(o))]=len(f)
 assert len(changes)>=1
 return changes
def shrubs(s):
 by={str(cid(o)):o for o in s.objects}
 n=0
 for r in read(TRACE/'tennis避让.json'):
    assert r['lib']=='岭南林下.blend'
    o=by[r['key']];j=r['j']
    assert np.linalg.norm(np.array(o.matrix_world@o.data.vertices[j].co)-r['pos'])<.0001
    o.data.attributes['plant_scale'].data[j].vector=(0.,0.,0.)
    n+=1
 return n
if __name__=='__main__':
 for mode in sys.argv[sys.argv.index('--')+1:]:
    if mode=='earth':write(TALK/'网球地形.json',storepart('南校园地表与景观.blend',terrain))
    if mode=='grass':write(TALK/'排除面.json',storepart('校园地被生境R183.blend',patches))
    if mode=='grove':write(TALK/'门口锚点.json',dict(count=storepart('岭南林下.blend',shrubs)))
    if mode=='hall':single('hall')
