from top20 import *
def plane220():
 q=np.load(TMP/'ionic.npy')
 a=q[abs(q[:,2]-17.561)<.0001].reshape(4,8,3)
 z=np.load(TMP/'000220.npz');t=read(TMP/'000220.json')
 faces=np.vstack([z[e['num']]for e in t if e['key']in ('site.east.stone_threshold_and_portico','site.east.full_centre_steps','site.east.side_approach.north','site.east.side_approach.south')])
 ground=au.TriangleField(faces)
 for j,v in enumerate(a):
    band=Polygon(v[:,:2]).buffer(-.015,join_style=2)
    ln=np.array([.98045,-.19724]);ln/=np.linalg.norm(ln)
    lat=ln[::-1]*[-1,1]
    u=np.vstack((ln,lat))
    center=np.array(band.centroid.coords[0])
    x,y=(np.array(band.exterior.coords)-center).dot(u.T).T
    # Clip to horizontal landing and tread outlines, leaving the original eight-sided cap untouched.
    p=sh.polygons(ground.tri[:,:,:2]);on=sh.intersects(band,p)
    levels=ground.tri.mean(1)[:,2];covered=Polygon()
    pieces=[]
    for h in sorted(set(levels[on].round(4)),reverse=True):
        ix=on&(abs(levels-h)<.000051)
        if not ix.any():continue
        surface=sh.union_all(p[ix]);cut=sh.make_valid(surface.intersection(band).difference(covered))
        covered=covered.union(surface)
        if h>17.56:continue
        for part in sh.get_parts(cut):
            if part.area<.0002:continue
            pts=np.array(part.simplify(.0001).exterior.coords[:-1]);samples=pts*.97+np.asarray(part.representative_point().coords[0])*.03
            top,hits=ground.hit(samples)
            pieces.append(dict(pts=pts,bottom=float(h)-.005,top=17.569,z=top,surface_m2=part.area))
    assert covered.intersection(band).area>=.99*band.area
    yield dict(code='000220',index=j,components=pieces,reference='portal.stone_archivolts_and_ionic_columns',location=center)
def plane296():
 q=np.load(TMP/'000296.npz');p=read(TMP/'000296.json')
 v=q[next(r['num']for r in p if r['key'].endswith('Newel1'))].reshape(-1,3)
 z=float(v[:,2].min());reg=sh.convex_hull(sh.multipoints(v[v[:,2]<z+.0002,:2])).buffer(-.005,join_style=2)
 sub=q[next(t['num']for t in p if t['key'].endswith('RealSteps'))]
 upper=sub[sub.mean(1)[:,2]>z]
 covered=sh.union_all(sh.polygons(upper[:,:,:2]))
 remit=sh.make_valid(reg.difference(covered.buffer(-.004,join_style=2)))
 surface=field(reg.bounds)
 parts=[]
 for p in sh.get_parts(remit):
    if p.area<.00001:continue
    pts=np.array(p.simplify(.0001).exterior.coords[:-1])
    height,ix=surface.hit(pts)
    assert np.isfinite(height).all()
    parts.append(dict(pts=pts,bottom=height-.013,top=z+.005,z=height,surface_m2=p.area))
 assert parts
 return dict(code='000296',index=0,reference='494.Entry.03.Newel1',location=reg.centroid.coords[0],components=parts)
result=list(plane220())+[plane296()]
for t in result:
 assert t['components']
 for s in t['components']:
    assert np.isfinite(s['z']).all()
    print(t['code'],t['index'],round(s['surface_m2'],3),np.round(s['z'],3),round(s['top'],3))
write(QC/'石脚补接.json',result)
