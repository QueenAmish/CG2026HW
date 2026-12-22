from prereview25 import *
from shapely.geometry.polygon import orient
def polygons(g):
 return [p for p in sh.get_parts(g) if p.geom_type=='Polygon'and p.area>2e-8]
def structure(i):
 row=objects[i];d=triangles(i)
 return d['t'].astype(float),d['pi'].astype('i'),d['mi'].astype('i')
def clip(i):
 t,pi,m=structure(i);ps=sh.polygons(t[:,:,:2]);changed=[];tris=[];refer=[];side=[];side_ref=[];cores=[]
 for k in CODES:
    poly=shape(cut[k]['geometry']);target=cut[k]['properties']['stop_z_m'];mass=0.;covered=0.;depth=[]
    for q in np.flatnonzero(sh.intersects(ps,poly)):
        p=ps[q];g=p.intersection(poly)
        if g.area<1e-8:continue
        changed.append(pi[q])
        def conform(f):
            coords=sh.get_coordinates(f)[:3];z=height(np.array([t[q]]*len(coords)),coords)
            w=np.c_[coords,z];return w if f.exterior.is_ccw else w[::-1]
        for u in polygons(g):
            for f in polygons(sh.constrained_delaunay_triangles(u)):
                v=conform(f);dz=v[:,2]-target
                mass+=f.area*dz.mean();covered+=f.area;depth.extend(dz.tolist())
                v[:,2]=target
                tris.append(v);refer.append(pi[q])
        for u in polygons(p.difference(poly)):
            for f in polygons(sh.constrained_delaunay_triangles(u)):tris.append(conform(f));refer.append(pi[q])
        for f in sh.get_parts(p.intersection(poly.boundary)):
            if f.geom_type!='LineString' or f.length<1e-5:continue
            c=sh.get_coordinates(f);z=height(np.array([t[q]]*len(c)),c)
            for a,b,l,r in zip(c,c[1:],z,z[1:]):
                if np.linalg.norm(b-a)<.00001:continue
                u=np.array([[*a,l],[*a,target],[*b,target],[*b,r]])
                norm=np.cross(u[1]-u[0],u[2]-u[0])[:2]
                if not poly.contains(Point((a+b)/2+norm*.00001)):u=u[::-1]
                side.append(u);side_ref.append(int(pi[q]))
    if depth:cores.append(dict(code=k,area=covered,volume=mass,depths=[min(depth),max(depth)],stop=target))
 assert len(changed)==len(set(changed)) and len(tris)
 np.savez_compressed(SCR/f'cut{i}.npz',changed=changed,t=tris,source=refer,side=side,side_source=side_ref)
 print('grade',i,cores,flush=True)
 return dict(key=objects[i]['k'],original=objects[i]['size'],removal=len(changed),added=len(tris),walls=len(side),cores=cores)
def landing(c):
 a=np.array(c['axis'][:2]);r=np.array(c['road'][:2]);D=r-a;L=np.linalg.norm(D);D/=L
 T=D[::-1]*np.array([-1.,1.])
 # Limit the apron to the full stair width. Lay a narrower walk at the outer end.
 w=np.linalg.norm(np.subtract(*[np.array(x[:2])for x in c['approach_edges']]))*.5
 end=min(w,1.334) if L>3.5 else w
 p=np.array([[-w,-.02],[w,-.02],[w,L*.18],[end,L*.63],[end,L+.17],[-end,L+.17],[-end,L*.63],[-w,L*.18]])
 return Polygon(a+p[:,0,None]*T+p[:,1,None]*D),np.array([T,D]),a,L,w
