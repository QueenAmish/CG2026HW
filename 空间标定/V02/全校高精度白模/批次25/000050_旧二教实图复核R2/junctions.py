"""Evaluate joins on the saved white mesh, without reevaluating the design functions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from readback import *
def audit():
    d,_=read_all('model.blend')
    objs={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects}
    # Material-free native topology. Separate bevel shells of the lettering are checked apart.
    visited=set();bad=[];junctions=[];normal_errors=[]
    for k,o in objs.items():
        mesh=o.data
        if mesh in visited:continue
        visited.add(mesh)
        n=len(mesh.loops)
        idx=np.empty(n,'i');mesh.loops.foreach_get('edge_index',idx)
        count=np.bincount(idx,minlength=len(mesh.edges))
        if np.sum(count!=2):bad.append((k,int(np.sum(count!=2))))
        vv,ff=d[k]
        vol=np.einsum('ij,ij->i',vv[ff[:,0]],np.cross(vv[ff[:,1]],vv[ff[:,2]])).sum()/6
        if vol<-.0001:normal_errors.append((k,round(vol,5)))
    print('topology warnings',bad,'volume warnings',normal_errors,flush=True)
    # Contact graph at component scale. The 960 individual chair pads are audited separately.
    keys=[k for k in d if not k.startswith('chair.')]
    boxes=[(d[k][0].min(0),d[k][0].max(0))for k in keys]
    trees={k:index([d[k]],.00008)for k in keys}
    adj=defaultdict(set)
    tol=.0015
    for j,k in enumerate(keys):
        a,b=boxes[j]
        for l,h in enumerate(keys[:j]):
            lo,hi=boxes[l]
            if np.any((hi+tol<a)|(lo>b+tol)):continue
            if trees[k].overlap(trees[h]):
                adj[k].add(h);adj[h].add(k);continue
            small,large=(k,h) if len(d[k][0])<len(d[h][0])else(h,k)
            if any(trees[large].find_nearest(v,tol)[0] is not None for v in d[small][0]) or any(trees[small].find_nearest(v,tol)[0] is not None for v in d[large][0]):
                adj[k].add(h);adj[h].add(k)
    # R17 terrain supports the stoops, rainpipe plinths and footing. The primary floor is carried by the base.
    seen={'bearing.bed'}
    while True:
        reached=seen|set().union(*(adj[k]for k in seen))
        if reached==seen:break
        seen=reached
    lost=sorted(set(keys)-seen)
    print('unconnected',lost,flush=True)
    for k in lost:print(k,sorted(adj[k]),flush=True)
    for k in sorted(adj):
        if k.startswith(('truss.','fallpipe.','gutter.','grip.','porch.','stage.deck','roof.bed.','ridge.turn','chair.')):print(k,sorted(adj[k])[:11])
    report('保存版构件接合.json',dict(white_sha256=digest('model.blend'),audited_meshes=len(visited),boundary_edge_alerts=bad,
        inverted_volume_alerts=normal_errors,chair_footpads_checked_elsewhere=960,checked_nonchair_instances=len(keys),
        graph_contact_tolerance_m=tol,unconnected_to_structure=lost,
        scope='按对象核外表接触与最近点。整件相接不能推出其内部所有小零件均已逐件检查。座椅单列在原位专项。',
        contacts={k:sorted(adj[k])for k in sorted(keys)}))
if __name__=='__main__':audit()

