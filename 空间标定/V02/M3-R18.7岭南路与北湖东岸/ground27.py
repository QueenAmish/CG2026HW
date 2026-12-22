import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector27 import *
from cut23 import key
import bmesh
folder=next((SCHOOLS/'批次29').glob('000103*'))
def safe_lib(fn,author):
 s=op(PREV/'装配'/fn);s.view_layers[0].update()
 author(s)
 path=LIB/fn;tmp=LIB/('R189-'+fn)
 saved(tmp)
 if path.exists() and path.stat().st_nlink>1:
    assert path.samefile(PREV/'装配'/fn)
 assert tmp.resolve().parent==LIB.resolve() and path.resolve().parent==LIB.resolve()
 os.replace(tmp,path)
 h=read(TRACE/'只读库.json');h.pop('装配/'+fn,None);write(TRACE/'只读库.json',h)
def ground(s,numbers=(48,55),prefix=''):
 by={str(cid(o)):o for o in s.objects}
 sel=read(TEMP/'base.json.gz')['ground'];rec=[]
 for i in numbers:
    d=np.load(TEMP/f'{prefix}cut_{i}.npz');k=sel[i]['k'];obj=by[k];me=obj.data
    assert not obj.library and not me.library and np.max(abs(np.asarray(obj.matrix_world)-np.eye(4)))<.0001
    me.calc_loop_triangles();f=np.empty((len(me.loop_triangles),3),'i');p=np.empty(len(f),'i')
    me.loop_triangles.foreach_get('vertices',f.ravel());me.loop_triangles.foreach_get('polygon_index',p)
    vv=xyz(obj);ix={tuple(h):j for h,j in zip(key(vv[f]),p)}
    orig=[ix[tuple(h)]for h in key(d['drop'])];assert len(orig)==len(set(orig))
    bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
    fs=[bm.faces[j]for j in orig];assert all(len(face.verts)==3 for face in fs)
    points={tuple(v.co):v for t in fs for v in t.verts};before=len(me.polygons);count=0;lost=0;preserve=set()
    for tri,u in zip(d['v'],d['owners']):
        ad=[]
        for v in tri:
            pt=tuple(map(float,v.astype('f')))
            if pt not in points:points[pt]=bm.verts.new(pt)
            ad.append(points[pt])
        if len(set(ad))==3 and bm.faces.get(ad)==fs[u]:
            preserve.add(fs[u]);continue
        if len(set(ad))<3:
            area2=abs(np.cross(tri[1]-tri[0],tri[2]-tri[0])[2])
            span=np.linalg.norm(np.roll(tri,1,axis=0)-tri,axis=1).max()
            assert area2/max(span,1e-10)<float(np.spacing(np.float32(np.abs(tri).max())))*1.01
            lost+=area2*.5;continue
        assert not bm.faces.get(ad),'unexpected duplicate face'
        face=bm.faces.new(ad,fs[u]);face.smooth=fs[u].smooth;face.material_index=fs[u].material_index;count+=1
    print('small slivers',lost,len(preserve),flush=True)
    assert lost < .001 and np.all(np.isfinite(d["v"]))
    fs=[a for a in fs if a not in preserve]
    bmesh.ops.delete(bm,geom=fs,context='FACES');bm.normal_update();bm.to_mesh(me);bm.free();me.update()
    obj['r189_panel']=i
    rec.append(dict(key=k,old=before,final=len(me.polygons),removed=len(orig),added=count,lost=float(lost),mat=me.materials[0].name))
    print('land',rec[-1],flush=True)
 write(TRACE/((prefix or '219')+'地形改接.json'),rec)
def guard(shared,extras=()):
 n=0
 for o in list(bpy.data.objects):
    if o.library or not str(cid(o)).startswith(('R185/MASK/new/','R185/MASK/short/')):continue
    j=int(cid(o)[-1]);d=np.load(TEMP/f'guard{j}.npz')
    m=o.data;v=xyz(o)
    m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
    assert np.max(abs(np.asarray(o.matrix_world)-np.eye(4)))<.0001
    vv=np.r_[v,d['v']];ff=np.r_[f,d['f']+len(v)]
    for extra in extras:
        q=np.load(TEMP/f'{extra}guard{j}.npz');ff=np.r_[ff,q['f']+len(vv)];vv=np.r_[vv,q['v']];o['r189_avoid_'+extra]=len(q['f'])
    m.clear_geometry();m.from_pydata(vv.tolist(),[],ff.tolist());m.update()
    o['r189_mask']=len(d['f']);n+=1
 assert n==(2 if shared else 1),n
def retire(s):
 ob=next(o for o in s.objects if str(cid(o))=='SYSU/R172/000103/body')
 ob.hide_render=True;ob.hide_viewport=True;ob['r189_replaced']=True
def green(s):
 by={str(cid(o)):o for o in s.objects};records=read(TRACE/'219避让.json')
 for q in records['drop']+records['shift']:
    assert q['lib']=='岭南林下.blend';ob=by[q['key']];j=q['j']
    if ob.data.library or ob.data.users>1:ob.data=ob.data.copy()
    assert np.linalg.norm(np.array(ob.matrix_world@ob.data.vertices[j].co)-q['pos'])<.00012
    ob.data.attributes['plant_scale'].data[j].vector=(0.,0.,0.);ob['r189_clear']=ob.get('r189_clear',0)+1
 print('held',len(records['drop'])+len(records['shift']))
def tank():
 s=op(folder/'scene.blend')
 o=next(o for o in s.objects if str(cid(o))=='219/site.patch')
 d=np.load(TEMP/'patch.npz');m=o.data;matrix=np.array(o.matrix_world.inverted())
 v=d['v']@matrix[:3,:3].T+matrix[:3,3];m.clear_geometry();m.from_pydata(v.tolist(),[],d['f'].tolist());m.update()
 m.polygons.foreach_set('material_index',d['mi']);m.polygons.foreach_set('use_smooth',np.zeros(len(d['f']),'?'))
 m.validate();m.update()
 assert np.max(np.abs(xyz(o)-d['v']))<.00015
 # Match the adjacent turf at the garden strip. Use a self-contained copy of the already packed material.
 name=read(TRACE/'219地形改接.json')[0]['mat']
 with bpy.data.libraries.load(str(LIB/'南校园地表与景观.blend'),link=False)as (src,dest):
    assert name in src.materials
    dest.materials=[name]
 m.materials[0]=dest.materials[0];o['r189_patch']=len(m.polygons)
 print('patch',len(m.polygons),flush=True)
 assert all(not q.is_missing for q in bpy.data.libraries)
 destpath=LIB/'新增入图库/SCX000103.blend'
 assert not destpath.exists() or destpath.stat().st_nlink==1
 save(destpath,True)
if __name__=='__main__':
 for what in sys.argv[sys.argv.index('--')+1:]:
    if what=='tank':tank()
    else:
        n,method={'terrain':('南校园地表与景观.blend',ground),'turf':('校园地被生境R183.blend',lambda s:guard(True)),'mass':('原位体量与屋面.blend',retire),'green':('岭南林下.blend',green)}[what];safe_lib(n,method)
