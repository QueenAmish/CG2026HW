from pathlib import Path
import sys,types,bpy,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths19 import *
def clear(s,rows,report):
 a=np.vstack([np.array(r['pts'])[:-1] for r in rows]);b=np.vstack([np.array(r['pts'])[1:] for r in rows])
 lo=np.minimum(a,b);hi=np.maximum(a,b);dg=bpy.context.evaluated_depsgraph_get()
 blockers=[];tests=0;g=groups(s)
 for o in s.objects:
    if o.type!='MESH' or o.hide_render or not o.data.polygons:continue
    if '林木'in g.get(o,'')or'地被'in g.get(o,'')or '林缘'in g.get(o,''):continue
    u,v,w,x,y,z=bounds(o)
    ix=np.flatnonzero((lo[:,0]<x)&(lo[:,1]<y)&(hi[:,0]>u)&(hi[:,1]>v)&(hi[:,2]+1.64>w)&(lo[:,2]+.83<z))
    if not ix.size:continue
    mat=o.matrix_world.inverted_safe();tree=BVHTree.FromObject(o,dg)
    for k in ix:
        for alt in (.84,1.63):
            p=mat@Vector(a[k]+[0,0,alt]);q=mat@Vector(b[k]+[0,0,alt]);tests+=1
            v=q-p
            if v.length<1e-7:continue
            co,no,idx,d=tree.ray_cast(p,v.normalized(),v.length)
            if co is not None:blockers.append([int(k),alt,key(o),list(o.matrix_world@co)])
 report['crossings']=blockers;report['static_segments']=len(a);report['mesh_tests']=tests
 note('clearance',len(a),tests,len(blockers),blockers[:2])
def validate():
 report={}
 s=openfile(final)
 assert not bpy.data.libraries
 assert not [i for i in bpy.data.images if i.source=='FILE'and not i.packed_file]
 assert not [o for o in bpy.data.objects if o.is_missing]
 assert not [o for o in s.objects for n in o.modifiers if n.type=='NODES' and not n.node_group]
 report['textures']=len([i for i in bpy.data.images if i.packed_file])
 report['total_faces']=sum(len(o.data.polygons)for o in s.objects if o.type=='MESH')
 report['total_objects']=len(s.objects)
 assert set(pid(o)for o in s.objects if o.type=='MESH' and pid(o))==targets
 report['outside_lights']=[o.name for o in s.objects if o.type=='LIGHT'and pid(o)and pid(o)not in targets]
 assert [s.get('origin_east_m'),s.get('origin_north_m'),s.get('h0_display_m')]==read(QA/'坐标锁定.json')['origin']
 same=read(QA/'repair-控制点.json');mapping={key(o):o for o in s.objects}
 diffs=[]
 for k,r in same.items():
    o=mapping[k];v=xyz(o)
    assert len(v)==r['n']
    delta=float(abs(v[[0,len(v)//2,-1]]-np.array(r['points'])).max())
    if o.get('r191_trim') and k in ('R186/AXIS/leaf','R186/AXIS/branches'):
        report.setdefault('pruned',{})[k]=delta
        src=np.load(TMP/(k.split('/')[-1]+'.npz'))['v']
        old=(src[:,:2]-S)@np.array([E,N]).T
        new=(v[:,:2]-S)@np.array([E,N]).T
        changed=np.abs(old[:,1])<8
        assert np.max(abs(v[~changed]-src[~changed]))<.0001
        assert np.max(abs(v[changed,2]-src[changed,2]))<.16 and np.max(abs(new[changed]-old[changed]))<.31
        for sx in (-1,1):
            for sy in (-1,1):
                ii=changed&(sx*old[:,0]>0)&(sy*old[:,1]>0)
                assert np.sum(ii)>0
                if k.endswith('branches'):
                    base=ii&(src[:,2]<src[ii,2].min()+.015)
                    assert np.max(abs(v[base]-src[base]))<.007
    else:diffs.append(delta)
 report['anchor_samples']=3*len(diffs);report['anchor_max_m']=max(diffs)
 assert max(diffs)<.01
 note('control',report)
 surf=Surface(s)
 rows=sections(s,surf)
 report['sections']={k:{i:x for i,x in r.items()if i!='trace'}for k,r in rows.items()}
 assert all(not r['soil']and not r['missing'] and r['peak']<.18 for r in rows.values())
 data=read(QA/'树冠与林缘.json')
 foot=[];fc=[]
 for kind,j,x,host,face,scale in data['insert']:
    z,k,m,index,slot=surf.hit(x[0],x[1]);foot.append(abs(z-x[2]))
    if k!='soil' or m!=host:fc.append((kind,m,x))
 report['bed_roots']=len(foot);report['bed_delta_m']=max(foot);report['bed_inconsistent']=len(fc)
 assert max(foot)<.03 and not fc
 target=bpy.data.texts['中央草坪巡览.py'];code=target.as_string()
 assert code.strip()==(OUT/'中央草坪巡览.py').read_text('utf8').strip()
 mod=types.ModuleType('r19_test');sys.modules['r19_test']=mod
 exec(compile(code,'R19_tour','exec'),mod.__dict__)
 old=s.camera;mod.register();m=bpy.context.window_manager.sysu190
 tracks0=tracks();table=[]
 for j,r in enumerate(mod.ROADS):
    assert tracks0[j][0]==r['title']
    path=np.array(r['pts']);width=tracks0[j][2];m.route=str(j)
    norm=np.gradient(path[:,:2],axis=0);norm/=np.linalg.norm(norm,axis=1)[:,None]
    norm=np.c_[norm[:,1],-norm[:,0]]
    traces=[]
    for side in [0,-width,width]:
        z=[];soil=0;miss=0
        for (x,y,h),offset in zip(path,norm*side):
            ht,k,*_=surf.hit(x+offset[0],y+offset[1],h+1.03)
            if k=='soil':soil+=1
            if k=='missing':miss+=1
            z.append(ht)
        traces.append([side,len(z),soil,miss,float(abs(np.diff(z)).max()),float(np.max(abs(path[:,2]-z)))])
    for a in [0,20,50,79,100]:
        m.along=a
        cam=mod.station(s,m)
        assert np.isfinite(np.array(cam.location)).all()
    note('tested',j,traces)
    table.append(dict(name=r['title'],length=r['cum'][-1],checks=traces))
 mod.leave(s);mod.unregister();assert s.camera==old
 report['tour']=table
 context=next(c for c in s.collection.children if c.get('r19_borrow'))
 assert context.hide_viewport and context.hide_render
 context.hide_viewport=False;context.hide_render=False
 s.view_layers[0].update()
 clear(s,mod.ROADS,report)
 context.hide_viewport=True;context.hide_render=True
 report['sha256']=sha(final);report['source_unchanged']=sha(source)==read(QA/'坐标锁定.json')['sha256']
 report['notes']='Core 9 ha. Centerline torso and eye static meshes only, excluding plant instances. Measured on saved geometry.'
 dump(QA/'主审回读.json',report)
 note('review',report['sha256'],report['source_unchanged'])
if __name__=='__main__':validate()
