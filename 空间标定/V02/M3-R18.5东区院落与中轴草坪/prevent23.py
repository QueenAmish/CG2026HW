from basis23 import *
from stage23 import unionfast,geo
def plan():
    rawdata=read(WORK/'original-seat.json.gz')
    rows=rawdata['anchors'];old=read(QA/'original-看台读数.json')
    tri=np.load(WORK/'original-seat.npz')
    surfaces=[]
    for i in [0,*range(8,20),22,23]:
        a=tri['t%d'%i]
        a=a[np.abs(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])[:,2])>.000006]
        # Union the full usable tier projection, including risers.
        surfaces.append(sh.union_all(sh.polygons(a[:,:,:2])).buffer(.047).simplify(.014))
    mask=sh.union_all(surfaces).buffer(.026).simplify(.016)
    # Close the narrow gaps between successive banks. They are the spectator aisles.
    mask=mask.buffer(1.72,quad_segs=6).buffer(-1.62,quad_segs=6).simplify(.014)
    p=mask.buffer(.23,quad_segs=3).simplify(.016)
    (WORK/'athletics.wkb').write_bytes(sh.to_wkb(mask))
    t=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(p))).reshape(-1,4,2)[:,:3]
    vv,f=np.unique(t.reshape(-1,2).astype('f'),axis=0,return_inverse=True)
    np.savez_compressed(WORK/'athletics.npz',v=np.c_[vv,np.full(len(vv),-5.0)].astype('f'),f=f.reshape(-1,3).astype('i'))
    out={};cut=[];barren=[]
    for q in rows:
        k=q['k']
        isgeo=k.startswith('R172/PLANT/ROOTS')
        tree= k.startswith('R172/PLANT/') or k.startswith('R182/PLANT/2')or q['role']=='tree_point_instances'
        a=np.array(q['points'])
        radius=.105 if isgeo else .18 if tree else .37
        bad=sh.contains_xy(mask.buffer(radius),a[:,1],a[:,2])
        for b in old['crossings']:
            if b['parent']==q['name']:bad|=np.linalg.norm(a[:,1:]-b['base'],axis=1)<.002
        if bad.any():
            out[k]=dict(name=q['name'],lib=q['lib'],n=q['n'],idx=a[bad,0].astype(int).tolist(),pos=a[bad,1:].tolist(),mesh=isgeo,tree=tree and not isgeo)
            if tree and not isgeo:cut.extend(a[bad,1:].tolist())
            if not tree and not isgeo:barren.extend(a[bad,1:].tolist())
    # Hold roots associated with a withdrawn stem even if the end has already left the stand.
    for q in rows:
        if not q['k'].startswith('R172/PLANT/ROOTS'):continue
        a=np.array(q['points']);bad=cKDTree(np.array(cut)[:,:2]).query(a[:,1:3])[0]<1.16
        bad|=sh.contains_xy(mask.buffer(.105),a[:,1],a[:,2])
        if bad.any():out[q['k']]=dict(name=q['name'],lib=q['lib'],n=q['n'],idx=a[bad,0].astype(int).tolist(),pos=a[bad,1:].tolist(),mesh=True,tree=False)
    print('stand',len(out),len(cut),len(barren),Counter(t['lib'] for t in out.values()),flush=True)
    write(WORK/'retired.json.gz',out)
    write(QA/'看台避让.json',dict(footprint=mask.area,affected_tree_positions=cut,low_points=len(barren),old_trunk_contacts=len(old['crossings']),mechanism='保留原始控制点，按真实看台和场地投影关闭重叠点及其连通根体。'))
if __name__=='__main__':plan()