def walkplan():
 land=floor25();shape0=outline(land);tool=triindex(land)
 allpaths=hard25();probes=triindex(allpaths)
 work=[];sheets=Sheet(land,work);masks=[];details=[];rng=np.random.default_rng(536537)
 for k in CODES:
    for c in contacts[k]:
        k1=k+'-'+c['entry'];plan,mat,start,L,w=landing(c)
        tt=allpaths[((allpaths[:,:,:2].min(1)<np.max(plan.exterior.coords,0)+1.)&(allpaths[:,:,:2].max(1)>np.min(plan.exterior.coords,0)-1.)).all(1)]
        hard=outline(tt).buffer(.001,quad_segs=2).buffer(-.0002,quad_segs=2)
        zone=plan.intersection(shape0).difference(hard)
        zone=union(polygons(zone));zone=sh.make_valid(zone.buffer(-.005,quad_segs=1).buffer(.005,quad_segs=1))
        before=len(work);edge=.083 if c['entry']!='north'else .136
        bed=zone.buffer(-edge,join_style=2);border=zone.difference(bed.buffer(.004,join_style=2))
        for f in polygons(sh.constrained_delaunay_triangles(zone)):sheets.put(f,.002,.045,0)
        pitch=.548 if c['entry']=='north' else .464
        width=(2*w-2*edge)/max(2,round((2*w-2*edge)/.57))
        rows=round(L/pitch)+3
        for j in range(rows):
            for g in range(-1,round(2*w/width)+2):
                x=-w+edge+width*g;y=j*pitch-0.011
                b=box(x+.0026,y+.0026,x+width-.0026,y+pitch-.0026)
                b=sh.transform(b,lambda a:a@mat+start)
                for f in polygons(b.intersection(bed)):sheets.put(f,.009+rng.normal(0,.00027),.034,int(rng.choice([1,1,1,2,3])))
            for u in range(-6,7):
                bx=box(u*.67+.002,j*pitch+.002-.02,(u+1)*.67-.002,(j+1)*pitch-.002-.02)
                for f in polygons(sh.transform(bx,lambda a:a@mat+start).intersection(border)):sheets.put(f,.0086,.036,4)
        rays=[]
        for fraction in [-.78,0,.78]:
            a=np.linspace(.052,L,181)
            pts=start+np.c_[np.full(len(a),fraction*min(w,1.281)),a]@mat
            ht=trun(tool,pts);road=trun(probes,pts)
            rays.append(dict(offset=fraction,pts=pts,grade=np.maximum(ht,road),sampled=float(np.mean(road>0))))
        masks.append(zone);details.append(dict(key=k1,width=2*w,run=L,area=zone.area,subpanels=len(work)-before,lines=rays,site=sh.to_wkt(zone,rounding_precision=5)))
        print(k1,zone.area,len(work)-before,flush=True)
 union0=union(masks)
 write(SCR/'flagstones.json.gz',work);write(REPORT/'门前五路.json',details)
 return union0
def plants(paving):
 protect=union([protected25(k) for k in CODES]);growth=union([paving,protect]);hides=[]
 for j,r in enumerate(data['points']):
    v=np.array(r['v']);u=sh.contains_xy(growth.buffer(.24),*v[:,:2].T)
    if not u.any():continue
    if any(a in r['n']for a in ['分叉根','树根'])or 'r185_hold'in r and not 'plant_scale'in r['attr']:print('review',r['n'],u.sum());continue
    hides.append(dict(key=r['k'],name=r['n'],lib=r['lib'],ids=np.array(r['idx'])[u].tolist(),xy=v[u],size=int(r['size'])))
 print('suppression',len(hides),sum(len(q['ids'])for q in hides),set(q['lib']for q in hides),flush=True)
 write(REPORT/'门阶避让.json',hides)
 for i,buffer in [(0,.086),(1,.29)]:
    p=growth.buffer(buffer,quad_segs=5).simplify(.003)
    faces=sh.get_parts(sh.constrained_delaunay_triangles(p));v,f=np.unique(sh.get_coordinates(faces).reshape(-1,4,2)[:,:3].reshape(-1,2),return_inverse=True,axis=0)
    np.savez(SCR/f'margin{i}.npz',v=np.c_[v,np.full(len(v),-4.)],f=f.reshape(-1,3)[:,::-1])
if __name__=='__main__':
 rows=[clip(i)for i in (36,44)]
 write(REPORT/'微地形.json',rows)
 for k in CODES:assert abs(sum(t['area']for v in rows for t in v['cores']if t['code']==k)-shape(cut[k]['geometry']).area)<.015
 walks=walkplan();plants(walks)
