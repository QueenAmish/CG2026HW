import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
def world(o):
 a=np.empty((len(o.data.vertices),3),'f');o.data.vertices.foreach_get('co',a.ravel())
 return a@np.asarray(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3]
def tris(o):
 m=o.data;m.calc_loop_triangles()
 a=np.empty((len(m.loop_triangles),3),'i');mi=np.empty(len(a),'i')
 m.loop_triangles.foreach_get('vertices',a.ravel());m.loop_triangles.foreach_get('material_index',mi)
 return world(o)[a],mi
s=op(R18LIB/'道路收口.blend')
r=np.load(D/'kerb.npz')['seg']
wear=[]
records=[];roadtri=[];roadid=[];field=[];fmi=[]
for o in s.objects:
 k=cid(o)
 if '/KERB/' in k:
    v=world(o).reshape(-1,2,6,3)
    ids=np.empty(len(o.data.polygons),'i');o.data.attributes['r18_stone_id'].data.foreach_get('value',ids)
    idx=ids[::20]
    ref=r[idx][:,[0,2]][:,:,[0,2]]
    for edge,j in zip([0,1,2,3],[0.,.029,.971,1.]):
        expect=ref[:,:,0]*(1-j)+ref[:,:,1]*j
        expect[:,:,2]+=.005 if edge in (1,2)else .001
        wear.extend(np.linalg.norm(v[:,:,edge]-expect,axis=2).ravel())
    pairs=np.empty(len(o.data.edges)*2,'i');o.data.edges.foreach_get('vertices',pairs)
    e=np.empty(len(o.data.loops),'i');o.data.loops.foreach_get('edge_index',e)
    assert len(e) and np.all(np.bincount(e)==2)
    records.extend(idx)
 elif '/LINK/'in k:
    a,mi=tris(o);roadtri.extend(a);roadid.extend([o['support']]*len(mi))
 elif '/WEST/'in k:
    a,mi=tris(o);field.extend(a);fmi.extend(mi-10)
assert sorted(records)==list(range(len(r)))
assert max(wear)<.00012
np.savez_compressed(D/'emitted.npz',road=roadtri,tile=roadid,west=field,mat=fmi)
out=dict(kerbs=len(records),readback_samples=len(wear),max_delta_m=float(max(wear)),all_edges_two_faces=True)
s=op(R18LIB/'英东运动场.blend')
a,mi=tris(s.objects['YD.Track.Surface'])
np.savez_compressed(D/'running.npz',east=a,mat=mi)
out['east_top']=len(a)
out['north_plumes']=len([o for o in s.objects if 'YD.Palms'in o.name])
out['venue_without_performance']=all(o.type=='MESH' for o in s.objects)
print(out,flush=True)
write(CHECK/'压边端面与场地.json',out)
