import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
MOVES=read(CHECK/'南区让行.json.gz')
def gauss(tri):
 return BVHTree.FromPolygons(np.array(tri).reshape(-1,3).tolist(),np.arange(len(tri)*3).reshape(-1,3).tolist(),all_triangles=True)
def move_roots(o,anchors,keys):
 m=o.data;assert not m.library and not o.library and np.max(np.abs(np.asarray(o.matrix_world)-np.eye(4)))<.0001
 co=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',co.ravel())
 edge=np.empty((len(m.edges),2),'i');m.edges.foreach_get('vertices',edge.ravel())
 for key in keys:
    patch=MOVES[key];ori=np.asarray(patch['before']);new=np.asarray(patch['after'])
    idx=np.zeros(len(m.vertices),bool)
    for item in anchors:
        if item['tree']==key:idx[item['tip_ring_start']]=1
    for _ in range(60):
        linked=edge[np.any(idx[edge],axis=1)].ravel();num=idx.sum();idx[linked]=1
        if idx.sum()==num:break
    assert 0<idx.sum()<3400 and np.max(np.linalg.norm(co[idx,:2]-ori[:2],axis=1))<2.5
    samples=read(LAB/'受检场景.json')['fields']
    t=[]
    for j in (139,141):
        v=np.load(LAB/samples[j]['file'])['tri']
        ok=(np.max(v[:,:,:2],axis=1)>ori[:2]-3).all(1)&(np.min(v[:,:,:2],axis=1)<ori[:2]+3).all(1)
        t.extend(v[ok])
    orig=gauss(t);after=gauss(patch['rays'])
    def h(at,p):
        point=at.ray_cast((float(p[0]),float(p[1]),40.),(0,0,-1),45)[0];assert point is not None
        return point.z
    for k in np.flatnonzero(idx):
        a=co[k].copy();co[k,:2]+=new[:2]-ori[:2]
        co[k,2]+=h(after,co[k])-h(orig,a)
    for item in anchors:
        if item['tree']==key:
            first=item['tip_ring_start'];n=item['tip_ring_vertices']
            item['centreline_end']=np.mean(co[first:first+n].astype(float),axis=0).tolist()
    print('regrade',key,idx.sum(),flush=True)
 m.vertices.foreach_set('co',co.ravel());m.update()
 o['r17_root_support_controls']=json.dumps(anchors,separators=(',',':'),ensure_ascii=False)
 o['r18_adjusted_tips']=sorted(keys)
def fix(scene):
 found=[];touched=[];done=scene.get('r18_road_release')
 for o in scene.objects:
    if o.type!='MESH' or not str(cid(o)).startswith('R172/PLANT/'):continue
    ids=list(o.get('r17_tree_ids',[]))
    changed=False
    for jj,key in enumerate(ids):
        if key in MOVES:
            data=MOVES[key];v=o.data.vertices[jj]
            if not done:
                assert np.linalg.norm(np.array(v.co)-data['before'])<.0002
                v.co=data['after'];changed=True
            assert np.linalg.norm(np.array(v.co)-data['after'])<.0002
            found.append(key)
    if changed:o.data.update();o['r18_adjusted']=True
    if 'r17_root_support_controls' in o:
        seq=json.loads(o['r17_root_support_controls']);match={a['tree'] for a in seq}&set(MOVES)
        if match:
            if not done:move_roots(o,seq,match)
            touched.extend(match)
 assert set(found)==set(MOVES) and set(touched)=={k for k,w in MOVES.items() if w['apron']},(found,touched)
 scene['r18_road_release']=7
 scene.view_layers[0].update()
 return not done
if __name__=='__main__':
 for k in sys.argv[sys.argv.index('--')+1:]:
    p=TARGET if k=='0' else sorted((DST/'连片分区').glob('*.blend'))[int(k)-1]
    if fix(op(p)):save(p)
    print('prepared',p.name,flush=True)
