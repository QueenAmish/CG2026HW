from top20 import *
from pavers20 import pack,splitpack,part
def closure():
 records=[];patch=[];meta=[]
 for iii,h in enumerate(read(QC/'原位预审.json')['junctions']):
    k=h['osm_id'];p=np.array(h['xy']);s=shape(next(z['geometry_local']for z in GIS['roads']if z['osm_id']==k))
    at=s.project(Point(p));coord=lambda a:np.array(s.interpolate(np.clip(a,0,s.length)).coords[0])
    d=coord(at+1.)-coord(at-1.);d/=np.linalg.norm(d)
    if at>s.length-.01:d*=-1
    b=d[::-1]*[-1,1];w=float(ROUTES[k]['paths'][0]['stations'][0][9])
    q=field([*(p-4.6),*(p+4.6)])
    delta=np.array([-.6,-.04,0.,.04,.18,.38,.84,1.45,2.3])
    hit=sample(q,(p+delta[:,None,None]*d+b*np.array([-.35,0,.35])[None,:,None]*w).reshape(-1,2)).reshape(-1,3,6)
    states=[['none' if not np.isfinite(t[0]) else str(int(t[4])) for t in r]for r in hit]
    record=dict(osm=k,xy=p,width_display=w,heading=d,offsets=delta,codes=states,decision='preserve_observed_extent',status='no field attribution',terminal=h['on_endpoint'])
    ok=hit[:,:,4]
    eligible=(Point(p).distance(BLOCKS)>1.)and np.nanmax(hit[2:,:,5])<.16
    if h['on_endpoint'] and eligible:
        # One transversal ending course, entirely inside the existing half-width.
        wid=max(.38,w*.5-.195)
        a=Polygon([p+side*b*wid+d*offset for side,offset in [(-1,.016),(1,.016),(1,.22),(-1,.22)]])
        pieces=sh.get_parts(sh.constrained_delaunay_triangles(a))
        t=q.tri;ix=(q.values[:,3].astype(int)==3)|(q.values[:,3].astype(int)==4)
        if ix.any():
            z,m=splitpack(pieces,t[ix],np.tile([7,iii,0],(len(pieces),1)))
            if len(z)>0 and part(z).sum()>.6*a.area:
                top=sample(q,z[:,:,:2].mean(1));match=abs(top[:,0]-z[:,:,2].mean(1))<.0006
                if sum(part(z[match]))>.75*a.area:
                    patch.extend(z[match]);meta.extend(m[match]);record['decision']='inset_terminal_band'
    if k=='way/301016541':
        # Re-establish only the short section of the existing centreline masked by a signed legacy grass strip.
        rect=Polygon([p+side*b*(w/2-.04)+d*offset for side,offset in [(-1,-3.4),(1,-3.4),(1,3.4),(-1,3.4)]])
        j=SOURCES['CAMPUS/R17/EXTRA/L06/VERGE']
        t=q.tri[q.values[:,0]==j]
        if len(t):
            z,m=splitpack(np.array([rect]),t,np.array([[8,iii,1]]))
            if len(z):
                real=sample(q,z[:,:,:2].mean(1))
                ok=(real[:,1]==j)&(abs(real[:,0]-z[:,:,2].mean(1))<.0005)&(real[:,5]<.12)
                patch.extend(z[ok]);meta.extend(m[ok]);record['decision']='cover_grass_intrusion'if np.any(ok) else 'keep';record['m2']=float(part(z[ok]).sum())
    if k=='way/301016500':record['decision']='hold_steep_endpoint'
    if k=='way/301016476':record['decision']='retain_original_courtyard'
    records.append(record)
 if len(patch):pack(0,np.array(patch),np.array(meta),.0042,TMP/'caps')
 write(QC/'端头复核.json',records)
 print(collections.Counter(t['decision']for t in records),flush=True)
def bases():
 # Original connected underside polygons, trimmed inward from the stone nosing.
 rec=read(TMP/'000284.json');m=np.load(TMP/'000284.npz');out=[];parts=[]
 for item in rec:
    if item['key']not in ('SITE.N_ENTRY_TREADS','SITE.E_ENTRY_TREADS'):continue
    t=m[item['num']]
    a=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]
    lower=t[(a< -14.)&(abs(t[:,0,2]-15.68)<.004)]
    reg=sh.union_all(sh.polygons(lower[:,:,:2]))
    # protect the inner wall line, including occupied ground-floor rooms.
    reg=reg.buffer(-.049,join_style=2).difference(BLOCKS.buffer(-.15))
    print(item['key'],reg.area,flush=True)
    if not reg.area:continue
    hits=field(reg.buffer(.2).bounds)
    for blend in sh.get_parts(reg):
        if blend.area<.2:continue
        coords=np.array(sh.segmentize(blend,.24).exterior.coords)[:-1]
        hv=sample(hits,coords)
        assert np.isfinite(hv).all() and max(hv[:,0])<15.68
        top=15.688
        parts.append(np.c_[coords,hv[:,0]-.036,np.full(len(coords),top)])
        out.append(dict(part='000284',component=item['key'],mask=blend.area,samples=len(hv),signed_gap_before=[15.68-max(hv[:,0]),15.68-min(hv[:,0])],top_bearing_m=.008,seat_m=.036))
 np.savez_compressed(TMP/'seats.npz',**{'s'+str(j):p for j,p in enumerate(parts)})
 write(QC/'生科台阶收口.json',out)
 print(out,flush=True)
if __name__=='__main__':bases();closure()
