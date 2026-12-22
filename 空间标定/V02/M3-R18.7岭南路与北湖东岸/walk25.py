import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector25 import *
from mathutils import Vector
from verify23 import bvh
import runpy
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(SCHOOLS/'共享'))
import check_model
def test(s,i):
 s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
 libs=[Path(bpy.path.abspath(o.filepath)) for o in bpy.data.libraries];bad=[str(l)for l in libs if not l.resolve().is_relative_to(OUT.resolve())or not l.is_file()]
 print('libraries',len(libs),bad,flush=True)
 assert not bad and len(libs)==131 and not any(o.is_missing for o in bpy.data.libraries)
 assert not any(o.is_missing or (o.data and o.data.is_missing)for o in s.objects)
 olist={str(cid(o)):o for o in s.objects}
 sites=[]
 for ob in s.objects:
    if ob.type!='MESH' or ob.hide_render:continue
    k=str(cid(ob))
    if not k.startswith(('CAMPUS/TERRAIN/','CAMPUS/PAVE/','CAMPUS/R05','R18/NETWORK/','R182/FLAGS/','R185/PAVE/','R187/ENTRY/')):continue
    bb=np.array([ob.matrix_world@Vector(a)for a in ob.bound_box])
    if not ((bb[:,:2].min(0)<[46.,84.]).all()and(bb[:,:2].max(0)>[-103.,21.]).all()):continue
    tree=bvh(ob,dg)
    if tree:sites.append((k,tree))
 def down(x,y,z=26):
    return max([(p.z,k)for k,t in sites if (p:=t.ray_cast((x,y,z),(0,0,-1),20.)[0])],default=(-100,'none'))
 arr=[]
 for r in read(REPORT/'门前五路.json'):
    for line in r['lines']:
        actual=[down(*a)for a in line['pts']]
        z=np.array([t[0] for t in actual]);maxz=float(np.max(abs(np.diff(z))))
        arr.append(dict(entry=r['key'],offset=line['offset'],maxstep=maxz,error=float(max(abs(z-line['grade']))),base=float(min(z)),hits=sum(q[1].startswith('R187/ENTRY')for q in actual),count=len(z),sample=actual[int(abs(np.diff(z)).argmax())]))
 print('approaches',len(arr),max(q['maxstep']for q in arr),max(q['error']for q in arr),min(q['hits']for q in arr),flush=True)
 write(REPORT/f'路口{i}.json',arr)
 houses=[]
 for k in CODES:
    old=olist['SYSU/R172/'+k+'/body'];print(k,old.hide_render,old.hide_viewport,flush=True)
    assert old.hide_render and old.hide_viewport
    objs=[o for c in ['R172_Out_'+k,'R172_In_'+k]for o in bpy.data.collections[c].all_objects if o.type=='MESH']
    o=objs[0];print('new',len(objs),o.name,dict((a,str(o.get(a))[:55])for a in list(o.keys())[:12]),flush=True)
    by={str(o.get('component_id',o.name)):o for o in objs};t=B28[k]
    print('ids',len(by),len(set(c['component_id']for c in t['control_points'])-set(by)),flush=True)
    assert len(by)==len(objs)
    dist=[]
    for row in t['control_points']:
        ob=by[row['component_id']];pos=ob.matrix_world@ob.data.vertices[row['vertex_index']].co
        dist.append(float((pos-Vector(row['expected_xyz'])).length))
    assert max(dist)<.01
    missing=[(r['id'],f)for r in t['rooms']for f in r['fixture_ids']if f not in by]
    assert not missing,missing[:4]
    entry=[abs(down(*pt['bottom'][:2])[0]-pt['bottom'][2])for c in contacts[k]for pt in c['first_step']]
    print('foot',max(entry),len(entry),flush=True)
    from mathutils.geometry import intersect_point_tri_2d
    poly=np.array(cut[k]['geometry']['coordinates'][0]);stop=cut[k]['properties']['stop_z_m']
    cx,cy=contacts[k][0]['center_xy']
    def inside(x,y):
        x0,y0=poly[:-1].T;x1,y1=poly[1:].T
        return np.count_nonzero(((y0>y)!=(y1>y))&(x<x0+(x1-x0)*(y-y0)/(y1-y0+1.e-13)))%2==1
    samples=[(x,y)for x in np.arange(poly[:,0].min()+.151,poly[:,0].max(),.7)for y in np.arange(poly[:,1].min()+.223,poly[:,1].max(),.7)if inside(x,y)]
    err=np.array([abs(down(x,y)[0]-stop)for x,y in samples])
    print('below',k,len(err),max(err),samples[err.argmax()],flush=True)
    assert max(err)<.01 and max(entry)<.03
    # The PBR insert omits private site references. Read campus site geometry itself as supplemental support.
    class ActualGround:
        def __init__(self,target):self.target=target
        def get(self,field):return 'support' if field=='walk_role' else self.target.get(field)
        def evaluated_get(self,g):return self.target.evaluated_get(g)
    supports=dict(by)
    for key2,_ in sites:
        if key2 in ('CAMPUS/TERRAIN/-1/0/0','CAMPUS/TERRAIN/-1/0/1','R182/FLAGS/paths/0269','R18/NETWORK/KERB/148') or key2.startswith('R187/ENTRY/'+k):
            supports['site::'+key2]=ActualGround(olist[key2])
    routes=check_model.validate_routes(t,supports,dg)
    houses.append(dict(part=k,count=len(objs),rooms=len(t['rooms']),controls=len(dist),control_max=max(dist),surface_samples=len(err),basement_max=float(max(err)),contacts=len(entry),contact_delta=max(entry),routes=routes))
    print(k,routes,flush=True)
 assert max(q['maxstep']for q in arr)<.035 and max(q['error']for q in arr)<.025 and min(q['hits']for q in arr)>5
 result=dict(ok=True,index=i,entry=ENTRY[i].name,sha=digest(ENTRY[i]),libraries=len(libs),members=len(s.objects),buildings=houses,ways=len(arr),test='assembly, grade, supported walk, ground cuts, control, fixtures')
 write(REPORT/f'集成回读{i}.json',result)
if __name__=='__main__':
 i=int(sys.argv[-1]);test(op(ENTRY[i]),i)
