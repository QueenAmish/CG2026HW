"""Reopen the exact saved combined meshes and register ground routes under one world transform."""
import bpy,numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
from north_io17 import get_xyz
from director17 import import_groups
from mathutils.bvhtree import BVHTree
from mathutils import Vector
DIR=TEMP/'全路坐标'
def fit_grant(s):
    f=V02/'格兰堂立面接地与船模复核/白模生成数据.json.gz'
    doc=read(f)
    table=read(SHAPES/'000003.json.gz')
    current={x[0]:x for p in table['parts'].values()for x in p}
    rows=[];anchor=[]
    positions={}
    for entry in doc['records']:
        if entry['id']not in current:continue
        key,_,obj,off,n,fr,np_,rm=current[entry['id']]
        if n!=len(entry['vertices'])or n<3:continue
        if obj not in positions:positions[obj]=get_xyz(s.objects[obj])
        j=np.array([0,n//2,n-1])
        xyz=positions[obj][off+j];other=np.array([entry['vertices'][v]for v in j])
        if np.max(abs(xyz[:,2]-other[:,2]))>.00015:continue
        rows.append(np.c_[other,xyz]);anchor.append(key)
    joint=np.vstack(rows);a=joint[:,:2];b=joint[:,3:5]
    x=a.mean(0);y=b.mean(0)
    u,_,v=np.linalg.svd((a-x).T@(b-y))
    r=u@v;org=y-x@r
    test=np.linalg.norm(a@r+org-b,axis=1)
    assert len(test)>300 and np.max(test)<.00025 and np.linalg.det(r)>.99,(len(test),np.quantile(test,[.1,.5,.99,1]))
    refs=[]
    for k,coords in doc['routes'].items():
        dr=np.asarray(coords,dtype='d')
        dr[:,:2]=dr[:,:2]@r+org
        refs.append(dict(id=k,points=dr))
    report=dict(source=str(f.relative_to(V02)),source_hash=digest(f),capture_hash=digest(LIBS/'000003.blend'),
        observations=int(len(test)),components=len(rows),basis=r,origin=org,max_xy_m=float(test.max()),
        max_z_m=float(np.max(np.abs(joint[:,2]-joint[:,5]))),routes=refs)
    write(VER/'格兰堂原路径与实模配准.json',report)
    return report
def one(s,code):
    info=read(SHAPES/(code+'.json.gz'))
    regions=info['parts'];result=[];owner=[];elevated=[];names=[]
    for tag,active in regions.items():
        for obkey in sorted(set(v[2]for v in active)):
            o=s.objects[obkey];m=o.data;m.calc_loop_triangles()
            mr=pull(m.loop_triangles,'polygon_index','i')
            use=np.full(len(m.polygons),-1,'i')
            for c,r,k,_,n,j,count,room in active:
                if k!=obkey:continue
                if code=='000003':
                    if not any(t in c for t in ['/ Floor/','楼梯','阶','梯段','廊','踏','入馆','平台']):continue
                elif not(r in ['floor','floor_finish','landing','step','stair','ramp','site','apron','threshold','pavement','riser','stairs']or 'steps'in c or 'treads'in c):continue
                use[j:j+count]=len(names);names.append(c)
            sel=use[mr]
            hit=sel>=0
            if not any(hit):continue
            p=get_xyz(o)[pull(m.loop_triangles,'vertices','i',3)[hit]]
            q=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
            # Keep the 17 mm by 27 mm noses of the nine real 011 stone steps. A near-flat
            # filter would misread these as holes, leading a ray down to the blind underside.
            up=(np.abs(q[:,2])>1.e-7)&(abs(q[:,2])>.05*np.linalg.norm(q,axis=1))
            result.append(p[up].astype('f'));owner.append(sel[hit][up])
    if code=='000291':
        for o in s.objects:
            if o.type!='MESH' or o.hide_render:continue
            k=cid(o)
            if not k.startswith(('R171/000291/L25/','R171/000291/L02/')):continue
            m=o.data;m.calc_loop_triangles()
            p=get_xyz(o)[pull(m.loop_triangles,'vertices','i',3)]
            if 'PAVING'in k or 'PARK'in k or 'BEARING'in k:
                normal=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);up=(normal[:,2]>1.e-8)&(normal[:,2]>.6*np.linalg.norm(normal,axis=1))
                result.append(p[up].astype('f'));owner.append(np.full(np.sum(up),len(names),'i'));names.append(k)
            else:elevated.append(p)
    dest=DIR/(code+'补取实板.npz')
    np.savez_compressed(dest,tri=np.concatenate(result),ids=np.concatenate(owner),names=np.array(names),obstacle=(np.concatenate(elevated).astype('f')if elevated else np.empty((0,3,3),'f')))
    write(dest.with_suffix('.json'),dict(assembly=digest(LIBS/(code+'.blend')),cache_sha=digest(dest),parts=len(names)))
    print('captured',code,len(names),len(np.concatenate(result)),flush=True)
def drive():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    codes=['000003','000011','000291']
    for k in codes:import_groups(s,LIBS/(k+'.blend'),['R17_Out_'+k,'R17_In_'+k])
    with bpy.data.libraries.load(str(OVERVIEW),link=True)as(src,d):
        d.collections=[x for x in src.collections if '一教 L02'in x or '一教西廊车位'in x]
    assert len(d.collections)==2
    for c in d.collections:s.collection.children.link(c)
    s.view_layers[0].update()
    cal=fit_grant(s)
    print('333',cal['components'],cal['observations'],cal['max_xy_m'],flush=True)
    for k in codes:one(s,k)
if __name__=='__main__':drive()
