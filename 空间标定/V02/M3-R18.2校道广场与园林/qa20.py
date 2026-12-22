from top20 import *
from pavers20 import part
saved=TMP/'saved'
def verify():
 paths=[];cross={};fail=[];upper=[]
 for p in sorted(saved.glob('*_*.npz')):
    if not p.name.startswith(('caps','square','paths')):continue
    a=np.load(p);base=int(a['base']);t=a['t'];rise=float(a['offset']);q=t.astype('d').mean(1)
    if base>=0:
        m,mat,mn,mx=mesh(base)
        f=au.TriangleField(m)
    elif p.name.startswith('square'):f=field(SQUARE.bounds,lambda i,r:i in (294,297))
    elif p.name in ['caps_0003.npz','caps_0004.npz']:f=field([143,-25,218,22],lambda i,r:i in (276,309))
    else:
        heights=[]
        for q0 in q:
            sub=field([*(q0[:2]-.05),*(q0[:2]+.05)])
            heights.append(sub.hit(q0[None,:2])[0][0])
        f=None
    z=np.array(heights)if f is None else f.hit(q[:,:2])[0]
    d=abs(q[:,2]-z-rise)
    good=np.isfinite(d);areas=part(t.astype(float));bad=(~good)|(d>.001)
    results=dict(file=p.name,offset=rise,carrier=int(base),triangles=len(q),tested=int(np.sum(good)),max_m=float(np.nanmax(d))if np.any(good)else None,above_mm=int(np.sum(bad)),missed_m2=float(areas[bad].sum()),area_m2=float(areas.sum()),units=int(len(np.unique(a['unit']))))
    if bad.any():
        valid_examples=q[bad][:6];fail.append([p.name,results['above_mm'],results['missed_m2'],valid_examples])
    paths.append(results);del f
 print('flags',len(paths),sum(p['triangles'] for p in paths),'affected',sum(p['above_mm'] for p in paths),[(t[0],t[1],round(t[2],6))for t in fail][:16],flush=True)
 write(QC/'铺面保存实测.json',dict(sources=paths,affected=fail,units=sum(q['units']for q in paths if not q['file'].startswith('square_0002')),area_m2=sum(q['area_m2']for q in paths)))
 pts=np.load(saved/'points.npy')
 base=np.load(TMP/'plantfinal.npz');side=np.load(TMP/'sweep.npz');north=np.load(TMP/'northpoints.npy')
 ln=np.load(TMP/'lingnan.npy')
 want=np.vstack([base['v'],side['v'],ln,north])
 err=np.linalg.norm(pts-want[:,:3],axis=1)
 patches=np.load(saved/'north.npz');data=patches['v'][patches['t']]
 soil=au.TriangleField(data)
 heights=soil.hit(pts[-len(north):,:2])[0]
 delta=abs(heights-pts[-len(north):,2])
 lnsoil=au.TriangleField(np.load(saved/'caps_0003.npz')['t'])
 lz,lnidx=lnsoil.hit(pts[-len(north)-len(ln):-len(north),:2])
 assert np.isfinite(lz).all() and np.max(abs(lz-ln[:,2]))<.0002
 root_dist=cKDTree(trees()[:,:2]).query(pts[:,:2])[0]
 print('points',len(pts),np.max(err),len(north),np.nanmax(delta),np.sum(~np.isfinite(delta)),'near',np.min(root_dist),flush=True)
 rays=np.concatenate((base['rays'],side['rays']))
 assert np.all(rays[:,:,4]==1)and np.isfinite(rays).all()
 write(QC/'原位植被复验.json',dict(total=len(pts),public=len(rays),north=len(north),probes=len(rays)*7,plant_max_distance_m=float(np.max(err)),north_ground_error_m=float(np.nanmax(delta)),lingnan=len(ln),north_missed=int(np.sum(~np.isfinite(delta))),clearance_existing=float(np.min(root_dist)),district=read(QC/'园林定版.json')['actual'],added_verges=len(side['v'])))
 # Check the base of every rooted support, separate from desk object origins and slab tops.
 ring=[]
 for p in sorted(saved.glob('s?.npy')):
    v=np.load(p);x=field([*v[:,:2].min(0)-.2,*v[:,:2].max(0)+.2])
    z=x.hit(v[:,:2])[0];n=len(v)//2
    assert np.isfinite(z).all()
    ring.append(dict(key=p.stem,n=n,base_min=float(np.min(z[:n]-v[:n,2])),base_max=float(np.max(z[:n]-v[:n,2])),cap=float(np.min(v[n:,2])-15.68)))
 loc=read(saved/'street.json.gz');p=np.vstack([i['foot']for i in loc]);good=[];bad=[]
 hits=allhits(p[:,:2]);offset=0
 for q in loc:
    n=len(q['foot']);pos=p[offset:offset+n];z=hits[offset:offset+n,0];offset+=n
    if SQUARE.contains(Point(pos[:,:2].mean(0))):
        z=field(SQUARE.bounds,lambda i,r:i in (294,297)).hit(pos[:,:2])[0]+.006
    residual=z-pos[:,2]
    record=[q['key'],float(np.nanmin(residual)),float(np.nanmax(residual)),len(residual)]
    if not np.isfinite(residual).all()or np.min(residual)<-.0003:bad.append(record)
    else:good.append(record)
 print('street',len(good),'gaps',bad[:9],ring,flush=True)
 write(QC/'台阶与设施复验.json',dict(contact=ring,fixtures=good,failed=bad))
if __name__=='__main__':verify()
